# -*- coding: utf-8 -*-
"""Testes exploratórios das hipóteses H1–H3 com a base DFP consolidada."""
from __future__ import annotations
import math
import numpy as np
import pandas as pd

SEED = 20261128
N_PERMUTATIONS = 9999

def _spearman(x, y):
    """Correlação de Spearman simples, preservada para compatibilidade e testes."""
    sx = pd.to_numeric(pd.Series(x), errors="coerce")
    sy = pd.to_numeric(pd.Series(y), errors="coerce")
    pares = pd.concat([sx, sy], axis=1).dropna()
    if len(pares) < 2:
        return np.nan
    rx = pares.iloc[:, 0].rank(method="average").to_numpy(dtype=float)
    ry = pares.iloc[:, 1].rank(method="average").to_numpy(dtype=float)
    return _correlacao_pearson(rx, ry)

def preparar_variaveis(df):
    """Garante os indicadores usados nos testes, calculando-os da camada financeira."""
    # Evita que df["coluna"] retorne um DataFrame quando há rótulos repetidos.
    base = df.loc[:, ~df.columns.duplicated(keep="first")].copy()
    # Algumas versões/views do banco podem entregar somente as contas financeiras.
    derivadas = {
        "margem_liquida": ("lucro_liquido", "receita_liquida"),
        "divida_liquida_ebitda": ("divida_liquida", "ebitda"),
        "depreciacao_receita": ("depreciacao_amortizacao", "receita_liquida"),
    }
    for destino, (num, den) in derivadas.items():
        if destino not in base.columns and {num, den}.issubset(base.columns):
            denominador = pd.to_numeric(base[den], errors="coerce").replace(0, np.nan)
            base[destino] = pd.to_numeric(base[num], errors="coerce") / denominador

    if "peso_resultado_financeiro" not in base.columns and {
        "resultado_financeiro", "resultado_operacional"
    }.issubset(base.columns):
        ebit = pd.to_numeric(base["resultado_operacional"], errors="coerce")
        base["peso_resultado_financeiro"] = (
            -pd.to_numeric(base["resultado_financeiro"], errors="coerce")
            / ebit.where(ebit > 0)
        )

    if "divida_liquida_ebitda" not in base.columns and {
        "divida_liquida", "ebitda"
    }.issubset(base.columns):
        ebitda = pd.to_numeric(base["ebitda"], errors="coerce")
        base["divida_liquida_ebitda"] = (
            pd.to_numeric(base["divida_liquida"], errors="coerce")
            / ebitda.where(ebitda > 0)
        )
    return base

def _ranks_por_empresa(df, coluna):
    """Converte cada série em postos dentro da própria empresa."""
    ranks = pd.Series(index=df.index, dtype=float)
    for _, indices in df.groupby("empresa", sort=True).groups.items():
        ranks.loc[indices] = df.loc[indices, coluna].rank(method="average")
    return ranks.to_numpy(dtype=float)


def _correlacao_pearson(x, y):
    """Correlação entre postos já calculados."""
    if len(x) < 2 or np.std(x) == 0 or np.std(y) == 0:
        return np.nan
    return float(np.corrcoef(x, y)[0, 1])


def correlacao_permutacao(df, x, y, n_permutations=N_PERMUTATIONS, seed=SEED):
    """Spearman estratificado: postos e permutações são calculados por empresa."""
    # Protege também chamadas diretas que não passaram por preparar_variaveis().
    df = df.loc[:, ~df.columns.duplicated(keep="first")].copy()
    required = ["empresa", x, y]
    missing = [c for c in required if c not in df.columns]
    if missing:
        return {"n": 0, "rho": np.nan, "p_valor": np.nan, "erro": missing}
    s = df[required].replace([np.inf, -np.inf], np.nan).dropna().reset_index(drop=True)
    n = len(s)
    if n < 5 or s.empresa.nunique() < 2:
        return {"n": n, "rho": np.nan, "p_valor": np.nan}

    rx = _ranks_por_empresa(s, x)
    ry = _ranks_por_empresa(s, y)
    obs = _correlacao_pearson(rx, ry)
    grupos = [
        np.asarray(list(indices), dtype=int)
        for indices in s.groupby("empresa", sort=True).groups.values()
    ]
    rng = np.random.default_rng(seed)
    extremos = 0
    for _ in range(int(n_permutations)):
        yp = ry.copy()
        for indices in grupos:
            yp[indices] = rng.permutation(yp[indices])
        rho_perm = _correlacao_pearson(rx, yp)
        extremos += abs(rho_perm) >= abs(obs) - 1e-12
    return {
        "n": n,
        "rho": obs,
        "p_valor": (extremos + 1) / (n_permutations + 1),
    }
def teste_sinal_exato(valores):
    """Teste de sinais; normaliza entradas tabulares defensivamente."""
    # Se uma view entregar colunas repetidas, a operação pode produzir um
    # DataFrame. Para esta hipótese existe uma única diferença por observação;
    # mantém-se a primeira coluna, tal como no tratamento dos demais indicadores.
    if isinstance(valores, pd.DataFrame):
        if valores.shape[1] == 0:
            valores = pd.Series(dtype=float)
        else:
            valores = valores.iloc[:, 0]
    s = pd.to_numeric(pd.Series(valores), errors="coerce").dropna()
    positivos, negativos = int((s > 0).sum()), int((s < 0).sum())
    n = positivos + negativos
    if not n:
        p = np.nan
    else:
        k = min(positivos, negativos)
        p = min(1.0, 2 * sum(math.comb(n, j) for j in range(k + 1)) / (2 ** n))
    return {"n": n, "positivos": positivos, "negativos": negativos, "p_valor": p}

def executar_hipoteses(df, n_permutations=N_PERMUTATIONS):
    """Operacionaliza as hipóteses H1, H2 e H3."""
    base = preparar_variaveis(df)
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
        r = correlacao_permutacao(base, x, y, n_permutations)
        erro = ", ".join(r.get("erro", []))
        rows.append({"hipotese": h, "relacao": titulo, "x": x, "y": y,
                     "n": r["n"], "spearman": r["rho"], "p_valor": r["p_valor"],
                     "direcao_esperada": direcao, "descricao": descricao, "erro": erro})
    if {"fluxo_caixa_operacional", "lucro_liquido"}.issubset(base.columns):
        diferenca = (pd.to_numeric(base["fluxo_caixa_operacional"], errors="coerce")
                     - pd.to_numeric(base["lucro_liquido"], errors="coerce"))
        h3 = teste_sinal_exato(diferenca)
    else:
        h3 = {"n": 0, "positivos": 0, "negativos": 0, "p_valor": np.nan}
    rows.append({"hipotese": "H3", "relacao": "FCO − lucro líquido (teste exato dos sinais)",
                 "x": "fluxo_caixa_operacional", "y": "lucro_liquido", "n": h3["n"],
                 "spearman": np.nan, "p_valor": h3["p_valor"],
                 "direcao_esperada": "FCO acima do lucro",
                 "descricao": f"FCO acima em {h3['positivos']} observações e abaixo em {h3['negativos']}.",
                 "erro": ""})
    return pd.DataFrame(rows), h3
