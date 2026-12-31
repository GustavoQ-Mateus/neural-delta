# Spec v0.4.0, o carro anda

Status: Draft
Classificação: Agrupa, com a 0.7.0
Data: 2026-12-31

## Objetivo
Fazer um carro com física própria dar uma volta em Interlagos, sem rede neural, e medir o quanto ele difere da volta real. É a base que a rede vai pilotar na 0.5.0. Não há tela nova nem uso de nuvem.

## Lugar no roadmap
- **O que do núcleo faz funcionar:** física, pista e controle rodando juntos pela primeira vez. Dá para ver no comando que simula a volta inteira e a compara com a real.
- **Maior dúvida:** se um carro feito só de regulamento e fonte pública anda parecido com o real, sem ajuste. As faixas do CA-09 ao CA-11 respondem.

## Escopo
A spec sobe em três camadas. **Cada uma só começa quando a anterior passa nos critérios.** Se uma reprovar, o trabalho para e o resultado vai para o autor.

### Camada 1, o carro anda
1. **Modelo físico versão 1**, no contexto `vehicle`, conforme a ADR 0003.
   - Modelo de bicicleta no plano, com transferência de carga entre os eixos e tração só no eixo traseiro.
   - Pneu pela fórmula de Pacejka simplificada, com círculo de aderência e atrito que cai com a carga vertical.
   - Passo fixo, sem I/O e sem aleatoriedade. O valor do passo sai do CA-06.
   - Velocidade baixa e carro parado não geram divisão por zero nem valor inválido.
2. **Parâmetros do carro num arquivo só**, `sim/parameters/car-1.0.0.json`, com versão e a origem de cada valor: `regulation`, `published`, `cfd`, `derived` ou `assumed`. Valor sem origem, com outra origem, fora da faixa ou desconhecido é recusado. Arquivo de versão existente não é sobrescrito.
3. **Massa e combustível.** A massa diminui com o combustível gasto, dado pela energia do combustível e pelo poder calorífico.
4. **Potência.**
   - Motor a combustão com 400 kW.
   - Parte elétrica com a curva por velocidade do artigo C5.2 para `Overtake` ativo, porque as voltas são de treino livre, multiplicada por uma **fração de uso** constante.
   - A fração é a que faz a volta gastar 8,5 MJ, a recarga máxima por volta do artigo C5.2. Ela sai do perfil de velocidade, nunca da telemetria.
   - Não há bateria, recarga nem estratégia.
5. **Asas.** Modo de reta só nas duas zonas já usadas na 0.3.0, de 3800 a 290 m e de 800 a 1300 m, aproximadas. Fora delas, e com o freio acionado, modo de curva. A troca leva até 0,4 s, como no modelo de forças atual.

### Camada 2, o carro é estável e segue uma linha
6. **Carga por eixo.** O modelo de forças passa a dividir a carga entre os eixos, conforme a ADR 0013.
7. **Consulta à pista**, `TrackLookup`, no contexto `track`. Prepara a pista uma vez e, a cada passo, procura só perto da última posição.
8. **Perfil de velocidade**, `SpeedProfile`, no contexto `driving`. Calcula a maior velocidade possível em cada ponto da linha de curvatura mínima, com as mesmas forças do modelo físico.
9. **Seguidor de linha**, `LineFollower`, no contexto `driving`. Controle clássico, sem rede, que esterça, acelera e freia o modelo físico para seguir a linha e o perfil. Serve só para testar o carro. Ele não é um piloto virtual nem professor da rede.

### Camada 3, o carro é comparado com a volta real
10. **Comparação**, por `neural-delta vehicle compare`. O seguidor de linha dá uma volta lançada, e o comando relata, contra a volta de referência: tempo de volta e de setor, velocidade mínima por curva, velocidade máxima, tempo nas retas, combustível e energia elétrica gastos.
    - Relata o mesmo quadro para o carro com os coeficientes da CFD, para os dois extremos da faixa de CL·A e para o segundo pneu.
    - A média das voltas B a H aparece ao lado, só como informação.
    - A volta simulada fica em `data/`, com a versão do modelo e dos parâmetros. O contrato dela entra na spec em que a web passar a lê-la.
11. **Relevo.** O perfil de velocidade roda com e sem a inclinação da pista, tirada da altura pública das voltas B a H. A inclinação é medida com janelas de 31, 61, 121 e 201 m. O modelo físico continua plano, e o relevo não muda o carro.
12. **Benchmark**, por `neural-delta vehicle benchmark`, na máquina do autor.

