# -*- coding: utf-8 -*-
"""Análises de correlação entre os indicadores financeiros das operadoras."""
import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from analytics.analise_exploratoria import (  # noqa: E402
    LABELS, VARIABLES, carregar_base, correlacoes, diagnostico_amostra,
)

st.title("🔗 Análise de correlação")
st.markdown(
    "Associações entre indicadores financeiros das três operadoras, calculadas "
    "exclusivamente com as DFP consolidadas já utilizadas no projeto (2020–2025)."
)

try:
    base = carregar_base()
except (FileNotFoundError, RuntimeError, Exception) as exc:
    st.error(f"Não foi possível carregar a base oficial: {exc}")
    st.stop()

diag = diagnostico_amostra(base)
c1, c2, c3 = st.columns(3)
c1.metric("Observações", diag["observacoes"])
c2.metric("Empresas", diag["empresas"])
c3.metric("Período", f"{min(diag['anos'])}–{max(diag['anos'])}")

st.warning(
    "Limitação metodológica: são apenas 18 observações anuais (seis por empresa). "
    "Os coeficientes abaixo são exploratórios. Não apresentamos p-valores, "
    "intervalos de confiança ou conclusões causais, pois a amostra é pequena, "
    "tem dependência temporal e mistura diferenças entre empresas."
)

st.subheader("1. Correlações entre indicadores")
recortes = ["Conjunto (18 observações)", *sorted(base["empresa"].unique())]
recorte = st.selectbox("Recorte da análise", recortes)
corr = correlacoes(base)
sub = corr[corr["recorte"] == recorte]
metodo = st.radio("Coeficiente", ["Pearson", "Spearman"], horizontal=True)
col = metodo.lower()
matriz = pd.DataFrame(index=VARIABLES, columns=VARIABLES, dtype=float)
for var in VARIABLES:
    matriz.loc[var, var] = 1.0
for row in sub.itertuples():
    matriz.loc[row.variavel_x, row.variavel_y] = getattr(row, col)
    matriz.loc[row.variavel_y, row.variavel_x] = getattr(row, col)

fig = px.imshow(
    matriz.astype(float), x=[LABELS[x] for x in VARIABLES],
    y=[LABELS[x] for x in VARIABLES], zmin=-1, zmax=1,
    color_continuous_midpoint=0, text_auto=".2f",
    aspect="auto", title=f"Matriz de correlação · {metodo}",
)
fig.update_layout(height=560, margin=dict(l=10, r=10, t=60, b=150))
st.plotly_chart(fig, use_container_width=True)
st.caption(
    "Pearson mede associação linear; Spearman mede associação monotônica por "
    "postos. Correlação não implica causalidade. No recorte por empresa, n ≤ 6."
)

tabela = sub.copy()
tabela["variavel_x"] = tabela["variavel_x"].map(LABELS)
tabela["variavel_y"] = tabela["variavel_y"].map(LABELS)
st.dataframe(
    tabela[["variavel_x", "variavel_y", "n", "pearson", "spearman"]].round(3),
    hide_index=True, use_container_width=True,
)
st.download_button(
    "Baixar correlações (CSV)",
    data=corr.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"),
    file_name="correlacoes_indicadores.csv", mime="text/csv",
)

st.subheader("2. Diagnóstico da amostra")
st.dataframe(
    pd.DataFrame([
        {"Empresa": empresa, "Observações": info["count"],
         "Ano inicial": info["min"], "Ano final": info["max"]}
        for empresa, info in diag["por_empresa"].items()
    ]),
    hide_index=True, use_container_width=True,
)
st.info(diag["limite"])

st.subheader("3. Como esta análise se conecta às demais etapas da Sprint 4")
st.markdown(
    """
    - **Testes das hipóteses:** a página *Testes das hipóteses* apresenta Spearman
      intraempresa com permutação estratificada para H1 e H2 e o teste exato dos
      sinais para H3.
    - **Valores reais:** a página *Projeções e valores reais* permite converter
      receita, EBITDA e lucro para reais de dezembro do ano-base selecionado,
      usando a série de IPCA incluída no projeto.
    - **Cenários até 2028:** na mesma página estão as tendências lineares
      indicativas de receita, EBITDA e lucro, com intervalos aproximados de
      predição e cenários de sensibilidade.
    """
)
st.info(
    "As correlações desta página são exploratórias e descritivas. O recorte "
    "conjunto pode refletir diferenças estruturais entre empresas; o recorte "
    "intraempresa reduz essa mistura, mas não elimina a dependência temporal. "
    "Nenhuma correlação demonstra causalidade."
)
st.caption(
    "Fonte: CVM — DFP consolidadas, mesma base analítica das Sprints 2 e 3. "
    "Elaboração própria. Nenhum dado foi incluído ou removido."
)
