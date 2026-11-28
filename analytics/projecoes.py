# -*- coding: utf-8 -*-
"""Projeções parcimoniosas e correção monetária pelo IPCA."""
from __future__ import annotations
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
IPCA_PATH = ROOT / "data" / "ipca_anual.csv"
COLUNAS = {"receita_liquida": "Receita líquida", "ebitda": "EBITDA", "lucro_liquido": "Lucro líquido"}

def carregar_ipca(path=IPCA_PATH):
    ipca = pd.read_csv(path)
    if not {"ano", "ipca_anual_pct"}.issubset(ipca.columns):
        raise ValueError("Arquivo IPCA precisa conter ano e ipca_anual_pct.")
    return ipca.sort_values("ano").reset_index(drop=True)

def corrigir_ipca(df, ano_base=2025, ipca=None, colunas=None):
    """Corrige valores anuais para preços de dezembro do ano-base."""
    ipca = carregar_ipca() if ipca is None else ipca.copy()
    taxas = dict(zip(ipca.ano.astype(int), ipca.ipca_anual_pct.astype(float) / 100))
    if ano_base not in taxas:
        raise ValueError(f"IPCA do ano-base {ano_base} não disponível.")
    anos = sorted(taxas)
    fatores = {}
    for ano in anos:
        fator = 1.0
        if ano < ano_base:
            for posterior in range(ano + 1, ano_base + 1):
                if posterior not in taxas:
                    raise ValueError(f"IPCA ausente para {posterior}.")
                fator *= 1 + taxas[posterior]
        elif ano > ano_base:
            # Converte valores posteriores de volta ao poder de compra do ano-base.
            for posterior in range(ano_base + 1, ano + 1):
                if posterior not in taxas:
                    raise ValueError(f"IPCA ausente para {posterior}.")
                fator /= 1 + taxas[posterior]
        fatores[ano] = fator
    out = df.copy()
    out["fator_ipca"] = out.ano.astype(int).map(fatores)
    if out.fator_ipca.isna().any():
        raise ValueError("Há ano sem fator IPCA calculável.")
    for coluna in (colunas or list(COLUNAS)):
        if coluna in out:
            out[f"{coluna}_real"] = out[coluna] * out.fator_ipca
    return out

def projetar_serie(serie, horizonte=3, nivel=0.95):
    """Tendência linear simples; intervalo aproximado de predição, não causal."""
    s = pd.Series(serie).dropna().astype(float)
    if len(s) < 4:
        raise ValueError("São necessárias ao menos quatro observações para projetar.")
    anos = np.arange(len(s), dtype=float)
    y = s.to_numpy()
    coef = np.polyfit(anos, y, 1)
    ajuste = np.polyval(coef, anos)
    resid = y - ajuste
    n = len(y)
    s_err = float(np.sqrt(np.sum(resid ** 2) / max(n - 2, 1)))
    xbar = anos.mean()
    ssx = np.sum((anos - xbar) ** 2)
    # Quantis t de Student para 95% (gl baixos).
    quantis_t_95 = {2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262, 10: 2.228}
    gl = max(n - 2, 1)
    z = quantis_t_95.get(gl, 1.96) if nivel >= .95 else 1.645
    rows = []
    for passo in range(1, horizonte + 1):
        x = n - 1 + passo
        previsto = float(np.polyval(coef, x))
        erro = s_err * np.sqrt(1 + 1 / n + ((x - xbar) ** 2 / ssx if ssx else 0))
        rows.append({"passo": passo, "previsao": previsto,
                     "limite_inferior": previsto - z * erro,
                     "limite_superior": previsto + z * erro,
                     "cenario_baixo": previsto - erro,
                     "cenario_alto": previsto + erro})
    return pd.DataFrame(rows)

def projetar_painel(df, horizonte=3):
    rows = []
    for empresa, grupo in df.groupby("empresa"):
        grupo = grupo.sort_values("ano")
        ultimo_ano = int(grupo.ano.max())
        for coluna, rotulo in COLUNAS.items():
            if coluna not in grupo:
                continue
            try:
                previsoes = projetar_serie(grupo[coluna], horizonte)
            except ValueError:
                continue
            for r in previsoes.to_dict("records"):
                rows.append({"empresa": empresa, "indicador": rotulo,
                             "ano": ultimo_ano + r["passo"], **r})
    return pd.DataFrame(rows)