### Tipos de curva
Pela velocidade mínima, na média das voltas B a H: **lenta** abaixo de 130 km/h, **média** de 130 a 200 km/h e **rápida** acima de 200 km/h. Só entram as curvas em que o carro perde pelo menos 2 km/h e tem um mínimo de velocidade próprio num trecho de 80 m, abaixo de 300 km/h, porque nas outras ele passa acelerando e elas não medem a carga. Na prévia são sete: cinco lentas, uma média e uma rápida.

## Fora do escopo
- Rede neural, ambiente Gymnasium e imitação, que são da 0.5.0.
- Qualquer ajuste de parâmetro do carro pela telemetria, conforme a ADR 0013.
- Redesenho do carro e qualquer execução de CFD, que têm spec própria.
- Qualquer mudança na `web`, inclusive as linhas de tipo de curva no mapa, que vão para a 0.7.0.
- Bateria, recarga e estratégia de uso da energia elétrica, que são da 0.8.0.
- Modelo de quatro rodas, temperatura e desgaste de pneu, vácuo e ar sujo.
- Dados novos. A spec usa só o que a 0.3.0 já baixa.

## Desenho
- **Módulos tocados:** `driving` depende de `vehicle`, `aero` e `track`. `vehicle` depende de `aero`. `cli` chama todos e lê `telemetry`. Nenhum contexto do domínio conhece `telemetry`.
- **Domínio:** objetos imutáveis e funções puras, conforme a ADR 0015.

| Objeto ou função | Regra que protege |
|---|---|
| `CarParameters` | Todo valor dentro da faixa física |
| `CarState` e `Controls` | Todo número finito, comandos dentro dos limites |
| `TireModel` | Força combinada dentro do círculo de aderência |
| `PhysicsModel.step` | Cargas verticais somam peso mais carga aerodinâmica, e a massa só diminui |
| `AeroForceModel` | Carga dos eixos soma a carga total, e a asa troca em até 0,4 s |
| `SpeedProfile` | Velocidade em cada ponto alcançável com as forças do carro |
| `TrackLookup` | Mesma resposta da consulta completa à pista |

- **Portas e adaptadores:** nenhuma interface nova. A `cli` lê e valida o JSON, monta os objetos do domínio, chama o cálculo e grava em `data/` e no MLflow.
- **Fluxo:**

| Passo | Se falhar |
|---|---|
| Ler e validar os parâmetros e as voltas | Recusa antes de rodar, com código 4 |
| Achar a fração de uso elétrico | Se nem com 100% a volta gastar 8,5 MJ, usa 100% e avisa |
| Calcular o perfil de velocidade | Recusa se algum ponto não tiver solução, com código 5 |
| Simular a volta | Saída da pista, valor inválido ou mais de 180 s encerra a volta com o motivo e a distância, com código 5 |
| Comparar com a volta de referência | Registra a faixa de cada critério. Fora da faixa que passa, código 6, com o resultado salvo |

- **Dados e concorrência:** um carro por vez, sem estado compartilhado. Cada execução grava na própria pasta.
- **Em TDD:** pneu, transferência de carga, passo da física, potência, combustível, asas, carga por eixo, consulta à pista, perfil de velocidade, fração de uso, seguidor e recusas do arquivo de parâmetros. O relatório mostra cada teste falhando antes e passando depois. A comparação com dado real é verificada por comando.
- **Quebra proposital na revisão:** com o círculo de aderência desligado, o teste do CA-04 tem de reprovar.

## Decisões
- **ADR 0013**, que esta spec traz para aprovação: carro provisório de fonte pública e nenhum ajuste pela telemetria.
- **ADR 0015**, que esta spec traz para aprovação: objetos imutáveis, funções puras e um carro por vez.
- ADR 0003: modelo de bicicleta, em Python. O protótipo do núcleo usou números simples do Python, e não vetores do NumPy.
- ADR 0004: passo fixo, sem tela e determinístico.
- ADR 0010: a volta de referência é o conjunto de avaliação.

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
| CL·A no modo de curva | 3,78 m² | ADR 0013. Faixa de 3,42 a 4,15 |
| CD·A no modo de curva | 1,25 m² | ADR 0013 |
| CL·A e CD·A no modo de reta | 2,15 m² e 1,19 m² | ADR 0013, 57% e 95% dos valores de curva |
| Divisão da carga na frente | 45% | TU Munique, conforme a ADR 0013 |
| Atrito lateral, frente e trás | 1,85 e 2,15 a 3000 N por pneu | TU Munique |
| Atrito longitudinal, frente e trás | 1,65 e 1,95 a 3000 N por pneu | TU Munique |
| Queda do atrito com a carga | 0,00005 por N | TU Munique |
| Segundo pneu, só para a faixa | Lateral de 1,80 a 1,45 e longitudinal de 1,75 a 1,40, de 2000 a 6000 N | Limebeer, Perantoni e Rao |
| Motor a combustão | 400 kW | FIA, meta aproximada |
| Rendimento da transmissão | 0,96 | TU Munique |
| Poder calorífico do combustível | 39,5 MJ/kg | Meio da faixa de 38 a 41 do regulamento. Suposição |
| Resistência à rolagem | 0,03 | TU Munique |

