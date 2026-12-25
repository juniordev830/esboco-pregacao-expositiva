"""Regressões de privacidade e integridade dos relatórios locais."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

from app import run

ROOT = Path(__file__).resolve().parent


class ControleTest(unittest.TestCase):
    def test_relatorios_nao_emitem_controles_de_terminal(self):
        dados = json.loads((ROOT / "exemplo-cronograma.json").read_bytes())
        dados["titulo"] = "Título fictício\x1b[31m"
        dados["pontos"][0]["explicacao"] = "Nota\x9b31m\rtexto"
        dados["pontos"][0]["aplicacao"] = "Primeira linha\r\nSegunda linha\t📚"
        esperado = run(dados)["esboco_markdown"]
        self.assertIn(r"\x1b[31m", esperado)
        self.assertIn(r"\x9b31m\rtexto", esperado)
        self.assertIn("Primeira linha\nSegunda linha\t📚", esperado)
        for flags in ((), ("--markdown",), ("--cronograma",), ("--validar",)):
            with self.subTest(flags=flags):
                raw = json.dumps(dados).encode()
                result = subprocess.run([sys.executable, str(ROOT / "app.py"), "-", *flags],
                                        input=raw, capture_output=True, timeout=5)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertNotIn(b"\x1b", result.stdout)
                self.assertNotIn(b"\xc2\x9b", result.stdout)
                self.assertNotIn(b"\r", result.stdout)
                if not flags:
                    self.assertEqual(json.loads(result.stdout)["esboco_markdown"], esperado)
                elif flags == ("--markdown",):
                    self.assertEqual(result.stdout.decode(), esperado + "\n")
                elif flags == ("--validar",):
                    self.assertEqual(result.stdout, b"")

    def test_unicode_e_markdown_legitimos_preservados(self):
        dados = json.loads((ROOT / "exemplo.json").read_bytes())
        dados["pontos"][0]["explicacao"] = "Parágrafo 1.\n\n**Parágrafo 2** 👩‍💻"
        self.assertIn(dados["pontos"][0]["explicacao"], run(dados)["esboco_markdown"])
