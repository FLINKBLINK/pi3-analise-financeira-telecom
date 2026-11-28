import sqlite3
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from analytics.analise_exploratoria import carregar_base, correlacoes, diagnostico_amostra


class AnaliseExploratoriaTests(unittest.TestCase):
    def test_correlacoes_respeitam_recortes_e_n(self):
        rows = []
        for company in ("A", "B", "C"):
            for year in range(2020, 2026):
                rows.append({
                    "empresa": company, "ano": year,
                    "margem_liquida": year / 100,
                    "margem_ebitda": year / 50,
                    "margem_fco": year / 80,
                    "endividamento_geral": year / 200,
                    "peso_resultado_financeiro": year / 300,
                    "depreciacao_receita": year / 400,
                })
        result = correlacoes(pd.DataFrame(rows))
        self.assertEqual(result["recorte"].nunique(), 4)
        pooled = result[result["recorte"] == "Conjunto (18 observações)"]
        self.assertTrue((pooled["n"] == 18).all())
        self.assertTrue(pooled["pearson"].between(-1, 1).all())

    def test_diagnostico_identifica_amostra(self):
        df = pd.DataFrame({
            "empresa": ["A"] * 6 + ["B"] * 6 + ["C"] * 6,
            "ano": list(range(2020, 2026)) * 3,
        })
        diag = diagnostico_amostra(df)
        self.assertEqual(diag["observacoes"], 18)
        self.assertEqual(diag["empresas"], 3)

    def test_leitura_requer_views(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "empty.db"
            sqlite3.connect(path).close()
            with self.assertRaises(RuntimeError):
                carregar_base(path)


if __name__ == "__main__":
    unittest.main()
