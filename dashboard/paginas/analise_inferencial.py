# -*- coding: utf-8 -*-
"""Resultados inferenciais das hipóteses H1, H2 e H3."""
import importlib.util
import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import dados as d

# Carrega explicitamente o módulo do repositório. O nome genérico
# "analytics" pode colidir com pacotes de terceiros instalados no Cloud.
# A importação por caminho garante que a página use a implementação local
# de H1–H3, independentemente da ordem de sys.path ou de sys.modules.
CAMINHO_INFERENCIA = ROOT / "analytics" / "inferencia.py"
SPEC_INFERENCIA = importlib.util.spec_from_file_location(
    "_telecom_analytics_inferencia", CAMINHO_INFERENCIA
)
if SPEC_INFERENCIA is None or SPEC_INFERENCIA.loader is None:
    raise ImportError(
        f"Não foi possível carregar o módulo de inferência local: {CAMINHO_INFERENCIA}"
    )
MODULO_INFERENCIA = importlib.util.module_from_spec(SPEC_INFERENCIA)
SPEC_INFERENCIA.loader.exec_module(MODULO_INFERENCIA)
executar_hipoteses = MODULO_INFERENCIA.executar_hipoteses

st.title("📐 Testes das hipóteses")
st.markdown("Avaliação estatística das três hipóteses de pesquisa, usando exclusivamente as demonstrações consolidadas DFP já presentes no projeto.")
painel = d.carregar_painel()
empresas, anos = d.filtros(painel)
base = d.filtrar(painel, empresas, anos)
st.caption(f"{len(base)} observações · {len(empresas)} empresas · {anos[0]}–{anos[1]}.")
st.warning("A amostra é pequena (até 18 observações e seis anos por empresa). Os testes são exploratórios: não demonstram causalidade e não controlam a dependência temporal entre anos da mesma empresa.")
nperm = st.select_slider("Permutações para os testes de Spearman", options=[999, 4999, 9999], value=4999)
resultados, h3 = executar_hipoteses(base, nperm)
if "erro" in resultados.columns and resultados["erro"].fillna("").ne("").any():
    faltantes = sorted({c for item in resultados["erro"].dropna() for c in item.split(", ") if c})
    st.warning("Alguns testes não puderam ser calculados porque faltam colunas na base: " + ", ".join(faltantes) + ". Confira a versão do banco `database/telecom.db` e execute novamente o pipeline ETL se necessário.")
st.subheader("H1 · Estrutura de endividamento")
st.write("A hipótese propõe que a alavancagem aumenta o peso do resultado financeiro e que esse peso comprime a margem líquida.")
st.subheader("H2 · Intensidade de capital")
st.write("A hipótese propõe que maior depreciação e amortização em relação à receita reduz a margem líquida.")
st.subheader("H3 · Qualidade do resultado")
st.write("Comparamos o fluxo de caixa operacional (FCO) com o lucro líquido. O teste de sinais avalia se o FCO fica acima do lucro com frequência diferente de 50%.")
rotulos = {"H1": "Endividamento e resultado financeiro", "H2": "Intensidade de capital", "H3": "Geração de caixa"}
exib = resultados.copy()
exib["Hipótese"] = exib.hipotese.map(rotulos)
exib = exib.rename(columns={"relacao":"Relação testada","n":"n","spearman":"ρ de Spearman","p_valor":"p-valor","direcao_esperada":"Direção esperada"})
exib["p-valor"] = exib.apply(
    lambda linha: (
        f'{linha["p-valor"]:.8f}'.replace(".", ",")
        if linha["hipotese"] == "H3" and pd.notna(linha["p-valor"])
        else f'{linha["p-valor"]:.2e}' if pd.notna(linha["p-valor"]) else "—"
    ),
    axis=1,
)
st.dataframe(
    exib[["Hipótese","Relação testada","n","ρ de Spearman","p-valor","Direção esperada"]].round(4),
    hide_index=True, use_container_width=True
)
fig = px.bar(resultados.dropna(subset=["spearman"]), x="relacao", y="spearman", range_y=[-1,1], title="Associações de Spearman")
fig.add_hline(y=0, line_dash="dash")
fig.update_layout(height=380, xaxis_title="", yaxis_title="ρ de Spearman")
st.plotly_chart(fig, use_container_width=True)
a,b,c = st.columns(3)
a.metric("Anos válidos no teste H3", h3["n"])
b.metric("FCO acima do lucro", h3["positivos"])
c.metric("p-valor exato H3", f'{h3["p_valor"]:.8f}'.replace(".", ",") if pd.notna(h3["p_valor"]) else "—")
st.caption("O Spearman é calculado com postos dentro de cada empresa, e as permutações preservam os grupos. Isso avalia associação relativa dentro das companhias, mas não elimina a dependência temporal. O teste de sinais ignora empates. p-valores de permutação são estimativas Monte Carlo; H3 usa cálculo exato.")
st.download_button("Baixar resultados (CSV)", resultados.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"), "testes_hipoteses_h1_h3.csv", "text/csv")
st.caption(d.FONTE)
