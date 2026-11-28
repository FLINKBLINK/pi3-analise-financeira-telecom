# -*- coding: utf-8 -*-
"""Projeções indicativas e comparação histórica em valores reais pelo IPCA."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import dados as d
from analytics.projecoes import carregar_ipca, corrigir_ipca, projetar_painel

st.title("📈 Projeções e valores reais")
st.markdown(
    "Evolução histórica, cenários indicativos até 2028 e comparação em reais "
    "corrigidos pelo IPCA. Os dados contábeis originais permanecem nominais no banco."
)

painel = d.carregar_painel()
empresas, anos = d.filtros(painel)
base = d.filtrar(painel, empresas, anos).sort_values(["empresa", "ano"])
ipca = carregar_ipca()
anos_ipca = sorted(ipca.ano.astype(int).tolist())

# -------------------------------------------------------------------
# 1. PROJEÇÕES: RECEITA, EBITDA E LUCRO
# -------------------------------------------------------------------
st.header("1. Cenários indicativos até 2028")
st.caption(
    "Tendência linear simples ajustada separadamente para cada empresa e indicador. "
    "A faixa sombreada representa intervalo aproximado de predição de 95%; não é "
    "guidance das companhias nem previsão validada."
)

col1, col2 = st.columns([1, 1])
with col1:
    indicador = st.selectbox(
        "Indicador projetado",
        ["Receita líquida", "EBITDA", "Lucro líquido"],
        key="proj_indicador",
    )
with col2:
    horizonte = st.slider("Horizonte (anos)", 1, 3, 3, key="proj_horizonte")

proj = projetar_painel(base, horizonte)
p = proj[proj["indicador"] == indicador].copy() if not proj.empty else pd.DataFrame()

if p.empty:
    st.warning(
        "Não há observações suficientes no período selecionado para calcular "
        "as projeções. Selecione ao menos quatro exercícios válidos por empresa."
    )
else:
    coluna_historica = {
        "Receita líquida": "receita_liquida",
        "EBITDA": "ebitda",
        "Lucro líquido": "lucro_liquido",
    }[indicador]
    fig = go.Figure()
    for empresa in d.EMPRESAS:
        if empresa not in empresas:
            continue
        hist = base[base.empresa == empresa].dropna(subset=[coluna_historica]).sort_values("ano")
        futuro = p[p.empresa == empresa].sort_values("ano")
        if hist.empty or futuro.empty:
            continue
        cor = d.CORES[empresa]
        fig.add_trace(go.Scatter(
            x=hist.ano, y=hist[coluna_historica] / 1e6,
            mode="lines+markers", name=f"{empresa} · histórico",
            line=dict(color=cor, width=2.5),
            hovertemplate=f"{empresa}<br>Ano %{{x}}<br>R$ %{{y:,.1f}} mi<extra></extra>",
        ))
        x_faixa = [int(hist.ano.max()), *futuro.ano.tolist()]
        y_inf = [float(hist[coluna_historica].iloc[-1] / 1e6), *(
            futuro.limite_inferior.to_numpy() / 1e6
        )]
        y_sup = [float(hist[coluna_historica].iloc[-1] / 1e6), *(
            futuro.limite_superior.to_numpy() / 1e6
        )]
        fig.add_trace(go.Scatter(
            x=x_faixa, y=y_inf, mode="lines", line=dict(width=0),
            showlegend=False, hoverinfo="skip",
        ))
        rgb = tuple(int(cor[i:i + 2], 16) for i in (1, 3, 5))
        fig.add_trace(go.Scatter(
            x=x_faixa, y=y_sup, mode="lines", line=dict(width=0),
            fill="tonexty",
            fillcolor=f"rgba({rgb[0]}, {rgb[1]}, {rgb[2]}, 0.14)",
            showlegend=False, hoverinfo="skip",
        ))
        fig.add_trace(go.Scatter(
            x=futuro.ano, y=futuro.previsao / 1e6,
            mode="lines+markers", name=f"{empresa} · tendência",
            line=dict(color=cor, width=2.5, dash="dash"),
            marker=dict(symbol="diamond", size=9),
            customdata=np.column_stack([
                futuro.limite_inferior / 1e6,
                futuro.limite_superior / 1e6,
            ]),
            hovertemplate=(
                f"{empresa}<br>Ano %{{x}}<br>Tendência: R$ %{{y:,.1f}} mi"
                "<br>Intervalo aprox.: R$ %{customdata[0]:,.1f} a "
                "R$ %{customdata[1]:,.1f} mi<extra></extra>"
            ),
        ))
    fig.add_vline(x=int(base.ano.max()) + 0.5, line_dash="dot", line_color="#888")
    fig.update_layout(
        height=500, hovermode="x unified",
        xaxis_title="Exercício", yaxis_title="R$ milhões",
        legend=dict(orientation="h", y=1.12),
        margin=dict(l=10, r=10, t=55, b=10),
    )
    fig.update_xaxes(dtick=1)
    fig.update_yaxes(tickformat=",.0f", zeroline=True)
    st.plotly_chart(fig, use_container_width=True)

    tabela = p[[
        "empresa", "ano", "previsao", "limite_inferior", "limite_superior",
        "cenario_baixo", "cenario_alto",
    ]].copy()
    tabela = tabela.rename(columns={
        "empresa": "Empresa", "ano": "Ano", "previsao": "Tendência",
        "limite_inferior": "Limite inferior (95%)",
        "limite_superior": "Limite superior (95%)",
        "cenario_baixo": "Cenário baixo (±1 erro)",
        "cenario_alto": "Cenário alto (±1 erro)",
    })
    for col in tabela.columns[2:]:
        tabela[col] = tabela[col].map(lambda x: d.num_br(x / 1e6, 1) if pd.notna(x) else "–")
    st.dataframe(tabela, hide_index=True, use_container_width=True)

    ano_final = int(p.ano.max())
    destaques = p[p.ano == ano_final]
    st.subheader(f"Leitura do cenário para {ano_final}")
    cards = st.columns(len(destaques))
    for card, row in zip(cards, destaques.itertuples()):
        card.metric(
            row.empresa,
            d.fmt_milhoes(row.previsao),
            help=(
                f"Intervalo aproximado de predição: {d.fmt_milhoes(row.limite_inferior)} "
                f"a {d.fmt_milhoes(row.limite_superior)}."
            ),
        )
    st.caption(
        "Método: regressão linear simples sobre os exercícios selecionados; "
        "intervalo aproximado de predição com erro residual e quantil t de Student. "
        "Com seis pontos anuais, a reta é sensível a observações extremas e pode "
        "não capturar mudanças recentes de trajetória."
    )

# -------------------------------------------------------------------
# 2. VALORES REAIS: IPCA
# -------------------------------------------------------------------
st.divider()
st.header("2. Evolução em valores reais")
st.markdown(
    "Os valores históricos são convertidos para poder de compra de dezembro do "
    "ano-base selecionado. A correção é aplicada somente nesta camada analítica."
)
ano_base = st.selectbox(
    "Ano-base dos valores reais", anos_ipca,
    index=anos_ipca.index(2025) if 2025 in anos_ipca else len(anos_ipca) - 1,
)
reais = corrigir_ipca(base, ano_base=ano_base, ipca=ipca)

opcoes_reais = {
    "Receita líquida": ("receita_liquida", "receita_liquida_real"),
    "EBITDA": ("ebitda", "ebitda_real"),
    "Lucro líquido": ("lucro_liquido", "lucro_liquido_real"),
}
indicador_real = st.selectbox("Indicador histórico", list(opcoes_reais), key="ipca_indicador")
nominal_col, real_col = opcoes_reais[indicador_real]
empresa_real = st.selectbox("Empresa para comparar nominal e real", empresas, key="ipca_empresa")

g = reais[reais.empresa == empresa_real].sort_values("ano")
fig2 = go.Figure()
fig2.add_trace(go.Scatter(
    x=g.ano, y=g[nominal_col] / 1e6, mode="lines+markers",
    name="Valor nominal", line=dict(width=2, dash="dot"),
))
fig2.add_trace(go.Scatter(
    x=g.ano, y=g[real_col] / 1e6, mode="lines+markers",
    name=f"Valor real · R$ de dez/{ano_base}", line=dict(width=3),
))
fig2.update_layout(
    height=390, hovermode="x unified", xaxis_title="Exercício",
    yaxis_title="R$ milhões", margin=dict(l=10, r=10, t=35, b=10),
)
fig2.update_xaxes(dtick=1)
fig2.update_yaxes(tickformat=",.0f")
st.plotly_chart(fig2, use_container_width=True)

if len(g) >= 2:
    inicio, fim = g.iloc[0], g.iloc[-1]
    anos_intervalo = int(fim.ano - inicio.ano)
    cagr_nominal = d.cagr(inicio[nominal_col], fim[nominal_col], anos_intervalo)
    cagr_real = d.cagr(inicio[real_col], fim[real_col], anos_intervalo)
    a, b, c = st.columns(3)
    a.metric("Valor nominal no início", d.fmt_milhoes(inicio[nominal_col]))
    b.metric("Valor real no final", d.fmt_milhoes(fim[real_col]))
    c.metric("CAGR real do período", d.fmt_pct(cagr_real))
    st.caption(
        f"{empresa_real}: CAGR nominal de {d.fmt_pct(cagr_nominal)} e CAGR real de "
        f"{d.fmt_pct(cagr_real)} entre {int(inicio.ano)} e {int(fim.ano)}. "
        "O CAGR só é calculado quando os valores inicial e final são positivos."
    )

# Comparativo de crescimento real entre empresas
st.subheader("Crescimento real acumulado no período")
crescimento = []
for empresa in empresas:
    serie = reais[reais.empresa == empresa].sort_values("ano")
    if len(serie) < 2:
        continue
    inicial, final = serie.iloc[0], serie.iloc[-1]
    for rotulo, coluna in opcoes_reais.items():
        v0, v1 = inicial[coluna[1]], final[coluna[1]]
        acumulado = (v1 / v0 - 1) if pd.notna(v0) and pd.notna(v1) and v0 > 0 else np.nan
        crescimento.append({
            "Empresa": empresa, "Indicador": rotulo,
            "Crescimento real acumulado": acumulado,
        })
crescimento_df = pd.DataFrame(crescimento)
if not crescimento_df.empty:
    fig3 = go.Figure()
    for empresa in d.EMPRESAS:
        parte = crescimento_df[crescimento_df.Empresa == empresa]
        if not parte.empty:
            fig3.add_trace(go.Bar(
                x=parte.Indicador, y=parte["Crescimento real acumulado"] * 100,
                name=empresa, marker_color=d.CORES[empresa],
                hovertemplate=f"{empresa}<br>%{{x}}: %{{y:.1f}}%<extra></extra>",
            ))
    fig3.update_layout(
        barmode="group", height=360, yaxis_title="Crescimento acumulado (%)",
        xaxis_title="", margin=dict(l=10, r=10, t=35, b=10),
    )
    st.plotly_chart(fig3, use_container_width=True)

tabela_ipca = ipca.copy()
tabela_ipca["Fator de correção"] = tabela_ipca.ano.map(
    reais.drop_duplicates("ano").set_index("ano")["fator_ipca"]
)
tabela_ipca = tabela_ipca.rename(columns={
    "ano": "Ano", "ipca_anual_pct": "IPCA anual (%)",
})
st.subheader("Série de inflação utilizada")
st.dataframe(
    tabela_ipca.style.format({
        "IPCA anual (%)": lambda x: d.num_br(x, 2) + "%",
        "Fator de correção": lambda x: d.num_br(x, 4),
    }),
    hide_index=True, use_container_width=True,
)
st.caption(
    "Deflator: IPCA acumulado de dezembro a dezembro, conforme data/ipca_anual.csv. "
    "Para cada exercício, o fator multiplica as variações dos anos posteriores até "
    "o ano-base. Fonte da série: IBGE. A base financeira nominal não é modificada."
)
st.markdown(
    "[Série histórica oficial do IPCA — IBGE](https://www.ibge.gov.br/estatisticas/"
    "economicas/precos-e-custos/9256-indice-nacional-de-precos-ao-consumidor-am-plo.html?=&t=series-historicas)"
)
