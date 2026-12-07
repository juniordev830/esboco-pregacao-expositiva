# Cronograma para ensaiar a pregação

Quem vai ensaiar pode consultar os horários e a folga sem imprimir as
explicações, aplicações e demais textos do sermão.

## Aceitação

- `--cronograma` lê arquivo ou stdin e exige `minutos_disponiveis`. Usa o plano
  validado, seja automático ou manual, sem recalcular a distribuição.
- Lista os intervalos relativos de cada ponto com seus títulos. Inclui
  introdução e conclusão quando houver reserva positiva.
- Informa tempo previsto, tempo disponível e minutos livres. Os títulos
  ocupam uma linha e caracteres de controle não saem brutos no terminal.
- Não combina com `--markdown`. Entrada inválida não imprime cronograma
  parcial. JSON e Markdown existentes mantêm a mesma saída.

Verificação: `python -m unittest -v test_tempo`.
