# Spec v0.4.0, o carro anda

Status: Draft
Classificação: Agrupa, com a 0.7.0
Data: 2026-12-29

## Objetivo
Fazer o carro do projeto dar uma volta em Interlagos com física própria, sem rede neural, e medir o quanto ele se parece com as voltas reais. É a base que a rede vai pilotar na 0.5.0. Não há tela nova nem uso de nuvem.

## Escopo
A spec sobe em quatro camadas. **Cada uma só começa quando a anterior passa nos critérios.** Se uma reprovar, o trabalho para e o resultado vai para o autor.

### Camada 1, o carro anda
1. **Modelo físico versão 1**, no contexto `vehicle`, conforme a ADR 0003.
   - Modelo de bicicleta no plano, com transferência de carga entre os eixos e tração só no eixo traseiro.
   - Pneu pela fórmula de Pacejka simplificada, com círculo de aderência e atrito que cai com a carga vertical.
   - Passo fixo, sem I/O e sem aleatoriedade. O valor do passo sai do CA-06.
   - Velocidade baixa e carro parado não geram divisão por zero nem valor inválido.
2. **Parâmetros do carro num arquivo só**, `sim/parameters/car-1.0.0.json`, com versão e a origem de cada valor: `regulation`, `published`, `cfd`, `calibrated` ou `assumed`. A linha de comando lê e valida. Valor sem origem, fora da faixa ou desconhecido é recusado.
3. **Massa e combustível.** A massa diminui com o combustível gasto, dado pela energia do combustível e pelo poder calorífico.
4. **Potência.**
   - Motor a combustão com 400 kW.
   - Parte elétrica com a curva por velocidade do artigo C5.2 para `Overtake` ativo, porque as voltas são de treino livre, multiplicada por uma **fração de uso** constante e declarada.
   - A energia elétrica gasta na volta é relatada. Não há bateria, recarga nem estratégia.
5. **Asas.** Modo de reta só nas duas zonas já usadas na 0.3.0, de 3800 a 290 m e de 800 a 1300 m, aproximadas. Fora delas, e com o freio acionado, modo de curva. A troca leva até 0,4 s, como no modelo de forças atual.

### Camada 2, o carro é estável e segue uma linha
6. **Carga por eixo.** O modelo de forças passa a dividir a carga entre os eixos, conforme a ADR 0013.
7. **Perfil de velocidade**, `SpeedProfile`, no contexto `driving`. Calcula a maior velocidade possível em cada ponto da linha de curvatura mínima, com as mesmas forças do modelo físico. É rápido e serve à calibração.
8. **Seguidor de linha**, `LineFollower`, no contexto `driving`. Controle clássico, sem rede, que esterça, acelera e freia o modelo físico para seguir a linha e o perfil. Serve só para testar o carro. Ele não é um piloto virtual nem professor da rede.

### Camada 3, a carga é calibrada
9. **Calibração**, por `neural-delta vehicle calibrate`, nas sete voltas de comparação da 0.3.0, de B a H.
   - O pneu fica fixo. São ajustados só o CL·A do modo de curva e a fração de uso elétrico.
   - O CD·A começa no valor da CFD. Se o CA-10 reprovar com ele, o CD·A também é ajustado, uma vez, com a energia elétrica da volta limitada a 8,5 MJ, a recarga máxima por volta do artigo C5.2.
   - A conta é refeita com o segundo pneu publicado, para dar a faixa do CL·A.
   - O comando recusa rodar se a volta de referência estiver entre as voltas de calibração.
   - O resultado vai para o MLflow e é escrito num arquivo de parâmetros novo. Ele só vira o oficial por commit.

### Camada 4, o carro é comparado com a volta real
10. **Comparação**, por `neural-delta vehicle compare`. O seguidor de linha dá uma volta lançada, e o comando relata, contra a volta de referência: tempo de volta e de setor, velocidade mínima por curva, velocidade máxima, tempo nas retas, combustível e energia elétrica gastos.
    - Relata também o mesmo quadro para o carro com os coeficientes da CFD, como ponto de partida.
    - A volta simulada fica em `data/`, com a versão do modelo e dos parâmetros. O contrato dela entra na spec em que a web passar a lê-la.
