# -*- coding: utf-8 -*-
"""Testes inferenciais das relações financeiras entre as operadoras."""
import sys
from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

ROOT=Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))
import dados as d
from analytics.inferencia import carregar_base,executar_hipoteses,resumo_h6

st.title("📐 Análise inferencial")
st.markdown("Testes estatísticos das relações entre investimento, crescimento, rentabilidade e geração de caixa nas três operadoras.")
try:
    base=carregar_base()
except Exception as exc:
    st.error(f"Não foi possível carregar a base consolidada: {exc}")
    st.stop()

diag=d.carregar_painel()
empresas,anos=d.filtros(diag)
base=base[base.empresa.isin(empresas)&base.ano.between(anos[0],anos[1])].copy()
st.caption(f"Base filtrada: {len(base)} observações · {len(empresas)} empresas · {anos[0]}–{anos[1]}.")
st.info("Os p-valores são obtidos por permutação de Spearman, permutando os valores dentro de cada empresa. Isso preserva a composição por companhia, mas não elimina dependência temporal nem transforma as observações anuais em uma amostra aleatória.")
st.subheader("Hipóteses adicionais")
hipoteses=[
("H4 · Investimento hoje, crescimento amanhã","Maior intensidade do fluxo de investimento em um exercício está associada a maior crescimento da receita no exercício seguinte.","Investimento / receita em t × crescimento da receita em t+1."),
("H5 · O peso da infraestrutura no lucro","Maior depreciação e amortização em relação à receita está associada a menor margem líquida.","Depreciação / receita × margem líquida."),
("H6 · Lucro contábil vira caixa?","Lucro líquido e fluxo de caixa operacional apresentam associação positiva; adicionalmente, testa-se se o FCO supera o lucro com maior frequência que o contrário.","Lucro líquido × FCO; teste exato dos sinais de FCO − lucro."),
("H7 · Crescimento com ganho de escala","A aceleração do crescimento da receita está associada à expansão da margem EBITDA.","Variação do crescimento da receita × variação da margem EBITDA."),
]
for titulo,desc,metodo in hipoteses:
    with st.expander(titulo,expanded=True):
        st.write(desc)
        st.caption("Operacionalização: "+metodo)

st.subheader("Resultados dos testes de associação")
nperm=st.select_slider("Número de permutações",options=[999,4999,9999,19999],value=9999)
res=executar_hipoteses(base,nperm)
exib=res.rename(columns={"hipotese":"Hipótese","titulo":"Relação investigada","n":"n","spearman":"ρ de Spearman","p_valor_permutacao":"p-valor (permutação)","direcao_esperada":"Direção esperada"})
st.dataframe(exib[["Hipótese","Relação investigada","n","ρ de Spearman","p-valor (permutação)","Direção esperada"]].round(4),hide_index=True,use_container_width=True)
fig=px.bar(res,x="hipotese",y="spearman",text="spearman",range_y=[-1,1],title="Força e direção das associações (Spearman)")
fig.add_hline(y=0,line_dash="dash",line_color="gray")
fig.update_traces(texttemplate="%{text:.2f}",textposition="outside")
fig.update_layout(height=360,yaxis_title="ρ de Spearman",xaxis_title="")
st.plotly_chart(fig,use_container_width=True)
st.caption("O p-valor é bilateral. A permutação é restrita a cada empresa; use os resultados como evidência estatística exploratória, não como prova causal. p ≥ 0,05 não confirma ausência de relação.")

st.subheader("H6 · Teste exato de sinais: FCO versus lucro líquido")
h6=resumo_h6(base)
c1,c2,c3,c4=st.columns(4)
c1.metric("Anos válidos",h6["n"])
c2.metric("FCO acima do lucro",h6["positivos"])
c3.metric("FCO abaixo do lucro",h6["negativos"])
c4.metric("p-valor exato",f'{h6["p_valor"]:.4f}' if pd.notna(h6["p_valor"]) else "—")
st.write(f"Diferença mediana (FCO − lucro líquido): **{d.fmt_milhoes(h6['mediana_fco_menos_lucro'])}**.")
st.caption("O teste de sinais ignora empates e testa, bilateralmente, se a probabilidade de FCO superar o lucro é 50%. A comparação não é uma regra normativa de qualidade contábil.")

st.subheader("Leitura dos resultados")
for r in res.itertuples():
    if pd.isna(r.spearman) or pd.isna(r.p_valor_permutacao):
        st.write(f"**{r.hipotese}:** dados insuficientes no recorte selecionado.")
    else:
        sentido="positiva" if r.spearman>0 else "negativa" if r.spearman<0 else "nula"
        decisao="evidência estatística contra H0 ao nível de 5%" if r.p_valor_permutacao<.05 else "não rejeitamos H0 ao nível de 5%"
        st.write(f"**{r.hipotese}:** associação {sentido} (ρ={r.spearman:.3f}; p={r.p_valor_permutacao:.4f}); {decisao}.")
st.download_button("Baixar resultados inferenciais (CSV)",res.to_csv(index=False,sep=";",decimal=",").encode("utf-8-sig"),"resultados_inferenciais.csv","text/csv")
st.caption(d.FONTE)
