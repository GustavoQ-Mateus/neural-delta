# ADR 0013, origem da carga aerodinâmica na simulação

Status: Proposta
Data: 2026-12-29
Substitui em parte: ADR 0006, só a origem dos coeficientes usados pela corrida, e ADR 0009, só o lugar das próximas execuções de CFD

## Contexto
A rede vai aprender a pilotar o carro que a física descreve. Se o carro não tem carga, ela aprende a pilotar um carro errado.

A geometria 1.0.2 foi desenhada na 0.2.0 para mostrar o ar passando por um carro dentro do regulamento. Nenhum critério exigia uma carga mínima nem equilíbrio entre os eixos. O resultado da CFD, no modo de curva:

| Medida | Carro do projeto | Referência pública |
|---|---|---|
| Carga total, CL·A | 0,39 m² | 4,88 m², carro de Fórmula 1 do `laptime-simulation`, da TU Munique, anterior a 2026 |
| Arrasto, CD·A | 1,01 m² na curva e 0,96 m² na reta | 1,56 m², mesma fonte |
| Coeficiente de sustentação por eixo | -0,324 na frente e +0,037 atrás | 45% da carga na frente e 55% atrás, mesma fonte |

O eixo traseiro tem leve sustentação. Mesmo com o total corrigido, essa divisão tende a deixar o carro instável em alta velocidade.

Uma prévia descartável, com modelo de ponto de massa e as sete voltas de comparação da 0.3.0, mostrou mais três coisas. São estimativas, e a spec 0.4.0 refaz a conta no código.

1. **A telemetria não separa carga de atrito do pneu.** Com atrito constante de 1,5, 1,8 e 2,1, o melhor CL·A foi 6,3, 4,4 e 3,1 m², com erro quase igual. Um dos dois precisa vir de fora.
2. **A telemetria também não separa arrasto de potência elétrica.** A correlação entre os dois no ajuste foi de 0,96.
3. **Com um pneu publicado, a carga ajustada fica plausível.** O pneu da TU Munique leva a cerca de 3,5 m². Tirar do carro da mesma fonte os 15 a 30% anunciados para 2026 dá de 3,4 a 4,1 m². O pneu de Limebeer, Perantoni e Rao, com menos aderência, leva a cerca de 5,5 m².

## Decisão
**A corrida usa carga calibrada pela telemetria, com o pneu fixado por fonte pública. A CFD continua sendo a origem da cena 3D e o ponto de partida do arrasto.**

| Parâmetro | Origem |
|---|---|
| Atrito do pneu e queda com a carga vertical | `laptime-simulation`, da TU Munique, fixo durante a calibração. O pneu de Limebeer, Perantoni e Rao mede a incerteza |
| CL·A no modo de curva | Calibrado nas sete voltas de comparação |
| CL·A no modo de reta | O calibrado vezes 0,57, a razão entre os dois modos na CFD. Suposição declarada |
| Divisão entre os eixos | 45% na frente, da TU Munique. Suposição declarada, porque a telemetria não tem esterçamento. O carro precisa passar no teste de estabilidade |
| CD·A | O da CFD, por modo. Só é calibrado se o critério de reta reprovar na calibração, conforme a regra da spec |

Regras:
- **A volta de referência nunca entra na calibração.** As voltas de comparação, que a spec 0.3.0 trazia só para a tela, passam a ser o conjunto de calibração.
- **Os limites de aceite são escritos antes da execução.** O resultado contra a volta de referência é registrado mesmo se reprovar, e não volta para o ajuste.
- **Os parâmetros ficam num arquivo só, com versão e a origem de cada valor.** Trocar a origem da carga é trocar esse arquivo, sem mudar o modelo físico.
- **Todo CL·A calibrado sai com a faixa**, dada pelos dois pneus publicados. O texto diz "calibrado", nunca "medido" nem "calculado".
- **README e cena dizem a diferença.** O carro desenhado tem 0,39 m² de carga na CFD, e o simulado usa um valor calibrado.

### Geometria nova
Fica opcional e só é avaliada depois do Marco 1.
- Roda na máquina do autor, sem custo de nuvem. Antes de desenhar, uma execução mede o tempo. Se for inviável, a geometria não é feita.
- Nasce com meta: a carga e a divisão entre os eixos calibradas aqui. As asas são testadas separadas antes do carro inteiro.
- Só substitui a calibração se passar nos mesmos critérios de aceite.
- CFD paga exige decisão nova do autor, com teto de gasto escrito antes.

## Alternativas descartadas
- **Geometria nova com CFD agora.** A carga sairia da forma do carro, e o carro mostrado seria o simulado. Mas faltam cerca de 9 vezes de carga, o Cl ainda muda com a malha, e o atrito do pneu continuaria sem medida. Com os custos da 0.2.0, de 10 a 30 tentativas sairiam por cerca de US$ 50 a 115 sob demanda, sem garantia de resultado. O autor recusou esse custo em 2026-12-29.
- **Manter os coeficientes da CFD.** Tudo sairia do próprio cálculo, mas a prévia dá uma volta de cerca de 85 s com atrito 1,7, contra cerca de 71 s das voltas reais.
- **Multiplicar a CFD por um fator.** Acertaria o total e manteria a divisão errada entre os eixos.
- **Calibrar carga e atrito juntos.** Não exigiria fonte externa, mas o resultado seria arbitrário, porque pares muito diferentes erram quase igual.
- **Usar o CL·A da fonte sem calibrar.** Não teria ajuste nenhum, mas descreve um carro de outro regulamento.

## Consequências
- A rede pode treinar sem gasto de nuvem até o Marco 1.
- O carro 3D e o carro simulado deixam de ter a mesma carga, e isso precisa estar escrito onde os dois aparecem.
- A calibração usa a mesma pista e a mesma sessão da volta de referência. É uma validação fraca: mostra que o carro serve para Interlagos, não que serve para outra pista.
- Trocar a carga depois muda a versão do modelo e pede novo treino da rede.
- O pneu de referência é de um carro anterior a 2026, com pneus mais largos. Essa diferença fica absorvida no CL·A calibrado.

## Referências
- TU Munique, `laptime-simulation`, `laptimesim/input/vehicles/F1_Shanghai.ini`, commit `afa0aa7`, https://github.com/TUMFTM/laptime-simulation
- Limebeer, Perantoni e Rao, Optimal control of Formula One car energy recovery systems, 2014, apêndice B, https://ora.ox.ac.uk/objects/uuid:db0437cc-0b4f-495d-96d5-524ea4bfda5e
- Formula 1, atualização sobre as metas de carga e arrasto de 2026, conforme `docs/referencias.md`
- OpenF1, https://openf1.org/
