import json
from pathlib import Path
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parent
EXEMPLO = ROOT / "exemplo-cronograma.json"


class ValidarCliTest(unittest.TestCase):
    def executar(self, *argumentos, entrada=None):
        return subprocess.run([sys.executable, str(ROOT / "app.py"), *argumentos],
                              input=entrada, capture_output=True, timeout=10)

    def test_arquivo_e_stdin_sao_validados_sem_emitir_esboco(self):
        original = EXEMPLO.read_bytes()
        for caminho, entrada in ((str(EXEMPLO), None), ("-", original)):
            with self.subTest(caminho=caminho):
                r = self.executar(caminho, "--validar", entrada=entrada)
                self.assertEqual((r.returncode, r.stdout, r.stderr), (0, b"", b""))
        self.assertEqual(EXEMPLO.read_bytes(), original)

    def test_ainda_rejeita_reserva_que_nao_deixa_tempo_para_os_pontos(self):
        dados = json.loads(EXEMPLO.read_bytes())
        dados["minutos_introducao"] = dados["minutos_disponiveis"]
        r = self.executar("-", "--validar", entrada=json.dumps(dados).encode())
        self.assertEqual((r.returncode, r.stdout), (2, b""))
        self.assertIn(b"pelo menos um minuto", r.stderr)

    def test_validar_nao_combina_com_formatos_de_exportacao(self):
        for opcao in ("--markdown", "--cronograma"):
            with self.subTest(opcao=opcao):
                r = self.executar(str(EXEMPLO), "--validar", opcao)
                self.assertEqual((r.returncode, r.stdout), (2, b""))
                self.assertIn(opcao.encode(), r.stderr)
