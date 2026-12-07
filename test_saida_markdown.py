import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent


class ExportacaoCliTest(unittest.TestCase):
    def test_exemplo_completo(self):
        comando = [sys.executable, "-X", "utf8", str(ROOT / "app.py"), str(ROOT / "exemplo.json")]
        dados = subprocess.check_output([*comando, '--markdown']).decode("utf-8")
        padrao = json.loads(subprocess.check_output(comando))
        self.assertEqual(dados, padrao['esboco_markdown'] + "\n")


    def test_unicode_incompleto_recusado_antes_de_exportar(self):
        dados = json.loads((ROOT / "exemplo.json").read_text(encoding="utf-8"))
        dados["pontos"][0]["aplicacao"] = "Aplicação \ud83d"
        for flags in ((), ("--markdown",)):
            with self.subTest(flags=flags):
                resultado = subprocess.run(
                    [sys.executable, str(ROOT / "app.py"), "-", *flags],
                    input=json.dumps(dados),
                    capture_output=True,
                    encoding="utf-8",
                )
                self.assertEqual(resultado.returncode, 2, resultado.stderr)
                self.assertEqual(resultado.stdout, "")
                self.assertIn("Unicode incompleto", resultado.stderr)
                self.assertNotIn("Traceback", resultado.stderr)

    def test_unicode_valido_preservado_nos_dois_formatos(self):
        dados = json.loads((ROOT / "exemplo.json").read_text(encoding="utf-8"))
        dados["titulo"] = "Lição, comunhão e oração 📖"
        for flags in ((), ("--markdown",)):
            with self.subTest(flags=flags):
                resultado = subprocess.run(
                    [sys.executable, str(ROOT / "app.py"), "-", *flags],
                    input=json.dumps(dados),
                    capture_output=True,
                    encoding="utf-8",
                )
                self.assertEqual(resultado.returncode, 0, resultado.stderr)
                self.assertIn(dados["titulo"], resultado.stdout)