11. **Relevo.** O perfil de velocidade roda com e sem a inclinação da pista, tirada da altura pública das voltas B a H. A inclinação é medida com janelas de 31, 61, 121 e 201 m. O modelo físico continua plano.
12. **Benchmark**, por `neural-delta vehicle benchmark`, na máquina do autor.

### Tipos de curva
Pela velocidade mínima, na média das voltas B a H: **lenta** abaixo de 130 km/h, **média** de 130 a 200 km/h e **rápida** acima de 200 km/h. Só entram as curvas em que o carro perde pelo menos 2 km/h e tem um mínimo de velocidade próprio num trecho de 80 m, abaixo de 300 km/h, porque nas outras ele passa acelerando e elas não medem a carga. Na prévia são sete: cinco lentas, uma média e uma rápida.

## Fora do escopo
- Rede neural, ambiente Gymnasium e imitação, que são da 0.5.0.
- Qualquer mudança na `web`, inclusive as linhas de tipo de curva no mapa, que vão para a 0.7.0.
- Bateria, recarga e estratégia de uso da energia elétrica, que são da 0.8.0.
- Geometria nova e qualquer execução de CFD, conforme a ADR 0013.
- Modelo de quatro rodas, temperatura e desgaste de pneu, vácuo e ar sujo.
- Dados novos. A spec usa só o que a 0.3.0 já baixa.

## Decisões
- **ADR 0013**, que esta spec traz para aprovação: carga calibrada, pneu de fonte pública e nenhum gasto de nuvem.
- ADR 0003: modelo de bicicleta, em Python. O protótipo do núcleo usou números simples do Python, e não vetores do NumPy.
- ADR 0004: passo fixo, sem tela e determinístico.
- ADR 0010: a volta de referência é o conjunto de avaliação e não entra na calibração.

### Valores de partida
| Parâmetro | Valor | Origem |
|---|---|---|
| Massa mínima sem pneus | 724 kg | Regulamento, C4.1 |
| Massa total mínima | 768 kg | Pirelli e imprensa. Os 44 kg de pneus são a diferença, não um número oficial |
| Combustível a bordo | 10 kg | Suposição. A fonte não informa |
| Massa no eixo dianteiro | 45% | Entre os limites do C4.2, de pelo menos 44% na frente e 54% atrás |
| Entre-eixos | 3,4 m | Geometria 1.0.2 e C2.3 |
| Altura do centro de massa | 0,30 m | Limebeer, Perantoni e Rao |
| Inércia de guinada | 450 kg·m² | Limebeer, Perantoni e Rao, carro de 660 a 710 kg |
| Atrito lateral, frente e trás | 1,85 e 2,15 a 3000 N por pneu | TU Munique |
| Atrito longitudinal, frente e trás | 1,65 e 1,95 a 3000 N por pneu | TU Munique |
| Queda do atrito com a carga | 0,00005 por N | TU Munique |
| Segundo pneu, só para a faixa | Lateral de 1,80 a 1,45 e longitudinal de 1,75 a 1,40, de 2000 a 6000 N | Limebeer, Perantoni e Rao |
| Motor a combustão | 400 kW | FIA, meta aproximada |
| Rendimento da transmissão | 0,96 | TU Munique |
| Poder calorífico do combustível | 39,5 MJ/kg | Meio da faixa de 38 a 41 do regulamento. Suposição |
| Resistência à rolagem | 0,03 | TU Munique |
| Divisão da carga na frente | 45% | TU Munique, conforme a ADR 0013 |

Se o carro reprovar no CA-05, a divisão da carga pode ir a no mínimo 40% na frente, com o valor registrado. Nenhum outro valor de partida muda sem voltar ao autor.

