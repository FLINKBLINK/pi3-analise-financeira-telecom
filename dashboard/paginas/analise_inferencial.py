# -*- coding: utf-8 -*-
"""Resultados inferenciais das hipóteses H1, H2 e H3."""
import sys
from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
# Streamlit Cloud pode manter a raiz do repositório no fim de sys.path.
# Nesse caso, um pacote externo chamado "analytics" pode ganhar prioridade.
# Coloca a raiz explicitamente na primeira posição antes do import local.
root_str = str(ROOT)
if root_str in sys.path:
    sys.path.remove(root_str)
sys.path.insert(0, root_str)
import dados as d
from analytics.inferencia import executar_hipoteses

st.title("📐 Testes das hipóteses")
st.markdown("Avaliação estatística das três hipóteses de pesquisa, usando exclusivamente as demonstrações consolidadas DFP já presentes no projeto.")
painel = d.carregar_painel()
empresas, anos = d.filtros(painel)
base = d.filtrar(painel, empresas, anos)
st.caption(f"{len(base)} observações · {len(empresas)} empresas · {anos[0]}–{anos[1]}.")
st.warning("A amostra é pequena (até 18 observações e seis anos por empresa). Os testes são exploratórios: não demonstram causalidade, e os p-valores não devem ser interpretados como evidência confirmatória.")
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
st.dataframe(exib[["Hipótese","Relação testada","n","ρ de Spearman","p-valor","Direção esperada"]].round(4), hide_index=True, use_container_width=True)
fig = px.bar(resultados.dropna(subset=["spearman"]), x="relacao", y="spearman", range_y=[-1,1], title="Associações de Spearman")
fig.add_hline(y=0, line_dash="dash")
fig.update_layout(height=380, xaxis_title="", yaxis_title="ρ de Spearman")
st.plotly_chart(fig, use_container_width=True)
a,b,c = st.columns(3)
a.metric("Anos válidos no teste H3", h3["n"])
b.metric("FCO acima do lucro", h3["positivos"])
c.metric("p-valor exato H3", f'{h3["p_valor"]:.4f}' if pd.notna(h3["p_valor"]) else "—")
st.caption("Nas permutações de Spearman, os valores são permutados dentro de cada empresa. Isso reduz a mistura entre companhias, mas não elimina a dependência temporal. O teste de sinais ignora empates.")
st.download_button("Baixar resultados (CSV)", resultados.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"), "testes_hipoteses_h1_h3.csv", "text/csv")
st.caption(d.FONTE)
