# -*- coding: utf-8 -*-
"""Testes exploratórios das hipóteses H1–H3 com a base DFP consolidada."""
from __future__ import annotations
import math
import numpy as np
import pandas as pd

SEED = 20261128
N_PERMUTATIONS = 9999

def _spearman(x, y):
    rx = pd.Series(x).rank(method="average").to_numpy(dtype=float)
    ry = pd.Series(y).rank(method="average").to_numpy(dtype=float)
    if len(rx) < 2 or np.std(rx) == 0 or np.std(ry) == 0:
        return np.nan
    return float(np.corrcoef(rx, ry)[0, 1])

def correlacao_permutacao(df, x, y, n_permutations=N_PERMUTATIONS, seed=SEED):
    """Spearman com permutação de y dentro de cada empresa."""
    s = df[["empresa", x, y]].replace([np.inf, -np.inf], np.nan).dropna()
    n = len(s)
    if n < 5 or s.empresa.nunique() < 2:
        return {"n": n, "rho": np.nan, "p_valor": np.nan}
    obs = _spearman(s[x], s[y])
    grupos = [g[y].to_numpy() for _, g in s.groupby("empresa", sort=True)]
    xp = s[x].to_numpy()
    rng = np.random.default_rng(seed)
    extremos = 0
    for _ in range(int(n_permutations)):
        yp = np.concatenate([rng.permutation(g) for g in grupos])
        extremos += abs(_spearman(xp, yp)) >= abs(obs) - 1e-12
    return {"n": n, "rho": obs, "p_valor": (extremos + 1) / (n_permutations + 1)}

def teste_sinal_exato(valores):
    s = pd.Series(valores).dropna()
    positivos, negativos = int((s > 0).sum()), int((s < 0).sum())
    n = positivos + negativos
    if not n:
        p = np.nan
    else:
        k = min(positivos, negativos)
        p = min(1.0, 2 * sum(math.comb(n, j) for j in range(k + 1)) / (2 ** n))
    return {"n": n, "positivos": positivos, "negativos": negativos, "p_valor": p}

def executar_hipoteses(df, n_permutations=N_PERMUTATIONS):
    """Operacionaliza as hipóteses já definidas na página de pesquisa."""
    base = df.copy()
    if "divida_liquida_ebitda" not in base and {"divida_liquida", "ebitda"}.issubset(base):
        base["divida_liquida_ebitda"] = base["divida_liquida"] / base["ebitda"].replace(0, np.nan)
    specs = [
        ("H1", "Alavancagem × peso do resultado financeiro", "divida_liquida_ebitda", "peso_resultado_financeiro",
         "Positiva", "Maior alavancagem associada a maior peso do resultado financeiro."),
        ("H1", "Peso do resultado financeiro × margem líquida", "peso_resultado_financeiro", "margem_liquida",
         "Negativa", "Maior consumo do EBIT pelo resultado financeiro associado a menor margem líquida."),
        ("H2", "Depreciação/receita × margem líquida", "depreciacao_receita", "margem_liquida",
         "Negativa", "Maior intensidade de depreciação e amortização associada a menor margem líquida."),
    ]
    rows = []
    for h, titulo, x, y, direcao, descricao in specs:
        if x not in base or y not in base:
            r = {"n": 0, "rho": np.nan, "p_valor": np.nan}
        else:
            r = correlacao_permutacao(base, x, y, n_permutations)
        rows.append({"hipotese": h, "relacao": titulo, "x": x, "y": y,
                     "n": r["n"], "spearman": r["rho"], "p_valor": r["p_valor"],
                     "direcao_esperada": direcao, "descricao": descricao})
    base["diferenca_fco_lucro"] = base["fluxo_caixa_operacional"] - base["lucro_liquido"]
    h3 = teste_sinal_exato(base["diferenca_fco_lucro"])
    rows.append({"hipotese": "H3", "relacao": "FCO − lucro líquido (teste exato dos sinais)",
                 "x": "fluxo_caixa_operacional", "y": "lucro_liquido", "n": h3["n"],
                 "spearman": np.nan, "p_valor": h3["p_valor"],
                 "direcao_esperada": "FCO acima do lucro", "descricao":
                 f"FCO acima em {h3['positivos']} observações e abaixo em {h3['negativos']}."})
    return pd.DataFrame(rows), h3
