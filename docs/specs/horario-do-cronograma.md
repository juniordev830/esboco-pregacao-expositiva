# Horário de relógio no cronograma de ensaio

- `--cronograma --inicio HH:MM` mostra os intervalos em horário de relógio,
  usando início previsto opcional e o mesmo plano já validado.
- `HH:MM` exige dois dígitos ASCII por parte (00–23 e 00–59), sem data nem
  fuso. Horários depois da meia-noite recebem `+1d`.
- Introdução, pontos, conclusão, duração e folga mantêm o cálculo atual. Um
  início informado não faz a folga ocupar uma faixa de apresentação.
- Sem `--inicio`, a saída relativa e os demais formatos não mudam.
  `--inicio` sem cronograma, hora inválida e orçamento inexistente são erros
  com código 2 e stdout vazio.
