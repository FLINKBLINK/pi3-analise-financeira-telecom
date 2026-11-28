import unittest
import numpy as np
import pandas as pd
from analytics.inferencia import _spearman, correlacao_permutacao, teste_sinal_exato, executar_hipoteses
from analytics.projecoes import corrigir_ipca, projetar_serie

class AnalisesTests(unittest.TestCase):
    def test_spearman_empates(self):
        self.assertAlmostEqual(_spearman([1,1,2,3],[4,4,3,2]), -1.0)

    def test_permutacao_reprodutivel(self):
        df=pd.DataFrame({"empresa":["A"]*6+["B"]*6,"x":list(range(6))*2,"y":list(range(6))*2})
        self.assertEqual(correlacao_permutacao(df,"x","y",199), correlacao_permutacao(df,"x","y",199))
        self.assertAlmostEqual(correlacao_permutacao(df,"x","y",199)["rho"],1.0)

    def test_permutacao_com_colunas_duplicadas(self):
        # Colunas repetidas fazem df["x"] retornar DataFrame, não Series.
        df = pd.DataFrame(
            [["A", "A", 1, 1, 1], ["A", "A", 2, 2, 2], ["A", "A", 3, 3, 3],
             ["B", "B", 1, 1, 1], ["B", "B", 2, 2, 2], ["B", "B", 3, 3, 3]],
            columns=["empresa", "empresa", "x", "x", "y"],
        )
        resultado = correlacao_permutacao(df, "x", "y", 99)
        self.assertEqual(resultado["n"], 6)
        self.assertAlmostEqual(resultado["rho"], 1.0)

    def test_sinal_exato_aceita_dataframe(self):
        valores = pd.DataFrame({"diferenca": [1, -1, 2], "duplicada": [99, 99, 99]})
        resultado = teste_sinal_exato(valores)
        self.assertEqual((resultado["n"], resultado["positivos"], resultado["negativos"]), (3, 2, 1))

    def test_sinal_exato(self):
        r=teste_sinal_exato([1,2,3,-1,np.nan])
        self.assertEqual((r["n"],r["positivos"],r["negativos"]),(4,3,1))
        self.assertAlmostEqual(r["p_valor"],0.625)

    def test_h1_h2_h3_presentes(self):
        df=pd.DataFrame({
            "empresa":["A"]*6+["B"]*6,"ano":list(range(2020,2026))*2,
            "divida_liquida_ebitda":list(range(1,7))*2,
            "peso_resultado_financeiro":list(range(6,0,-1))*2,
            "depreciacao_receita":[.1,.11,.12,.13,.14,.15]*2,
            "margem_liquida":[.2,.18,.16,.14,.12,.1]*2,
            "fluxo_caixa_operacional":[10,11,12,13,14,15]*2,
            "lucro_liquido":[8,9,10,11,12,13]*2})
        res,h3=executar_hipoteses(df,99)
        self.assertEqual(set(res.hipotese),{"H1","H2","H3"})
        self.assertEqual(h3["positivos"],12)

    def test_ipca_corrige_para_ano_base(self):
        df=pd.DataFrame({"ano":[2024,2025],"receita_liquida":[100.,100.]})
        ipca=pd.DataFrame({"ano":[2024,2025],"ipca_anual_pct":[4.83,4.26]})
        out=corrigir_ipca(df,2025,ipca)
        self.assertAlmostEqual(out.loc[0,"receita_liquida_real"],104.26)
        self.assertAlmostEqual(out.loc[1,"receita_liquida_real"],100.0)

    def test_ipca_ano_base_anterior_ao_dado(self):
        df = pd.DataFrame({"ano": [2024, 2025], "receita_liquida": [100.0, 100.0]})
        ipca = pd.DataFrame({"ano": [2024, 2025], "ipca_anual_pct": [4.83, 4.26]})
        out = corrigir_ipca(df, 2024, ipca)
        self.assertAlmostEqual(out.loc[0, "receita_liquida_real"], 100.0)
        self.assertAlmostEqual(out.loc[1, "receita_liquida_real"], 100.0 / 1.0426)

    def test_projecao_tem_intervalos_ordenados(self):
        out=projetar_serie([10,12,14,16,18,20],3)
        self.assertEqual(len(out),3)
        self.assertTrue((out.limite_inferior<=out.previsao).all())
        self.assertTrue((out.previsao<=out.limite_superior).all())

if __name__=="__main__":
    unittest.main()
