'Gere um esboço em Markdown com ideia central, evidência bíblica e aplicação para cada ponto.'


def texto(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Use texto não vazio.")
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        raise ValueError("O texto contém um caractere Unicode incompleto.") from None
    return value.strip()


def titulo_markdown(value):
    return " ".join(parte.strip() for parte in texto(value).splitlines() if parte.strip())


def faixa(inicio, minutos):
    return {"inicio": inicio, "fim": inicio + minutos, "minutos": minutos}


def planejar_tempo(limite, pontos, *, reservas=None):
    if type(limite) is not int or not 1 <= limite <= 1440:
        raise ValueError("minutos_disponiveis deve ser um inteiro de 1 a 1440.")
    reservas = reservas or {}
    introducao = reservas.get("minutos_introducao", 0)
    conclusao = reservas.get("minutos_conclusao", 0)
    if any(type(valor) is not int or valor < 0 for valor in (introducao, conclusao)):
        raise ValueError("Introdução e conclusão exigem minutos inteiros não negativos.")
    disponivel = limite - introducao - conclusao
    quantidade = len(pontos)
    if disponivel < quantidade:
        raise ValueError("Reserve pelo menos um minuto para cada ponto.")

    manual = any("minutos" in ponto for ponto in pontos)
    if manual:
        duracoes = [ponto.get("minutos") for ponto in pontos]
        if any(type(valor) is not int or valor < 1 for valor in duracoes):
            raise ValueError("Informe minutos inteiros positivos em todos os pontos ou em nenhum.")
        if sum(duracoes) > disponivel:
            raise ValueError("O esboço excede o tempo disponível.")
    else:
        base, resto = divmod(disponivel, quantidade)
        duracoes = [base + (ordem < resto) for ordem in range(quantidade)]

    agenda = []
    inicio = introducao
    for ordem, duracao in enumerate(duracoes, 1):
        intervalo = faixa(inicio, duracao)
        agenda.append({"ponto": ordem, **intervalo})
        inicio = intervalo["fim"]

    plano = {"minutos_disponiveis": limite, "pontos": agenda}
    if reservas or manual:
        plano["introducao"] = faixa(0, introducao)
        plano["conclusao"] = faixa(inicio, conclusao)
        plano["minutos_livres"] = limite - inicio - conclusao
    return plano


def intervalo_markdown(intervalo, rotulo="Tempo previsto"):
    return (f"**{rotulo}:** {intervalo['inicio']}–{intervalo['fim']} min "
            f"({intervalo['minutos']} min)")


def run(data):
    if not isinstance(data, dict):
        raise ValueError("A entrada deve ser um objeto JSON.")
    if not isinstance(data["pontos"], list) or any(not isinstance(item, dict) for item in data["pontos"]):
        raise ValueError("O campo pontos deve ser uma lista de objetos.")
    pontos = data["pontos"]
    if not pontos:
        raise ValueError("Inclua pelo menos um ponto no esboço.")
    reservas = {campo: data[campo] for campo in ("minutos_introducao", "minutos_conclusao")
                if campo in data}
    if reservas and "minutos_disponiveis" not in data:
        raise ValueError("Informe minutos_disponiveis para reservar a introdução ou a conclusão.")
    tempo = (
        planejar_tempo(data["minutos_disponiveis"], pontos, reservas=reservas)
        if "minutos_disponiveis" in data else None
    )
    secoes = [f"# {titulo_markdown(data['titulo'])}",
              f"**Texto-base** — {texto(data['texto_base'])}",
              f"**Ideia central** — {texto(data['ideia_central'])}"]
    if tempo and tempo.get("introducao", {}).get("minutos"):
        secoes.append(intervalo_markdown(tempo["introducao"], "Tempo da introdução"))
    for ordem, ponto in enumerate(pontos, 1):
        secoes.append(f"## {ordem}. {titulo_markdown(ponto['titulo'])}")
        if tempo is not None:
            secoes.append(intervalo_markdown(tempo["pontos"][ordem - 1]))
        secoes.append(f"{texto(ponto['referencia'])} — {texto(ponto['explicacao'])}")
        secoes.append(f"**Aplicação** — {texto(ponto['aplicacao'])}")
    secoes.append("## Conclusão")
    if tempo and tempo.get("conclusao", {}).get("minutos"):
        secoes.append(intervalo_markdown(tempo["conclusao"]))
    secoes.append(texto(data["conclusao"]))
    resultado = {"esboco_markdown": "\n\n".join(secoes), "quantidade_de_pontos": len(pontos)}
    if tempo is not None:
        resultado["tempo"] = tempo
    return resultado


import argparse
from contextlib import nullcontext
import sys
import json
from pathlib import Path


def objeto_sem_campos_repetidos(pares):
    objeto = {}
    for chave, valor in pares:
        if chave in objeto:
            raise ValueError(f"Campo JSON repetido: {chave!r}.")
        objeto[chave] = valor
    return objeto


def rejeitar_constante_json(constante):
    raise ValueError(f"Constante numérica inválida em JSON: {constante}.")


MAX_JSON_BYTES = 1_000_000


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("entrada", help="Arquivo JSON com os dados ou - para a entrada padrão")
    parser.add_argument("--markdown", action="store_true", help="Exportar o esboço de pregação em MARKDOWN")
    args = parser.parse_args()

    try:
        entrada = nullcontext(sys.stdin.buffer) if args.entrada == "-" else Path(args.entrada).open("rb")
        with entrada as source:
            raw = source.read(MAX_JSON_BYTES + 1)
        if len(raw) > MAX_JSON_BYTES:
            raise ValueError("JSON excede o limite de 1 MB.")
        data = json.loads(
            raw.decode("utf-8-sig"),
                object_pairs_hook=objeto_sem_campos_repetidos,
                parse_constant=rejeitar_constante_json,
            )
        if not isinstance(data, dict):
            raise ValueError("A entrada deve ser um objeto JSON.")
        result = run(data)
    except RecursionError:
        parser.exit(2, "O JSON tem níveis de aninhamento demais.\n")
    except (KeyError, TypeError, ValueError, UnicodeError, OSError) as exc:
        parser.exit(2, f"Erro nos dados ou na execução: {exc}\n")

    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    if args.markdown:
        print(result['esboco_markdown'])
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()

