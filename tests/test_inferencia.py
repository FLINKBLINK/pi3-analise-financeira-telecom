import unittest
import numpy as np
import pandas as pd
from analytics.inferencia import derivar_variaveis,correlacao_permutacao,teste_sinal_exato

class InferenciaTests(unittest.TestCase):
 def test_defasagem_nao_cruza_empresas(self):
  d=pd.DataFrame({"empresa":["A"]*3+["B"]*3,"ano":[2020,2021,2022]*2,
  "receita_liquida":[100,120,150,200,220,250],"fluxo_caixa_investimento":[-10,-12,-15,-20,-22,-25],
  "margem_ebitda":[.2,.21,.23,.3,.31,.32],"margem_liquida":[.05,.06,.07,.1,.11,.12],
  "fluxo_caixa_operacional":[10,12,15,20,22,25],"lucro_liquido":[5,6,7,10,11,12]})
  o=derivar_variaveis(d)
  self.assertTrue(np.isnan(o.iloc[2].crescimento_receita_futuro))
  self.assertAlmostEqual(o.iloc[0].crescimento_receita_futuro,.2)
  self.assertAlmostEqual(o.iloc[3].crescimento_receita_futuro,.1)
 def test_permutacao_reprodutivel(self):
  d=pd.DataFrame({"empresa":["A"]*6+["B"]*6,"x":list(range(6))*2,"y":list(range(6))*2})
  a=correlacao_permutacao(d,"x","y",199); b=correlacao_permutacao(d,"x","y",199)
  self.assertEqual(a,b); self.assertAlmostEqual(a["rho"],1.)
 def test_sinal_exato(self):
  r=teste_sinal_exato(pd.Series([1,2,3,-1,np.nan]))
  self.assertEqual((r["n"],r["positivos"],r["negativos"]),(4,3,1))
  self.assertEqual(r["p_valor"],1.)

if __name__=="__main__": unittest.main()
