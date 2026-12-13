import json
from pathlib import Path
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parent


class TransicaoTest(unittest.TestCase):
    def executar(self, data):
        return subprocess.run(
            [sys.executable, ROOT / "app.py", "-", "--markdown"],
            input=json.dumps(data), capture_output=True, encoding="utf-8",
        )

    def setUp(self):
        self.dados = json.loads((ROOT / "exemplo.json").read_text(encoding="utf-8"))

    def test_transicao_aparece_depois_da_aplicacao_antes_do_proximo_ponto(self):
        ponto = self.dados["pontos"][0]
        ponto["transicao"] = "   Agora, observe a segunda passagem.   "
        resultado = self.executar(self.dados)
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertIn(
            f"**Aplicação** — {ponto['aplicacao']}\n\n"
            "**Transição** — Agora, observe a segunda passagem.\n\n## 2.",
            resultado.stdout,
        )
        self.assertEqual(resultado.stdout.count("**Transição**"), 1)

    def test_transicao_invalida_identifica_ponto_sem_saida_parcial(self):
        for valor in (" ", None, 3, "\ud800"):
            with self.subTest(valor=valor):
                self.dados["pontos"][1]["transicao"] = valor
                resultado = self.executar(self.dados)
                self.assertEqual(resultado.returncode, 2)
                self.assertEqual(resultado.stdout, "")
                self.assertIn("pontos[2].transicao:", resultado.stderr)
