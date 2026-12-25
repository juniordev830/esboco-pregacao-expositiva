# Esboço de pregação expositiva

**Navegação** · [Rodar](#rodar) · [Uso](#uso) · [Fontes e exemplos](#fontes-e-exemplos) · [Código e estudo](docs/ENGENHARIA_REVERSA.md)

Versão **0.1.0** — organize um esboço em Markdown com ideia central, evidência bíblica e aplicação para cada ponto, a partir do conteúdo escrito pelo usuário. A ferramenta não interpreta o texto bíblico automaticamente nem consulta fontes externas.

## Mapa da arquitetura

<!-- mapa-arquitetura: referencia-2026-12-17 -->

[`app.py`](app.py) lê JSON local ou stdin. [`exemplo-cronograma.json`](exemplo-cronograma.json) inclui a duração necessária para gerar o roteiro de ensaio; JSON é a saída padrão.

```mermaid
flowchart TD
  subgraph MAPA["Fluxo do projeto"]
    subgraph entry["Entrada"]
      A("Arquivo JSON ou stdin<br/>exemplo.json")
      B("Leitura limitada e validação<br/>main em app.py")
    end
    subgraph rules["Regras"]
      C("Composição e texto seguro<br/>run e texto em app.py")
      D("Distribuição opcional do tempo<br/>planejar_tempo em app.py")
    end
    subgraph reports["Saídas locais"]
      E("Relatório ou esboço<br/>JSON ou Markdown")
      F("Roteiro para ensaio<br/>escrever_cronograma em app.py")
    end
    A --> B --> C
    C --> D
    C --> E
    D --> E
    D --> F
  end
  classDef card fill:#f1f3ff,stroke:#8b80ad,color:#222440
  classDef output fill:#e6f4ea,stroke:#82a993,color:#20362b
  class A,B,C,D,E card
  class F output
  style entry fill:#eef3ff,stroke:#8b80ad,color:#222440,rx:12px,ry:12px
  style rules fill:#e9f4ef,stroke:#82a993,color:#20362b,rx:12px,ry:12px
  style reports fill:#fff6eb,stroke:#95664c,color:#17243b,rx:12px,ry:12px
  style MAPA fill:#e4e8fb,stroke:#9b8cba,color:#232642,rx:14px,ry:14px
  linkStyle default stroke:#51466e,stroke-width:2px
```

## Rodar

Na raiz do projeto, use Python 3.10 ou mais recente. Não é necessário instalar pacotes. Por padrão, a ferramenta lê um JSON local e imprime o resultado em JSON no terminal.

```bash
python app.py exemplo.json
python -m unittest discover -v
```

## Uso

Preencha um título, texto-base, ideia central e conclusão. Cada ponto do esboço requer referência, explicação e aplicação. Copie o campo `esboco_markdown` para o seu editor.

Use `python app.py exemplo.json --validar` para conferir o arquivo sem
imprimir ou salvar o esboço. A mesma validação da geração, incluindo os
tempos quando informados, é aplicada. A saída fica vazia: código 0 indica
sucesso e código 2 indica erro, com diagnóstico no terminal. Para ler da
entrada padrão, use `python app.py - --validar`. Essa opção não combina
com `--markdown` ou `--cronograma`. A leitura aceita apenas arquivos regulares ou stdin; diagnósticos de abertura não incluem o caminho. Não há gravação do JSON nem envio de texto a serviços externos. Erros de chaves JSON repetidas indicam a posição no objeto, sem reproduzir o nome do campo.

Opcionalmente, adicione `"introducao": "Abra com uma pergunta sobre o texto-base."`
antes dos pontos no JSON. O esboço inclui uma seção **Introdução** depois da
ideia central. Se houver `minutos_introducao`, a duração aparece nessa seção;
`--cronograma` continua mostrando apenas os horários, sem o texto de abertura.

Em cada ponto, inclua opcionalmente `"transicao": "Agora, observe a segunda passagem."`.
Ela aparece depois da aplicação e ajuda a ligar o ponto seguinte ou a conclusão.
Não cria um bloco extra nem muda o cronograma.

Textos precisam ser representáveis em UTF-8. Caracteres incompletos em um JSON importado são recusados antes de gerar a saída. O texto preserva parágrafos, tabulações, Markdown e Unicode válido; CRLF é normalizado para LF, e os outros controles C0/C1 são representados literalmente em vez de emitidos para o terminal. A ferramenta não valida HTML nem sanitiza conteúdo Markdown para publicação web; use um editor local confiável.

## Divisão opcional do tempo por ponto

Adicione `"minutos_disponiveis": 10` ao objeto JSON para dividir esse tempo
entre os pontos do esboço. O campo aceita um inteiro de 1 a 1440 e precisa
reservar pelo menos um minuto para cada ponto. Por padrão, a divisão
começa no primeiro ponto.

A distribuição é igual, e minutos restantes vão para os primeiros pontos.
Por exemplo: três pontos em 10 minutos ficam nos intervalos 0–4, 4–7 e 7–10.
O JSON inclui o campo `tempo` com os intervalos e suas durações, e o Markdown
exibe o tempo previsto abaixo de cada ponto. Sem o campo opcional, os dois
formatos continuam com a mesma saída.

Para reservar o início e o fim da pregação, adicione `minutos_introducao`
e/ou `minutos_conclusao` ao lado de `minutos_disponiveis`. Use inteiros a
partir de zero; as reservas saem do total e o restante é dividido entre os pontos.
Para definir as durações manualmente, informe um campo `minutos` inteiro
positivo em **todos** os pontos. A soma não pode ultrapassar o tempo após
as reservas. Nesses modos, o JSON informa os intervalos da introdução e da
conclusão em `tempo`, além da folga em `minutos_livres`.
O Markdown mostra os horários previstos das reservas não nulas.

Para ensaiar com a divisão do tempo, sem imprimir o texto do sermão, use
`python app.py entrada.json --cronograma` após incluir `minutos_disponiveis`.

Para compartilhar apenas os horários e as durações, acrescente `--sem-titulos`.
O título do esboço é omitido e os pontos aparecem como `Ponto 1`, `Ponto 2` etc.
A opção só funciona com `--cronograma` e pode ser combinada com `--inicio`.
A saída mostra os intervalos, as reservas usadas e os minutos livres.
Essa opção não combina com `--markdown`. Para usar horários de relógio em vez
de minutos relativos, acrescente `--inicio 19:30` ao cronograma. O início usa
o formato de 24 horas `HH:MM`, sem data nem fuso; horários após a meia-noite
recebem `+1d`. As durações e a folga não mudam.

Experimente com o [exemplo de 18 minutos](exemplo-cronograma.json), que já
inclui as reservas. Ao iniciar às 19:30, a saída mostrará introdução de
3 minutos, pontos de 7 e 6 minutos e conclusão às 19:48, sem folga:

```bash
python app.py exemplo-cronograma.json --cronograma --sem-titulos --inicio 19:30
```

O `exemplo.json` padrão não contém a duração total e, por isso, serve para
gerar o esboço, mas não para executar `--cronograma` sem editar a entrada.

## Fontes e exemplos

Os exemplos incluem referências bíblicas, perguntas e anotações de demonstração. Consulte o texto e o contexto em uma [tradução publicada pela Sociedade Bíblica do Brasil](https://www.sbb.org.br/traducoes-da-biblia). Para aprofundar, o catálogo da [Nova Bíblia de Estudo Almeida](https://www.sbb.org.br/nova-almeida/biblias-de-estudo/biblia-de-estudo-almeida) e o do [Comentário Bíblico Pentecostal do Novo Testamento, CPAD](https://www.cpad.com.br/comentario-biblico-pentecostal-novo-testamento-/p) ajudam a identificar edições. Registre as páginas verificadas na sua própria consulta.

## Exportação para notas

Use `python app.py exemplo.json --markdown > relatorio.md` para exportar o esboço de pregação. O arquivo pode ser aberto diretamente no Obsidian ou em outro editor Markdown. O JSON continua sendo a saída padrão. O redirecionamento `>` é responsabilidade do terminal e pode substituir um arquivo existente.

Também é possível encadear a ferramenta com outro comando usando `-` como entrada. Exemplo em um terminal Bash:

```bash
cat exemplo.json | python app.py -
```

## Código e roteiro de estudo

Que validação preserva a relação entre um ponto, seu fundamento bíblico e a aplicação? O [guia de engenharia reversa](docs/ENGENHARIA_REVERSA.md) reúne o mapa dos módulos e uma pergunta técnica baseada no projeto.

Mantido por [João Junior](https://github.com/juniordev830).

## Pacote fonte e validação

Com Python 3.10+:

```bash
python tools/package_source.py
python tools/verify_source.py
```

A verificação compara duas gerações do ZIP byte a byte e executa a suíte
completa e os comandos JSON, Markdown, validação e cronograma na extração
independente. O arquivo fonte inclui código, exemplos existentes, documentação
e testes da lista explícita, sem dependências instaladas, executáveis ou
sermões pessoais. Não substitui arquivos de pacote existentes. Para reverter,
execute o commit anterior em outro diretório, preservando o JSON de entrada.
Veja o [histórico](CHANGELOG.md).

Medição local em Linux / Python 3.12.16, uma execução de aquecimento e três
medições seguintes da CLI JSON com stdin e dados fictícios, incluindo o início
do processo e leitura completa da saída:

| Pontos | Bytes JSON | Mediana (ms) |
|---:|---:|---:|
| 10 | 1.565 | 23,524 |
| 1.000 | 143.045 | 33,356 |
| 5.000 | 719.045 | 72,787 |

O limite de entrada continua em 1.000.000 de bytes. A medição não é garantia
de desempenho. Não há licença autoral declarada: o pacote é para validação
privada pelo mantenedor, sem autorização documentada para redistribuição
comercial. Nenhum serviço externo ou conteúdo editorial é consultado pela CLI.
