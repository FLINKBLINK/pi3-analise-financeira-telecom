# -*- coding: utf-8 -*-
"""Projeções financeiras e valores reais corrigidos pelo IPCA."""
import sys
from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
import dados as d
from analytics.projecoes import corrigir_ipca, carregar_ipca, projetar_painel

st.title("📈 Projeções e valores reais")
st.markdown("Projeções indicativas de receita, EBITDA e lucro líquido; comparação dos valores históricos em reais de 2025.")
painel = d.carregar_painel()
empresas, anos = d.filtros(painel)
base = d.filtrar(painel, empresas, anos)
horizonte = st.slider("Horizonte de projeção (anos)", 1, 3, 3)
proj = projetar_painel(base, horizonte)
if proj.empty:
    st.warning("Não há série suficiente para projetar no recorte selecionado.")
else:
    indicador = st.selectbox("Indicador projetado", sorted(proj.indicador.unique()))
    p = proj[proj.indicador == indicador]
    fig = px.line(p, x="ano", y="previsao", color="empresa", markers=True, error_y=(p.previsao-p.limite_inferior), error_y_minus=(p.limite_superior-p.previsao), title=f"{indicador} · tendência linear")
    fig.update_layout(yaxis_title="R$ (nominal)", xaxis_title="Ano")
    st.plotly_chart(fig, use_container_width=True)
    st.dataframe(p[["empresa","ano","previsao","limite_inferior","limite_superior","cenario_baixo","cenario_alto"]].round(2), hide_index=True, use_container_width=True)
    st.caption("Intervalos aproximados de predição a 95%, calculados a partir do erro residual da tendência linear. Cenários baixo/alto usam ±1 erro residual. Com seis pontos por empresa, extrapolações são sensíveis e não equivalem a previsões robustas.")
st.divider()
st.subheader("Correção monetária pelo IPCA")
ipca = carregar_ipca()
ano_base = st.selectbox("Ano-base dos valores reais", sorted(ipca.ano.astype(int).tolist()), index=sorted(ipca.ano.astype(int).tolist()).index(2025))
reais = corrigir_ipca(base, ano_base=ano_base, ipca=ipca)
opcoes = [("receita_liquida_real","Receita líquida"),("ebitda_real","EBITDA"),("lucro_liquido_real","Lucro líquido")]
selecionado = st.selectbox("Série histórica em valores reais", [x[1] for x in opcoes])
coluna = dict((b,a) for a,b in opcoes)[selecionado]
fig2 = px.line(reais, x="ano", y=coluna, color="empresa", markers=True, title=f"{selecionado} · R$ de dezembro de {ano_base}")
fig2.update_layout(yaxis_title="R$ constantes", xaxis_title="Ano")
st.plotly_chart(fig2, use_container_width=True)
st.dataframe(reais[["empresa","ano","fator_ipca","receita_liquida_real","ebitda_real","lucro_liquido_real"]].round(2), hide_index=True, use_container_width=True)
st.caption("Deflator: IPCA acumulado de dezembro a dezembro. Para converter o valor de cada exercício a preços de dezembro do ano-base, multiplicamos pelos fatores dos anos posteriores até o ano-base. Fonte: IBGE, série histórica do IPCA. Valores de 2020–2025, sem alterar a base financeira original.")
st.markdown("[Série histórica oficial do IPCA — IBGE](https://www.ibge.gov.br/estatisticas/economicas/precos-e-custos/9256-indice-nacional-de-precos-ao-consumidor-am-plo.html?=&t=series-historicas)")
