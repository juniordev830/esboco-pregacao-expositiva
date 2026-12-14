import json
from pathlib import Path
import subprocess
import sys
import unittest

APP = Path(__file__).with_name("app.py")
DADOS = dict(titulo="Roteiro fictício", texto_base="Referência inventada",
             ideia_central="Ideia de teste", conclusao="Fecho fictício",
             minutos_disponiveis=9, minutos_introducao=2, minutos_conclusao=1,
             pontos=[
                 dict(titulo="Ponto A", minutos=2, referencia="Registro A",
                      explicacao="Explicação reservada A", aplicacao="Aplicação A"),
                 dict(titulo="Ponto B", minutos=3, referencia="Registro B",
                      explicacao="Explicação reservada B", aplicacao="Aplicação B"),
             ])


class HorarioCronogramaCliTest(unittest.TestCase):
    def cli(self, *flags, dados=DADOS):
        return subprocess.run(
            [sys.executable, str(APP), "-", *flags], input=json.dumps(dados).encode("ascii"),
            capture_output=True, timeout=5,
        )

    def test_cronograma_sem_titulos_preserva_horarios_para_compartilhar(self):
        flags = ("--cronograma", "--inicio", "23:58")
        padrao = self.cli(*flags)
        privado = self.cli(*flags, "--sem-titulos")
        self.assertEqual(privado.returncode, 0, privado.stderr)
        esperado = padrao.stdout.decode().replace(
            "Cronograma: Roteiro fictício", "Cronograma"
        ).replace("1. Ponto A", "Ponto 1").replace("2. Ponto B", "Ponto 2")
        self.assertEqual(privado.stdout.decode(), esperado)

    def test_sem_titulos_exige_cronograma(self):
        for flags in ((), ("--markdown",)):
            with self.subTest(flags=flags):
                resultado = self.cli(*flags, "--sem-titulos")
                self.assertEqual(resultado.returncode, 2)
                self.assertEqual(resultado.stdout, b"")
                self.assertIn(b"--sem-titulos", resultado.stderr)
                self.assertIn(b"--cronograma", resultado.stderr)

    def test_aplica_horarios_sem_mudar_duracoes_ou_revelar_texto(self):
        resultado = self.cli("--cronograma", "--inicio", "23:58")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertEqual(resultado.stderr, b"")
        self.assertEqual(resultado.stdout.decode().splitlines(), [
            "Cronograma: Roteiro fictício",
            "23:58–00:00+1d | Introdução (2 min)",
            "00:00+1d–00:02+1d | 1. Ponto A (2 min)",
            "00:02+1d–00:05+1d | 2. Ponto B (3 min)",
            "00:05+1d–00:06+1d | Conclusão (1 min)",
            "Tempo previsto: 8 de 9 min | Folga: 1 min",
        ])
        zero = self.cli("--cronograma", "--inicio", "00:00")
        self.assertEqual(zero.returncode, 0, zero.stderr)
        self.assertIn("00:00–00:02 | Introdução", zero.stdout.decode())
        self.assertNotIn("+1d", zero.stdout.decode())

    def test_reservas_zero_continuam_omitidas(self):
        dados = dict(DADOS, minutos_introducao=0, minutos_conclusao=0)
        resultado = self.cli("--cronograma", "--inicio", "08:00", dados=dados)
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertEqual(resultado.stdout.decode().splitlines(), [
            "Cronograma: Roteiro fictício",
            "08:00–08:02 | 1. Ponto A (2 min)",
            "08:02–08:05 | 2. Ponto B (3 min)",
            "Tempo previsto: 5 de 9 min | Folga: 4 min",
        ])

    def test_uso_invalido_falha_sem_imprimir_cronograma(self):
        casos = [
            (["--inicio", "08:00"], DADOS, "--cronograma"),
            (["--markdown", "--inicio", "08:00"], DADOS, "--cronograma"),
            (["--cronograma", "--inicio", "08:00"],
             {k: v for k, v in DADOS.items() if not k.startswith("minutos_")}, "minutos_disponiveis"),
        ]
        casos.extend((["--cronograma", "--inicio", hora], DADOS, "HH:MM")
                     for hora in ("24:00", "10:60", "7:30", "08:00:00", "０８:００", ""))
        for flags, dados, mensagem in casos:
            with self.subTest(flags=flags, mensagem=mensagem):
                resultado = self.cli(*flags, dados=dados)
                self.assertEqual(resultado.returncode, 2)
                self.assertEqual(resultado.stdout, b"")
                self.assertIn(mensagem, resultado.stderr.decode())
                self.assertNotIn(b"Traceback", resultado.stderr)