## Dependências novas
| Dependência | Para quê | Licença |
|---|---|---|
| `hypothesis` 6.179.0, só em desenvolvimento | Testes por propriedade do modelo físico, previstos na ADR 0003 | MPL-2.0 |

## Critérios de aceite
Os limites foram escritos antes da execução. Critério com dado real roda na máquina do autor. O CI usa só dado sintético.

| Id | Camada | Critério | Como verificar |
|---|---|---|---|
| CA-01 | 1 | **Reta.** A velocidade máxima fica a no máximo 0,5% da calculada à mão pelo equilíbrio entre potência, arrasto e rolagem | Teste do pytest |
| CA-02 | 1 | **Frenagem.** De 300 a 100 km/h, em reta e sem carga aerodinâmica nem arrasto, com atrito constante e a melhor divisão de freio, a distância fica a no máximo 2% da calculada à mão | Teste do pytest |
| CA-03 | 1 | **Curva de raio fixo.** A maior velocidade sustentada, com e sem carga aerodinâmica, fica a no máximo 2% da calculada à mão | Teste do pytest |
| CA-04 | 1 | Em qualquer estado e comando dentro da faixa, a força de cada eixo não passa do círculo de aderência, a soma das cargas verticais é o peso mais a carga aerodinâmica, e nenhum valor sai inválido | Teste por propriedade |
| CA-05 | 2 | **Estabilidade.** A 100, 200 e 300 km/h em reta, depois de um desvio de 1 grau na orientação e sem corrigir o volante, a velocidade de giro cai a menos de 10% do pico em até 2 s. Com a divisão de carga da CFD, o resultado é relatado | Teste do pytest e tabela no changelog |
| CA-06 | 2 | **Passo.** O passo escolhido muda o tempo de volta em no máximo 0,01 s contra um passo quatro vezes menor | Comando, registrado no changelog |
| CA-07 | 2 | **Seguidor.** Completa uma volta sem sair da pista, a no máximo 1 m da linha, com tempo a no máximo 2% do tempo do perfil de velocidade | Comando com a pista real e teste com pista sintética |
| CA-08 | 3 | A calibração recusa a volta de referência, e com voltas sintéticas de parâmetros conhecidos recupera o CL·A com erro de até 5% | Teste do pytest |
| CA-09 | 3 e 4 | **Carga nas curvas.** O erro médio absoluto da velocidade mínima é de no máximo 10% nas lentas, 10% na média e 12% na rápida. Vale na calibração, contra a média de B a H, e depois contra a volta de referência | Comando com dado real, com a tabela por curva no changelog |
| CA-10 | 3 e 4 | **Arrasto e potência nas retas.** A velocidade máxima erra no máximo 3%, e o tempo em cada uma das duas retas, de 3800 a 4300 m e de 800 a 1250 m, erra no máximo 4%. Vale na calibração e depois contra a volta de referência | Comando com dado real, registrado no changelog |
| CA-11 | 4 | O tempo de volta erra no máximo 3% contra a volta de referência. Ele não aprova o carro sozinho, porque erros de curva e de reta se compensam | Comando com dado real |
| CA-12 | 4 | O carro calibrado erra menos que o carro com os coeficientes da CFD em todos os tipos de curva | Comando com dado real |
| CA-13 | 4 | O efeito da inclinação é relatado em tempo de volta e em maior diferença de velocidade, para as quatro janelas. O efeito da curvatura vertical é relatado à parte, com a variação entre as janelas | Comando com dado real, registrado no changelog |
| CA-14 | 4 | **Velocidade de cálculo.** O modelo completo, com a consulta à pista e o seguidor de linha, roda pelo menos 100 vezes mais rápido que o tempo real, num núcleo. Mediana de 5 execuções de uma volta | `vehicle benchmark` na máquina do autor, com a máquina descrita no changelog |
| CA-15 | Todas | Duas execuções iguais dão resultado idêntico bit a bit na mesma máquina | Teste do pytest |
| CA-16 | Todas | Calibração e comparação ficam no MLflow com a versão do modelo físico, a versão e o hash dos parâmetros, o hash do manifesto e as voltas usadas, pela ordem e nunca pelo número do carro | Teste do pytest |
| CA-17 | Todas | `vehicle` e `driving` não importam I/O, rede nem SciPy | Teste de arquitetura |

