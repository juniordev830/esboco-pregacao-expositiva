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

    def test_introducao_opcional_entre_ideia_central_e_primeiro_ponto(self):
        dados = json.loads((ROOT / "exemplo.json").read_text(encoding="utf-8"))
        dados["introducao"] = "Abra com uma pergunta.\n\nLeia o texto-base."
        dados["minutos_disponiveis"] = 20
        dados["minutos_introducao"] = 3
        comando = [sys.executable, str(ROOT / "app.py"), "-"]
        for flags in ((), ("--markdown",)):
            with self.subTest(flags=flags):
                resultado = subprocess.run(
                    [*comando, *flags], input=json.dumps(dados),
                    capture_output=True, encoding="utf-8", check=True,
                )
                if flags:
                    esboco = resultado.stdout
                else:
                    resposta = json.loads(resultado.stdout)
                    esboco = resposta["esboco_markdown"]
                    self.assertEqual(resposta["tempo"]["introducao"]["minutos"], 3)
                esperado = (
                    "## Introdução\n\n**Tempo da introdução:** 0–3 min (3 min)"
                    "\n\nAbra com uma pergunta.\n\nLeia o texto-base.\n\n## 1."
                )
                self.assertIn(esperado, esboco)
        cronograma = subprocess.run(
            [*comando, "--cronograma"], input=json.dumps(dados),
            capture_output=True, encoding="utf-8", check=True,
        ).stdout
        self.assertIn("Introdução (3 min)", cronograma)
        self.assertNotIn("Abra com uma pergunta.", cronograma)

    def test_introducao_aceita_texto_sem_cronograma_e_rejeita_valores_invalidos(self):
        dados = json.loads((ROOT / "exemplo.json").read_text(encoding="utf-8"))
        comando = [sys.executable, str(ROOT / "app.py"), "-", "--markdown"]
        anterior = subprocess.run(comando, input=json.dumps(dados),
                                  capture_output=True, encoding="utf-8", check=True)
        self.assertNotIn("## Introdução", anterior.stdout)
        dados["introducao"] = "  Abertura sem cronograma.  "
        com_introducao = subprocess.run(comando, input=json.dumps(dados),
                                        capture_output=True, encoding="utf-8", check=True)
        self.assertIn("## Introdução\n\nAbertura sem cronograma.\n\n## 1.", com_introducao.stdout)
        self.assertNotIn("Tempo da introdução", com_introducao.stdout)
        for invalida in (None, "", "\n ", ["Abertura"], "\ud83d"):
            with self.subTest(introducao=invalida):
                dados["introducao"] = invalida
                resultado = subprocess.run(comando, input=json.dumps(dados),
                                           capture_output=True, encoding="utf-8")
                self.assertEqual(resultado.returncode, 2)
                self.assertEqual(resultado.stdout, "")
                self.assertIn("Erro nos dados", resultado.stderr)
