# -*- coding: utf-8 -*-
"""Análises inferenciais adicionais para as DFP consolidadas do projeto."""
from __future__ import annotations
import math, sqlite3
from pathlib import Path
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
DB=ROOT/"database"/"telecom.db"
SEED=20261128
N_PERMUTATIONS=9999

def carregar_base(db_path: Path=DB):
    if not db_path.exists(): raise FileNotFoundError(f"Banco não encontrado: {db_path}")
    with sqlite3.connect(f"file:{db_path.resolve()}?mode=ro",uri=True) as con:
        df=pd.read_sql_query("""SELECT b.empresa,b.ano,b.receita_liquida,b.lucro_liquido,
        b.ebitda,b.depreciacao_amortizacao,b.resultado_operacional,b.resultado_financeiro,
        b.ativo_total,b.patrimonio_liquido,b.fluxo_caixa_operacional,b.fluxo_caixa_investimento,
        i.margem_liquida,i.margem_ebitda,i.margem_fco,i.endividamento_geral,
        i.depreciacao_receita FROM vw_base_analitica b JOIN vw_indicadores i
        USING(empresa,ano) ORDER BY b.empresa,b.ano""",con)
    if df.empty: raise RuntimeError("Views analíticas sem observações.")
    return derivar_variaveis(df)

def derivar_variaveis(df):
    d=df.copy().sort_values(["empresa","ano"])
    d["intensidade_investimento"]=d.fluxo_caixa_investimento.abs()/d.receita_liquida.abs()
    d["crescimento_receita"]=d.groupby("empresa").receita_liquida.pct_change(fill_method=None)
    d["crescimento_receita_futuro"]=d.groupby("empresa").crescimento_receita.shift(-1)
    d["variacao_margem_ebitda"]=d.groupby("empresa").margem_ebitda.diff()
    d["variacao_crescimento_receita"]=d.groupby("empresa").crescimento_receita.diff()
    d["excesso_fco_lucro"]=d.fluxo_caixa_operacional-d.lucro_liquido
    return d.replace([np.inf,-np.inf],np.nan)

def _spearman(x,y):
    """Correlação de Spearman sem depender do SciPy."""
    rx=pd.Series(x).rank(method="average").to_numpy(dtype=float)
    ry=pd.Series(y).rank(method="average").to_numpy(dtype=float)
    if len(rx)<2 or np.std(rx)==0 or np.std(ry)==0:
        return np.nan
    return float(np.corrcoef(rx,ry)[0,1])

def correlacao_permutacao(df,x,y,n_permutations=N_PERMUTATIONS,seed=SEED):
    s=df[["empresa",x,y]].dropna()
    s=s[np.isfinite(s[x])&np.isfinite(s[y])]
    n=len(s)
    if n<5 or s.empresa.nunique()<2: return {"n":n,"rho":np.nan,"p_valor":np.nan}
    obs=_spearman(s[x].to_numpy(),s[y].to_numpy())
    groups=[g[y].to_numpy() for _,g in s.groupby("empresa",sort=True)]
    xp=s[x].to_numpy()
    rng=np.random.default_rng(seed); extreme=0
    for _ in range(n_permutations):
        yp=np.concatenate([rng.permutation(g) for g in groups])
        stat=_spearman(xp,yp)
        extreme += abs(stat)>=abs(obs)-1e-12
    return {"n":n,"rho":obs,"p_valor":(extreme+1)/(n_permutations+1)}

def teste_sinal_exato(valores):
    s=pd.Series(valores).dropna()
    pos=int((s>0).sum()); neg=int((s<0).sum()); n=pos+neg
    if not n:return {"n":0,"positivos":0,"negativos":0,"p_valor":np.nan}
    k=min(pos,neg)
    p=min(1.,2*sum(math.comb(n,j) for j in range(k+1))/(2**n))
    return {"n":n,"positivos":pos,"negativos":neg,"p_valor":p}

def executar_hipoteses(df,n_permutations=N_PERMUTATIONS):
    specs=[
    ("H4","Investimento hoje, crescimento amanhã","intensidade_investimento","crescimento_receita_futuro","Positiva","Intensidade do fluxo de investimento no exercício associada ao crescimento da receita no exercício seguinte."),
    ("H5","O peso da infraestrutura no lucro","depreciacao_receita","margem_liquida","Negativa","Maior depreciação relativa à receita associada a menor margem líquida."),
    ("H6","Lucro contábil vira caixa?","lucro_liquido","fluxo_caixa_operacional","Positiva","Associação entre lucro líquido e fluxo de caixa operacional."),
    ("H7","Crescimento com ganho de escala","variacao_crescimento_receita","variacao_margem_ebitda","Positiva","Aceleração do crescimento da receita associada à expansão da margem EBITDA.")]
    rows=[]
    for h,t,x,y,direcao,desc in specs:
        r=correlacao_permutacao(df,x,y,n_permutations)
        rows.append({"hipotese":h,"titulo":t,"variaveis":f"{x} × {y}","n":r["n"],
        "spearman":r["rho"],"p_valor_permutacao":r["p_valor"],
        "direcao_esperada":direcao,"permutacoes":n_permutations,"descricao":desc})
    return pd.DataFrame(rows)

def resumo_h6(df):
    r=teste_sinal_exato(df.excesso_fco_lucro)
    s=df.excesso_fco_lucro.dropna()
    r["mediana_fco_menos_lucro"]=float(s.median()) if len(s) else np.nan
    r["media_fco_menos_lucro"]=float(s.mean()) if len(s) else np.nan
    return r