Se o carro reprovar no CA-05, a divisão da carga pode ir a no mínimo 40% na frente, com o valor registrado. Nenhum outro valor muda sem voltar ao autor.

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
| CA-04 | 1 | Em qualquer estado e comando dentro da faixa, a força de cada eixo não passa do círculo de aderência, a soma das cargas verticais é o peso mais a carga aerodinâmica, e nenhum valor sai inválido | Teste por propriedade, e a quebra proposital da revisão |
| CA-05 | 2 | **Estabilidade.** A 100, 200 e 300 km/h em reta, depois de um desvio de 1 grau na orientação e sem corrigir o volante, a velocidade de giro cai a menos de 10% do pico em até 2 s. Com a divisão de carga da CFD, o resultado é relatado | Teste do pytest e tabela no changelog |
| CA-06 | 2 | **Passo.** O passo escolhido muda o tempo de volta em no máximo 0,01 s contra um passo quatro vezes menor | Comando, registrado no changelog |
| CA-07 | 2 | **Seguidor.** Completa uma volta sem sair da pista, a no máximo 1 m da linha, com tempo a no máximo 2% do tempo do perfil de velocidade | Comando com a pista real e teste com pista sintética |
| CA-08 | 1 e 2 | **Nada vem da telemetria.** O arquivo de parâmetros recusa valor sem origem ou com origem fora da lista, e a fração de uso elétrico é calculada sem ler nenhuma volta real, com a energia da volta a no máximo 1% de 8,5 MJ | Teste do pytest |
| CA-09 | 3 | **Carga nas curvas.** Erro médio absoluto da velocidade mínima, por tipo de curva, conforme a tabela de faixas | Comando com dado real, com a tabela por curva no changelog |
| CA-10 | 3 | **Arrasto e potência nas retas.** Erro da velocidade máxima e do tempo em cada uma das duas retas, de 3800 a 4300 m e de 800 a 1250 m, conforme a tabela de faixas | Comando com dado real, registrado no changelog |
| CA-11 | 3 | **Tempo de volta**, conforme a tabela de faixas. Ele não aprova o carro sozinho, porque erros de curva e de reta se compensam | Comando com dado real |
| CA-12 | 3 | O carro provisório erra menos que o carro com os coeficientes da CFD na curva média, na rápida e no tempo de volta. Nas lentas, em que o pneu manda, o resultado é só relatado | Comando com dado real |
| CA-13 | 3 | O efeito da inclinação é relatado em tempo de volta e em maior diferença de velocidade, para as quatro janelas. O efeito da curvatura vertical é relatado à parte, com a variação entre as janelas | Comando com dado real, registrado no changelog |
| CA-14 | 3 | **Velocidade de cálculo.** O modelo completo, com a consulta à pista e o seguidor de linha, roda pelo menos 100 vezes mais rápido que o tempo real, num núcleo. Mediana de 5 execuções de uma volta | `vehicle benchmark` na máquina do autor, com a máquina descrita no changelog |
| CA-15 | Todas | Duas execuções iguais dão resultado idêntico bit a bit na mesma máquina | Teste do pytest |
| CA-16 | 3 | A comparação fica no MLflow com a versão do modelo físico, a versão e o hash dos parâmetros, o hash do manifesto e as voltas usadas, pela ordem e nunca pelo número do carro | Teste do pytest |
| CA-17 | Todas | As dependências entre contextos seguem a ADR 0015, e `vehicle` e `driving` não importam I/O, rede nem SciPy | Teste de arquitetura |

