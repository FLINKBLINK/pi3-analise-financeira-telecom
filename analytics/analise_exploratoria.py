# -*- coding: utf-8 -*-
"""Análises exploratórias reproduzíveis sobre a base DFP já consolidada.

Não coleta novas fontes nem altera o banco original. Com apenas 18 observações
(3 empresas x 6 exercícios), os coeficientes são tratados como exploratórios:
não são apresentados p-valores, intervalos de confiança ou causalidade.
"""
from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "database" / "telecom.db"
EXPORTS = ROOT / "data" / "exports"

VARIABLES = [
    "margem_liquida",
    "margem_ebitda",
    "margem_fco",
    "endividamento_geral",
    "peso_resultado_financeiro",
    "depreciacao_receita",
]
LABELS = {
    "margem_liquida": "Margem líquida",
    "margem_ebitda": "Margem EBITDA",
    "margem_fco": "Margem FCO",
    "endividamento_geral": "Endividamento geral",
    "peso_resultado_financeiro": "Peso do resultado financeiro",
    "depreciacao_receita": "Depreciação / Receita",
}


def carregar_base(db_path: Path = DB) -> pd.DataFrame:
    """Lê exclusivamente as views do banco oficial do projeto."""
    if not db_path.exists():
        raise FileNotFoundError(f"Banco não encontrado: {db_path}")
    with sqlite3.connect(f"file:{db_path.resolve()}?mode=ro", uri=True) as conn:
        tables = {r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type IN ('table','view')"
        )}
        required = {"vw_base_analitica", "vw_indicadores"}
        if not required.issubset(tables):
            raise RuntimeError("O banco não contém as views analíticas esperadas. Rode o pipeline existente.")
        df = pd.read_sql_query(
            """SELECT b.empresa, b.ano, i.margem_liquida, i.margem_ebitda,
                      i.margem_fco, i.endividamento_geral,
                      i.peso_resultado_financeiro, i.depreciacao_receita
               FROM vw_base_analitica b
               JOIN vw_indicadores i USING (empresa, ano)
               ORDER BY b.empresa, b.ano""",
            conn,
        )
    if df.empty:
        raise RuntimeError("As views existem, mas não retornaram observações.")
    return df


def correlacoes(df: pd.DataFrame) -> pd.DataFrame:
    """Pearson e Spearman por par, no conjunto e dentro de cada empresa."""
    scopes = [("Conjunto (18 observações)", df)]
    scopes.extend((empresa, grupo) for empresa, grupo in df.groupby("empresa"))
    rows = []
    for scope, sample in scopes:
        for i, x in enumerate(VARIABLES):
            for y in VARIABLES[i + 1:]:
                pair = sample[[x, y]].replace([np.inf, -np.inf], np.nan).dropna()
                n = len(pair)
                pearson = pair[x].corr(pair[y], method="pearson") if n >= 3 else np.nan
                spearman = (
                    pair[x].rank(method="average").corr(
                        pair[y].rank(method="average"), method="pearson"
                    )
                    if n >= 3 else np.nan
                )
                rows.append({
                    "recorte": scope, "variavel_x": x, "variavel_y": y,
                    "n": n, "pearson": pearson, "spearman": spearman,
                })
    return pd.DataFrame(rows)


def diagnostico_amostra(df: pd.DataFrame) -> dict:
    counts = df.groupby("empresa")["ano"].agg(["count", "min", "max"])
    return {
        "observacoes": int(len(df)),
        "empresas": int(df["empresa"].nunique()),
        "anos": sorted(int(a) for a in df["ano"].unique()),
        "por_empresa": counts.to_dict(orient="index"),
        "limite": (
            "A série anual tem no máximo seis pontos por empresa. Correlações "
            "descrevem associação nesta amostra e podem refletir tendências "
            "temporais ou diferenças estruturais entre companhias. Não sustentam "
            "inferência causal nem testes confirmatórios com poder adequado."
        ),
    }


def executar(db_path: Path = DB, export_dir: Path = EXPORTS) -> tuple[pd.DataFrame, dict]:
    base = carregar_base(db_path)
    resultado = correlacoes(base)
    export_dir.mkdir(parents=True, exist_ok=True)
    resultado.to_csv(export_dir / "correlacoes_sprint4.csv", index=False,
                     sep=";", decimal=",", encoding="utf-8-sig")
    pd.DataFrame([diagnostico_amostra(base)]).to_json(
        export_dir / "diagnostico_amostra_sprint4.json",
        orient="records", force_ascii=False, indent=2,
    )
    return resultado, diagnostico_amostra(base)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=DB)
    parser.add_argument("--exports", type=Path, default=EXPORTS)
    args = parser.parse_args()
    resultado, diagnostico = executar(args.db, args.exports)
    print(f"Observações: {diagnostico['observacoes']} | empresas: {diagnostico['empresas']}")
    print(diagnostico["limite"])
    print(f"Exportado: {args.exports / 'correlacoes_sprint4.csv'}")
    print(resultado.to_string(index=False))


if __name__ == "__main__":
    main()
