# ADR 0013, origem do carro simulado

Status: Aceita
Data: 2026-12-31
Substitui em parte: ADR 0006, só a origem dos coeficientes usados pela corrida enquanto o carro próprio não fica pronto

## Contexto
O projeto simula uma corrida, não copia a corrida real. A rede aprende a pilotar o carro que a física descreve, e esse carro precisa vir de física e de fonte pública. Ajustar os números dele até a volta simulada bater com a telemetria daria um acerto que não vem do modelo.

A geometria 1.0.2 foi desenhada na 0.2.0 para mostrar o ar passando por um carro dentro do regulamento. Nenhum critério exigia carga mínima nem equilíbrio entre os eixos. No modo de curva:

| Medida | Carro do projeto, pela CFD | Referência pública |
|---|---|---|
| Carga, CL·A | 0,39 m² | 4,88 m², carro de Fórmula 1 do `laptime-simulation`, da TU Munique, anterior a 2026 |
| Arrasto, CD·A | 1,01 m² | 1,56 m², mesma fonte |
| Divisão da carga | Toda na frente, com leve sustentação atrás | 45% na frente, mesma fonte |

Com 0,39 m², a prévia dá uma volta de cerca de 79 s, contra a média de 71,4 s das sete voltas de comparação, e o carro fica desequilibrado em alta velocidade.

## Decisão
**O carro da corrida nunca é ajustado pela telemetria. Até o carro próprio ficar pronto, a corrida usa um carro provisório, com valores de fonte pública. O redesenho do carro é obrigatório e corre em paralelo.**

### Uso da telemetria
| Uso | Permitido |
|---|---|
| Conferir o resultado contra a volta de referência | Sim |
| Ensinar a rede no começo do treino, com voltas que não são a de referência | Sim |
| Ajustar qualquer parâmetro do carro | Não |

### Carro provisório
| Parâmetro | Valor | Origem |
|---|---|---|
| CL·A no modo de curva | 3,78 m² | 4,88 m² da TU Munique menos 22,5%, o meio da redução de 15 a 30% anunciada para 2026 |
| CD·A no modo de curva | 1,25 m² | 1,56 m² da TU Munique menos 20%, o meio da redução anunciada de até 40% |
| CL·A e CD·A no modo de reta | 57% e 95% dos valores de curva | Razão entre os dois modos na CFD do projeto. Suposição declarada |
| Divisão da carga | 45% na frente | TU Munique. Suposição declarada |
| Pneu | Atrito e queda com a carga | TU Munique. O pneu de Limebeer, Perantoni e Rao mede a incerteza |
| Uso da parte elétrica | Fração em que a volta gasta 8,5 MJ | Recarga máxima por volta do artigo C5.2. Suposição declarada |

- O arrasto da CFD não serve aqui, porque é de um carro quase sem carga.
- A faixa publicada, de 3,42 a 4,15 m², acompanha o resultado como incerteza. Ela não é usada para escolher o valor que mais agrada.
- Os parâmetros ficam num arquivo só, com versão e a origem de cada valor. Trocar de carro é trocar o arquivo, sem mudar o modelo físico.
- README, cena e resultado dizem que o carro é provisório.

### Carro próprio
- Tem spec própria, em paralelo com a 0.4.0 e a 0.5.0. O Marco 1 só fecha com ele.
- **Meta:** CL·A de 3,8 m² no modo de curva, com 45% na frente. Vale como atingida a partir de 3,4 m², o começo da faixa publicada, com 40 a 50% na frente.
- A conta de carga por parte vem antes do desenho. Primeira versão, só com a pressão da malha `fine` e supondo rodas e carroceria iguais:

| Parte | Hoje | Necessário |
|---|---|---|
| Asa dianteira | 0,60 m² | 1,0 m² |
| Asa traseira | 0,17 m² | 1,1 m² |
| Assoalho e fundo | 0,32 m², com o centro a 1,05 m do eixo dianteiro | 2,5 m², com o centro a cerca de 2,0 m |
| Rodas e carroceria | -0,76 m² | -0,76 m² |

- **Estabilidade:** só vale o carro que passa no teste de estabilidade do carro, o CA-05 da spec 0.4.0, com os coeficientes por eixo da CFD. Ele é conferido depois de cada ajuste. Não é o CA-05 da spec 0.2.1, que mede se o cálculo da CFD estabilizou.
- Se o limite de execuções da ADR 0014 acabar antes da meta, fica o carro com mais carga entre os estáveis, com o número real dele. Nada é completado com telemetria nem com fator.
- Se nenhum carro for estável, a corrida segue com o provisório, o Marco 1 continua aberto e o autor decide.
- Com o carro próprio, a rede treina de novo e a comparação da 0.4.0 é refeita.

## Alternativas descartadas
- **Calibrar a carga e o uso elétrico pela telemetria.** Aproxima o carro da volta real, mas o acerto passa a vir do ajuste. A prévia também mostrou que a telemetria não separa carga de atrito do pneu, nem arrasto de potência elétrica. Recusada pelo autor em 2026-12-31.
- **Esperar o carro próprio para começar a física e a rede.** A rede treinaria uma vez só, mas tudo pararia por um desenho sem prazo certo.
- **Correr com os coeficientes da CFD atual.** Tudo sairia do cálculo do projeto, mas a rede aprenderia num carro sem carga e desequilibrado.
- **Multiplicar a CFD por um fator.** Acertaria o total e manteria a divisão errada entre os eixos.

## Consequências
- O erro contra a volta real pode ser maior que com calibração, e não há número para mexer e escondê-lo.
- A comparação vale mais, porque nenhuma volta real entrou na escolha dos parâmetros. As sete voltas de comparação já tinham sido vistas na prévia de 2026-12-29, e por isso a regra do meio da faixa foi fixada para todos os valores.
- Até o carro próprio, o carro desenhado e o carro simulado são diferentes, e isso fica escrito onde os dois aparecem.
- O carro próprio pode ficar abaixo da meta e ser bem mais lento que o real. O Marco 1 avalia se a rede pilota bem o carro do projeto, e a diferença para a volta real é mostrada sem reprovar o marco.

## Referências
- TU Munique, `laptime-simulation`, `laptimesim/input/vehicles/F1_Shanghai.ini`, commit `afa0aa7`, https://github.com/TUMFTM/laptime-simulation
- Limebeer, Perantoni e Rao, Optimal control of Formula One car energy recovery systems, 2014, apêndice B, https://ora.ox.ac.uk/objects/uuid:db0437cc-0b4f-495d-96d5-524ea4bfda5e
- Formula 1, atualização sobre o regulamento de 2026, https://corp.formula1.com/f1-2026-regulations-terminology-update/
- FIA, regulamento técnico de 2026, artigo C5.2, conforme `docs/referencias.md`
