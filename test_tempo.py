import copy
import json
from pathlib import Path
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parent
BASE = {
    "titulo": "Que todos participem",
    "texto_base": "1 Coríntios 12:12",
    "ideia_central": "Todos têm um papel.",
    "pontos": [
        {
            "titulo": titulo,
            "referencia": "1 Coríntios 12:12",
            "explicacao": "Releia a comparação.",
            "aplicacao": "Dê espaço para ouvir.",
        }
        for titulo in ("Ler", "Conversar", "Aplicar")
    ],
    "conclusao": "Retome a ideia.",
}
MARKDOWN_ORIGINAL = (
    "# Que todos participem\n\n"
    "**Texto-base** — 1 Coríntios 12:12\n\n"
    "**Ideia central** — Todos têm um papel.\n\n"
    + "\n\n".join(
        f"## {ordem}. {titulo}\n\n1 Coríntios 12:12 — Releia a comparação.\n\n"
        "**Aplicação** — Dê espaço para ouvir."
        for ordem, titulo in enumerate(("Ler", "Conversar", "Aplicar"), 1)
    )
    + "\n\n## Conclusão\n\nRetome a ideia."
)


def cli(dados, *args):
    return subprocess.run(
        [sys.executable, str(ROOT / "app.py"), "-", *args],
        input=json.dumps(dados, ensure_ascii=False).encode("utf-8"),
        capture_output=True,
        timeout=10,
    )


