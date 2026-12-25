'Gere um esboço em Markdown com ideia central, evidência bíblica e aplicação para cada ponto.'


def texto(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Use texto não vazio.")
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        raise ValueError("O texto contém um caractere Unicode incompleto.") from None
    # Preserve intentional Markdown paragraphs and tabs, but never emit
    # terminal escape/control sequences from user-provided sermon text.
    value = value.replace("\r\n", "\n")
    return "".join(
        ascii(char)[1:-1] if (ord(char) < 32 or 127 <= ord(char) <= 159)
        and char not in "\n\t" else char for char in value.strip()
    )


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
    introducao = texto(data["introducao"]) if "introducao" in data else None
    if introducao is not None:
        secoes.append("## Introdução")
    if tempo and tempo.get("introducao", {}).get("minutos"):
        secoes.append(intervalo_markdown(tempo["introducao"], "Tempo da introdução"))
    if introducao is not None:
        secoes.append(introducao)
    for ordem, ponto in enumerate(pontos, 1):
        secoes.append(f"## {ordem}. {titulo_markdown(ponto['titulo'])}")
        if tempo is not None:
            secoes.append(intervalo_markdown(tempo["pontos"][ordem - 1]))
        secoes.append(f"{texto(ponto['referencia'])} — {texto(ponto['explicacao'])}")
        secoes.append(f"**Aplicação** — {texto(ponto['aplicacao'])}")
        if "transicao" in ponto:
            try:
                transicao = texto(ponto["transicao"])
            except ValueError as exc:
                raise ValueError(f"pontos[{ordem}].transicao: {exc}") from None
            secoes.append(f"**Transição** — {transicao}")
    secoes.append("## Conclusão")
    if tempo and tempo.get("conclusao", {}).get("minutos"):
        secoes.append(intervalo_markdown(tempo["conclusao"]))
    secoes.append(texto(data["conclusao"]))
    resultado = {"esboco_markdown": "\n\n".join(secoes), "quantidade_de_pontos": len(pontos)}
    if tempo is not None:
        resultado["tempo"] = tempo
    return resultado


def minutos_de_relogio(value):
    if not re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]", value):
        raise ValueError("Informe --inicio em HH:MM, de 00:00 a 23:59.")
    horas, minutos = map(int, value.split(":"))
    return horas * 60 + minutos


def horario(total):
    dias, minuto_do_dia = divmod(total, 1440)
    horas, minutos = divmod(minuto_do_dia, 60)
    sufixo = f"+{dias}d" if dias else ""
    return f"{horas:02d}:{minutos:02d}{sufixo}"


def escrever_cronograma(dados, plano, destino, *, inicio=None, sem_titulos=False):
    def rotulo(value):
        return "".join(c if c.isprintable() else ascii(c)[1:-1]
                       for c in titulo_markdown(value))

    def escrever_intervalo(nome, intervalo):
        if inicio is None:
            faixa_texto = f"{intervalo['inicio']}–{intervalo['fim']} min"
        else:
            faixa_texto = f"{horario(inicio + intervalo['inicio'])}–{horario(inicio + intervalo['fim'])}"
        print(f"{faixa_texto} | {nome} ({intervalo['minutos']} min)", file=destino)

    cabecalho = "Cronograma" if sem_titulos else f"Cronograma: {rotulo(dados['titulo'])}"
    print(cabecalho, file=destino)
    if plano.get("introducao", {}).get("minutos"):
        escrever_intervalo("Introdução", plano["introducao"])
    for intervalo, ponto in zip(plano["pontos"], dados["pontos"]):
        numero = intervalo["ponto"]
        nome = f"Ponto {numero}" if sem_titulos else f"{numero}. {rotulo(ponto['titulo'])}"
        escrever_intervalo(nome, intervalo)
    if plano.get("conclusao", {}).get("minutos"):
        escrever_intervalo("Conclusão", plano["conclusao"])
    limite = plano["minutos_disponiveis"]
    folga = plano.get("minutos_livres", 0)
    print(f"Tempo previsto: {limite - folga} de {limite} min | Folga: {folga} min",
          file=destino)


import argparse
from contextlib import contextmanager, nullcontext
import os
import stat
import sys
import json
import re


def objeto_sem_campos_repetidos(pares):
    objeto = {}
    for posicao, (chave, valor) in enumerate(pares, 1):
        if chave in objeto:
            raise ValueError(f"Campo JSON repetido na posição {posicao} do objeto.")
        objeto[chave] = valor
    return objeto


def rejeitar_constante_json(constante):
    raise ValueError(f"Constante numérica inválida em JSON: {constante}.")


MAX_JSON_BYTES = 1_000_000


@contextmanager
def abrir_arquivo_regular(caminho):
    flags = os.O_RDONLY | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0)
    fd = os.open(caminho, flags)
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError("Informe um arquivo JSON regular ou use - para entrada padrão.")
        with os.fdopen(fd, "rb", closefd=False) as arquivo:
            yield arquivo
    finally:
        os.close(fd)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("entrada", help="Arquivo JSON com os dados ou - para a entrada padrão")
    formatos = parser.add_mutually_exclusive_group()
    formatos.add_argument("--markdown", action="store_true", help="Exportar o esboço de pregação em MARKDOWN")
    formatos.add_argument("--cronograma", action="store_true", help="Imprimir só a divisão do tempo para ensaio")
    formatos.add_argument("--validar", action="store_true",
                          help="Verificar a entrada e os tempos, sem imprimir o esboço")
    parser.add_argument("--inicio", metavar="HH:MM", help="Usar horário de relógio no cronograma")
    parser.add_argument("--sem-titulos", action="store_true", help="Omitir os títulos no cronograma")
    args = parser.parse_args()
    if args.sem_titulos and not args.cronograma:
        parser.error("--sem-titulos só pode ser usado com --cronograma.")
    if args.inicio is not None and not args.cronograma:
        parser.error("--inicio só pode ser usado com --cronograma.")

    try:
        inicio = minutos_de_relogio(args.inicio) if args.inicio is not None else None
        entrada = nullcontext(sys.stdin.buffer) if args.entrada == "-" else abrir_arquivo_regular(args.entrada)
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
        if args.cronograma and "tempo" not in result:
            raise ValueError("Para usar --cronograma, informe minutos_disponiveis no JSON.")
    except RecursionError:
        parser.exit(2, "O JSON tem níveis de aninhamento demais.\n")
    except OSError:
        parser.exit(2, "Erro nos dados ou na execução: não foi possível ler o arquivo.\n")
    except (KeyError, TypeError, ValueError, UnicodeError) as exc:
        parser.exit(2, f"Erro nos dados ou na execução: {exc}\n")

    if args.validar:
        return
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    if args.markdown:
        print(result['esboco_markdown'])
    elif args.cronograma:
        escrever_cronograma(data, result["tempo"], sys.stdout, inicio=inicio,
                            sem_titulos=args.sem_titulos)
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()