**Se o CA-09, o CA-10, o CA-11 ou o CA-12 reprovar contra a volta de referência**, o resultado é registrado e nada é reajustado para passar. O autor decide o passo seguinte. A 0.5.0 não começa antes disso.

## O que a prévia indicou
Roteiro descartável, com ponto de massa, 800 kg, rolagem de 0,012, pista plana e a média da frente e de trás no atrito do pneu. Serve para mostrar que os limites são exigentes mas possíveis, não é resultado.

| Carro | CL·A | Tempo de volta | Erro na velocidade mínima, lentas, média e rápida |
|---|---|---|---|
| Pneu da TU Munique, só CL·A e uso elétrico ajustados | 3,6 m² | 70,5 s | 9%, 8% e 10% |
| Pneu de Limebeer, Perantoni e Rao, idem | 5,6 m² | 71,1 s | 7%, 10% e 10% |

- **A folga é pequena de propósito.** O modelo de verdade pode reprovar, e o risco está escrito.
- **A curva rápida é a mais difícil.** O carro simulado passa cerca de 21 km/h mais lento perto de 2070 m. Parte disso pode vir da linha calculada, que não é o traçado do piloto.
- **Velocidade máxima:** com o arrasto da CFD, a prévia deu 333 km/h, contra 324 km/h na média das sete voltas, 2,8% a mais. O CA-10 pode exigir o ajuste do CD·A.
- **Inclinação:** cerca de 0,05 s na volta e até 7 km/h num ponto, estável entre as janelas.
- **Curvatura vertical:** de 0,1 a 0,4 s conforme a janela, então inconclusiva.
- **Velocidade de cálculo:** o núcleo sozinho rodou cerca de 760 vezes o tempo real, com passo de 5 ms.

## Limites que o texto público precisa dizer
- A carga é calibrada, não medida, e vem com faixa.
- A validação usa a mesma pista e a mesma sessão da calibração, com outro carro e outro piloto.
- Nas retas, o que se valida é o conjunto de arrasto e potência, porque a telemetria não separa os dois.
- Há só uma curva média e uma rápida em que a carga limita a velocidade.
- O carro desenhado na cena 3D não tem a carga do carro simulado.

## Impacto em contrato e schema
Nenhum em `docs/contratos/`. O arquivo de parâmetros é interno à `sim` e validado na leitura.

## Impacto em segurança
Nenhuma superfície nova: sem rede, sem credencial e sem nuvem. O arquivo de parâmetros traz só coeficientes agregados, com crédito ao OpenF1, e nenhuma amostra de telemetria.

## O que observar
- Log por execução com as versões, o tempo de volta e o erro por tipo de curva.
- Aviso quando a calibração terminar com um parâmetro no limite da faixa, sinal de que falta física no modelo.

## Verificação
Em `sim/`:
```
uv sync --locked
uv run ruff check .
uv run ruff format --check .
uv run pyright
uv run pytest
```
Com o dado real, na ordem: `vehicle calibrate`, `vehicle compare` e `vehicle benchmark`.

## Divisão do trabalho
| Escopo | Branch | Worktree | Depende de |
|---|---|---|---|
| `sim`, camadas 1 e 2 | `feature/carro-fisica` | `.worktrees/carro-fisica` | Esta spec na `main` |
| `sim`, camadas 3 e 4 | `feature/carro-calibracao` | `.worktrees/carro-calibracao` | A primeira entrega na `main` |

## Ações do autor
- Autorizar a sessão a rodar os comandos com dado real na máquina dele, ou rodar.
- Deixar a máquina sem outra carga pesada durante o benchmark.

## Changelog