class TempoCliTest(unittest.TestCase):
    def test_sem_orcamento_mantem_json_e_markdown_byte_a_byte(self):
        dados = copy.deepcopy(BASE)
        dados["tempo_total"] = 10
        dados["pontos"][0]["minutos"] = 99
        resultado = cli(dados)
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        esperado = {
            "esboco_markdown": MARKDOWN_ORIGINAL,
            "quantidade_de_pontos": 3,
        }
        self.assertEqual(
            resultado.stdout,
            (json.dumps(esperado, ensure_ascii=False, indent=2) + "\n").encode("utf-8"),
        )
        resultado = cli(dados, "--markdown")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertEqual(resultado.stdout, (MARKDOWN_ORIGINAL + "\n").encode("utf-8"))

    def test_distribui_restos_e_renderiza_intervalos_dos_pontos(self):
        dados = {**BASE, "minutos_disponiveis": 10}
        resultado = cli(dados)
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        plano = json.loads(resultado.stdout)
        self.assertEqual(
            plano["tempo"],
            {
                "minutos_disponiveis": 10,
                "pontos": [
                    {"ponto": 1, "inicio": 0, "fim": 4, "minutos": 4},
                    {"ponto": 2, "inicio": 4, "fim": 7, "minutos": 3},
                    {"ponto": 3, "inicio": 7, "fim": 10, "minutos": 3},
                ],
            },
        )
        notas = cli(dados, "--markdown")
        self.assertEqual(notas.returncode, 0, notas.stderr)
        self.assertEqual(notas.stdout.decode(), plano["esboco_markdown"] + "\n")
        for texto in (
            "## 1. Ler\n\n**Tempo previsto:** 0–4 min (4 min)",
            "## 2. Conversar\n\n**Tempo previsto:** 4–7 min (3 min)",
            "## 3. Aplicar\n\n**Tempo previsto:** 7–10 min (3 min)",
        ):
            self.assertIn(texto, notas.stdout.decode())

    def test_limita_orcamento_a_inteiros_positivos_e_tempo_minimo_por_ponto(self):
        for valor in (True, None, "10", 3.0, 0, 2, 1441):
            with self.subTest(valor=valor):
                resultado = cli({**BASE, "minutos_disponiveis": valor}, "--markdown")
                self.assertEqual(resultado.returncode, 2)
                self.assertEqual(resultado.stdout, b"")
                self.assertTrue(resultado.stderr)
        for valor in (3, 1440):
            with self.subTest(valor=valor):
                resultado = cli({**BASE, "minutos_disponiveis": valor})
                self.assertEqual(resultado.returncode, 0, resultado.stderr)
                self.assertEqual(json.loads(resultado.stdout)["tempo"]["pontos"][-1]["fim"], valor)


    def test_reserva_abertura_e_conclusao_sem_perder_distribuicao_automatica(self):
        dados = {**BASE, "minutos_disponiveis": 16, "minutos_introducao": 2,
                 "minutos_conclusao": 4}
        resultado = cli(dados)
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        plano = json.loads(resultado.stdout)
        self.assertEqual(plano["tempo"]["introducao"], {"inicio": 0, "fim": 2, "minutos": 2})
        self.assertEqual(plano["tempo"]["conclusao"], {"inicio": 12, "fim": 16, "minutos": 4})
        self.assertEqual([p["minutos"] for p in plano["tempo"]["pontos"]], [4, 3, 3])
        self.assertIn("**Tempo da introdução:** 0–2 min (2 min)", plano["esboco_markdown"])
        self.assertIn("## Conclusão\n\n**Tempo previsto:** 12–16 min (4 min)",
                      plano["esboco_markdown"])

    def test_minutos_explicitos_por_ponto_preservam_a_folga(self):
        dados = copy.deepcopy(BASE)
        dados.update(minutos_disponiveis=16, minutos_introducao=1, minutos_conclusao=2)
        for ponto, duracao in zip(dados["pontos"], (2, 4, 3)):
            ponto["minutos"] = duracao
        resultado = cli(dados)
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        tempo = json.loads(resultado.stdout)["tempo"]
        self.assertEqual([p["fim"] for p in tempo["pontos"]], [3, 7, 10])
        self.assertEqual(tempo["conclusao"], {"inicio": 10, "fim": 12, "minutos": 2})
        self.assertEqual(tempo["minutos_livres"], 4)

    def test_rejeita_reservas_e_minutos_manuais_invalidos(self):
        for extras, duracoes in (
            ({"minutos_introducao": 2}, ()),
            ({"minutos_disponiveis": 10, "minutos_conclusao": True}, ()),
            ({"minutos_disponiveis": 10, "minutos_introducao": 8}, ()),
            ({"minutos_disponiveis": 10}, (2,)),
            ({"minutos_disponiveis": 10}, (2, 3, 0)),
            ({"minutos_disponiveis": 10, "minutos_conclusao": 2}, (2, 3, 4)),
        ):
            with self.subTest(extras=extras, duracoes=duracoes):
                dados = copy.deepcopy(BASE)
                dados.update(extras)
                for ponto, duracao in zip(dados["pontos"], duracoes):
                    ponto["minutos"] = duracao
                resultado = cli(dados, "--markdown")
                self.assertEqual(resultado.returncode, 2)
                self.assertEqual(resultado.stdout, b"")
                self.assertTrue(resultado.stderr)


    def test_cronograma_manual_exibe_intervalos_reservas_e_folga(self):
        dados = copy.deepcopy(BASE)
        dados.update(minutos_disponiveis=16, minutos_introducao=1, minutos_conclusao=2)
        dados["pontos"][0]["titulo"] = "Ler\no texto\u0007"
        for ponto, duracao in zip(dados["pontos"], (2, 4, 3)):
            ponto["minutos"] = duracao

        resultado = cli(dados, "--cronograma")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertEqual(resultado.stderr, b"")
        self.assertEqual(resultado.stdout.decode().splitlines(), [
            "Cronograma: Que todos participem",
            "0–1 min | Introdução (1 min)",
            "1–3 min | 1. Ler o texto\\x07 (2 min)",
            "3–7 min | 2. Conversar (4 min)",
            "7–10 min | 3. Aplicar (3 min)",
            "10–12 min | Conclusão (2 min)",
            "Tempo previsto: 12 de 16 min | Folga: 4 min",
        ])

    def test_cronograma_automatico_nao_imprime_reservas_nulas(self):
        resultado = cli({**BASE, "minutos_disponiveis": 10}, "--cronograma")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        texto = resultado.stdout.decode()
        self.assertIn("0–4 min | 1. Ler (4 min)", texto)
        self.assertIn("Tempo previsto: 10 de 10 min | Folga: 0 min", texto)
        self.assertNotIn("Introdução", texto)
        self.assertNotIn("Conclusão", texto)

    def test_cronograma_recusa_orcamento_ausente_invalido_ou_outro_formato(self):
        for dados, formatos, mensagem in (
            (BASE, (), "minutos_disponiveis"),
            ({**BASE, "minutos_disponiveis": 1}, (), "cada ponto"),
            ({**BASE, "minutos_disponiveis": 10}, ("--markdown",), "--markdown"),
        ):
            with self.subTest(formatos=formatos, dados=dados):
                resultado = cli(dados, "--cronograma", *formatos)
                self.assertEqual(resultado.returncode, 2)
                self.assertEqual(resultado.stdout, b"")
                self.assertIn(mensagem, resultado.stderr.decode())
                self.assertNotIn(b"Traceback", resultado.stderr)


if __name__ == "__main__":
    unittest.main()