### Faixas contra a volta de referência
| Critério | Passa | Aproximado |
|---|---|---|
| CA-09, curvas lentas, média e rápida | até 10%, 10% e 12% | até 15% em cada tipo |
| CA-10, velocidade máxima e tempo em cada reta | até 3% e 4% | até 5% e 6% |
| CA-11, tempo de volta | até 3% | até 5% |

- **Tudo em "Passa":** o carro provisório está aprovado para a 0.5.0.
- **Algum em "Aproximado", nenhum acima:** a spec fecha, a 0.5.0 pode começar, e todo resultado com esse carro diz que ele é aproximado.
- **Algum acima de "Aproximado":** a spec não fecha, e o autor decide.
- Os outros critérios não têm faixa intermediária. Em qualquer caso, o número é registrado e nenhum parâmetro é mexido para passar.

A rede treina de novo quando o carro próprio chegar, e a comparação é refeita com as mesmas faixas.

## O que a prévia indicou
Roteiro descartável, com ponto de massa, 800 kg, rolagem de 0,012 e pista plana, contra a média das voltas B a H, de 71,4 s. Serve para mostrar que os limites são possíveis, não é resultado. A volta de referência não foi usada.

| Carro | Tempo de volta | Velocidade máxima | Erro nas lentas, média e rápida |
|---|---|---|---|
| **Provisório, da ADR 0013** | 69,2 s, 3,1% mais rápido | 4,8% acima | 10%, 7% e 9% |
| Com CL·A de 3,42 m² | 69,9 s | 5,0% acima | 9%, 9% e 12% |
| Com CL·A de 4,15 m² | 68,5 s | 4,5% acima | 11%, 6% e 7% |
| Com o segundo pneu | 73,1 s | 5,5% acima | 6%, 16% e 19% |
| Coeficientes da CFD | 79,0 s | 7,7% acima | 7%, 21% e 28% |

- **O mais provável é o carro cair em "Aproximado"**, pela velocidade máxima e pelo tempo de volta. A folga na velocidade máxima é de 0,2 ponto, então ele também pode reprovar.
- **A velocidade máxima sobra** porque a fração de uso é constante. O carro real corta a parte elétrica no fim da reta, e isso só entra na 0.8.0.
- **Inclinação:** cerca de 0,05 s na volta e até 7 km/h num ponto, estável entre as janelas.
- **Curvatura vertical:** de 0,1 a 0,4 s conforme a janela, então inconclusiva.
- **Velocidade de cálculo:** o núcleo sozinho rodou cerca de 760 vezes o tempo real, com passo de 5 ms. Com a consulta à pista que existe hoje, a conta cai para cerca de 20 vezes, e por isso entra a `TrackLookup`.

## Limites que o texto público precisa dizer
- O carro é provisório, montado com valores publicados de um carro anterior a 2026 e reduções anunciadas. Ele não é o carro da cena 3D.
- Nas retas, o que se compara é o conjunto de arrasto e potência, porque a telemetria não separa os dois.
- Há só uma curva média e uma rápida em que a carga limita a velocidade.
- A posição das voltas B a H na pista parte do alinhamento da volta de referência. Elas só classificam as curvas e dão a altura da pista, e não mudam o carro.

## Impacto em contrato e schema
Nenhum em `docs/contratos/`. O arquivo de parâmetros é interno à `sim` e validado na leitura.

## Impacto em segurança
Nenhuma superfície nova: sem rede, sem credencial e sem nuvem. O arquivo de parâmetros não traz dado de telemetria.

## O que observar
- Log por execução com as versões, o tempo de volta, a faixa de cada critério e o erro por tipo de curva.
- Aviso quando a volta terminar antes do fim, com o motivo e a distância.

## Verificação
Em `sim/`:
```
uv sync --locked
uv run ruff check .
uv run ruff format --check .
uv run pyright
uv run pytest
```
Com o dado real, na ordem: `vehicle compare` e `vehicle benchmark`.

## Divisão do trabalho
| Escopo | Branch | Worktree | Depende de |
|---|---|---|---|
| `sim`, camadas 1 e 2 | `feature/carro-fisica` | `.worktrees/carro-fisica` | Esta spec na `main` |
| `sim`, camada 3 | `feature/carro-comparacao` | `.worktrees/carro-comparacao` | A primeira entrega na `main` |

## Ações do autor
- Autorizar a sessão a rodar os comandos com dado real na máquina dele, ou rodar.
- Deixar a máquina sem outra carga pesada durante o benchmark.

## Changelog
