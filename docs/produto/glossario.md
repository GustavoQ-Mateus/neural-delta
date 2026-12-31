# Glossário do domínio

Status: Aprovada

Nomes de classes, módulos, tabelas, eventos e rotas vêm da coluna **No código**. Termo novo entra aqui antes de entrar no código. Os contextos são a proposta para a ADR 0001 e podem mudar com ela.

## Pista, contexto `track`
| Termo | No código | Definição |
|---|---|---|
| Pista | `Track` | Circuito descrito pela linha central e pelas bordas esquerda e direita, em metros, num sistema de coordenadas próprio |
| Borda | `TrackBoundary` | Limite esquerdo ou direito da pista. Sair dele é sair da pista |
| Largura da pista | `track_width` | Distância entre as bordas medida perpendicular à linha central, variável ao longo da volta |
| Linha central | `centerline` | Curva que passa no meio da pista e serve de referência de posição |
| Distância percorrida | `distance` | Posição ao longo da linha central, em metros a partir da linha de chegada |
| Setor | `Sector` | Um dos três trechos oficiais em que a volta é dividida para cronometragem |
| Consulta à pista | `TrackLookup` | Pista preparada uma vez para achar, a cada passo, a posição e a distância até as bordas perto da última posição |
| Linha de curvatura mínima | `MinimumCurvatureLine` | Linha calculada dentro das bordas que minimiza a curvatura. Não é volta de ninguém, e aparece sempre como calculada |
| Curvatura | `curvature` | Inverso do raio da curva num ponto, em 1/m. Zero numa reta |

## Pilotagem, contexto `driving`
| Termo | No código | Definição |
|---|---|---|
| Traçado | `RacingLine` | Caminho que o carro realmente faz dentro das bordas. Não é a linha central |
| Ponto de tangência | `turn_in_point` | Onde o piloto começa a esterçar para entrar na curva |
| Ápice | `apex` | Ponto do traçado mais próximo da parte interna da curva |
| Saída de curva | `exit` | Trecho depois do ápice em que o carro volta a acelerar e abre para a borda externa |
| Ponto de frenagem | `braking_point` | Onde o piloto começa a frear antes da curva |
| Trail braking | `trail_braking` | Continuar freando, aliviando aos poucos, durante a entrada da curva, usando a aderência que sobra |
| Volta | `Lap` | Uma passagem completa pela linha de chegada |
| Tempo de volta | `lap_time` | Duração da volta, em segundos |
| Delta | `delta` | Diferença de tempo entre duas voltas ao longo da distância, positiva quando a volta comparada está mais lenta |
| Perfil de velocidade | `SpeedProfile` | Maior velocidade possível em cada ponto de uma linha, calculada pelas forças do carro |
| Seguidor de linha | `LineFollower` | Controle clássico, sem rede, que leva o carro por uma linha. Serve para testar o carro e não é um piloto virtual |
| Comandos | `Controls` | Acelerador, freio e esterçamento que o piloto aplica a cada passo |

## Física do carro, contexto `vehicle`
| Termo | No código | Definição |
|---|---|---|
| Carro | `Car` | Corpo com massa, potência, aerodinâmica e pneus, regido pelo modelo físico |
| Estado do carro | `CarState` | Posição, orientação, velocidade e demais variáveis num instante |
| Passo de simulação | `step` | Avanço do estado num intervalo fixo de tempo |
| Modelo físico | `PhysicsModel` | Conjunto de equações que leva o estado e os comandos ao próximo estado, com versão própria |
| Massa | `mass` | Massa do carro com piloto, em kg, que diminui com o combustível |
| Combustível | `fuel_mass` | Massa de combustível a bordo, em kg |
| Força G | `g_force` | Aceleração longitudinal e lateral dividida pela gravidade |
| Círculo de aderência | `grip_circle` | Limite combinado de força longitudinal e lateral que o pneu suporta. Frear e virar ao mesmo tempo dividem esse limite |
| Modelo de pneu | `TireModel` | Relação entre escorregamento e força do pneu. O projeto usa a fórmula de Pacejka simplificada |
| Escorregamento | `slip` | Diferença entre a velocidade da roda e a do chão, longitudinal como razão e lateral como ângulo |
| Composto | `Compound` | Tipo de borracha do pneu, de mais macio a mais duro, ou de chuva |
| Janela de operação | `operating_window` | Faixa de temperatura em que o composto dá a aderência máxima |
| Desgaste | `wear` | Perda de aderência do pneu com o uso |
| Parâmetros do carro | `CarParameters` | Valores que descrevem o carro para o modelo físico, com versão e a origem de cada um |
| Carro provisório | `car-1.0.0` | Carro com valores de fonte pública, usado até o carro próprio ficar pronto |
| Carro próprio | `car-2.0.0` | Carro com os coeficientes calculados pela CFD da geometria do projeto |
| Fração de uso elétrico | `electric_deployment_fraction` | Parte constante da potência elétrica permitida que o carro usa, enquanto não há bateria no modelo. É a que faz a volta gastar a recarga máxima do regulamento |
| Stint | `Stint` | Sequência de voltas com o mesmo jogo de pneus, entre duas paradas |

## Aerodinâmica, contexto `aero`
| Termo | No código | Definição |
|---|---|---|
| Carga aerodinâmica | `downforce` | Força do ar que empurra o carro contra o chão e aumenta a aderência, em N |
| Arrasto | `drag` | Força do ar contrária ao movimento, em N |
| Coeficiente de sustentação | `lift_coefficient` | Número adimensional que, com a área e a velocidade, dá a carga aerodinâmica. Negativo quando empurra para baixo |
| Coeficiente de arrasto | `drag_coefficient` | Número adimensional que, com a área e a velocidade, dá o arrasto |
| Área de referência | `reference_area` | Área usada junto com os coeficientes, em m² |
| Divisão da carga | `front_downforce_share` | Parte da carga aerodinâmica que cai no eixo dianteiro |
| Pressão dinâmica | `dynamic_pressure` | Metade da densidade do ar vezes a velocidade ao quadrado, em Pa |
| Escoamento | `flow_field` | Velocidade e pressão do ar em volta do carro, resultado da CFD |
| CFD | `cfd` | Dinâmica dos fluidos computacional. Cálculo numérico do escoamento, pesado e fora do tempo real |
| Linha de corrente | `Streamline` | Curva que segue a direção do ar num instante, extraída do escoamento |
| Mapa de pressão | `pressure_map` | Pressão na superfície do carro, em Pa ou como coeficiente de pressão |
| Esteira | `wake` | Região de ar turbulento e lento atrás do carro |
| Ar sujo | `dirty_air` | Efeito da esteira de um carro sobre a aerodinâmica do carro que vem atrás, com perda de carga |
| Vácuo | `slipstream` | Redução de arrasto de quem anda na esteira de outro carro numa reta |
| Modelo de forças | `AeroForceModel` | Transforma os coeficientes da CFD na força a cada instante, pela velocidade |
| Demanda aerodinâmica | `AeroDemand` | Diagnóstico do atrito que o pneu precisaria ter em cada curva, e da potência de arrasto na reta, para o carro do projeto acompanhar uma volta real. Só relata, não aprova nem reprova o carro |

## Piloto virtual e treino, contexto `learning`
| Termo | No código | Definição |
|---|---|---|
| Piloto virtual | `VirtualDriver` | Rede neural que recebe observações e devolve comandos |
| Observação | `Observation` | O que o piloto virtual enxerga a cada passo, como velocidade e distância até as bordas |
| Aprendizado por imitação | `imitation` | Treino em que a rede copia os comandos da telemetria real |
| Neuroevolução | `neuroevolution` | Treino em que uma população de redes evolui por seleção e mutação |
| Aprendizado por reforço | `reinforcement` | Treino em que a rede melhora por tentativa e recompensa |
| Recompensa | `reward` | Número que diz ao treino o quanto um passo ou uma volta foi boa |
| Episódio | `Episode` | Uma tentativa completa no ambiente, do início até o fim da volta ou a saída da pista |
| Ambiente | `Environment` | Pista mais carro mais física no padrão Gymnasium, que o treino usa |
| Experimento | `Experiment` | Execução registrada com semente, versão do código, versão dos dados, hiperparâmetros e ambiente |
| Semente | `seed` | Número que fixa toda a aleatoriedade e torna a execução reproduzível |

## Dados reais, contexto `telemetry`
| Termo | No código | Definição |
|---|---|---|
| Telemetria | `Telemetry` | Série no tempo de velocidade, acelerador, freio, marcha, RPM e posição de um carro real. A posição só diz a distância na volta, não o traçado |
| Sessão | `Session` | Treino livre, classificação ou corrida de um fim de semana real |
| Volta de referência | `ReferenceLap` | Volta real fixa usada só para avaliar. Nunca entra no treino, e nenhuma volta real ajusta o carro |
| Manifesto de dados | `DataManifest` | Lista com origem, hash e data de cada dado baixado, que define a versão dos dados |
| Ligação ao real | `RealIdentity` | Vínculo interno entre um nome fictício e o piloto ou a equipe real que alimenta os dados. Não aparece na interface |

## Regulamento
| Termo | No código | Definição |
|---|---|---|
| Edição do regulamento | `regulation_edition` | Ano e versão do regulamento técnico ou esportivo da FIA de onde vem um número, citado com o artigo |

## Competição
| Termo | No código | Definição |
|---|---|---|
| Campeonato | `Championship` | O campeonato simulado, chamado Delta Rule Championship. Nome fictício, sem ligação com a Fórmula 1 |
| Modo de curva | `CORNER_MODE` | Posição das asas com mais incidência e mais carga aerodinâmica, definida pelo regulamento de 2026 |
| Modo de reta | `STRAIGHT_MODE` | Posição das asas com menos incidência e menos arrasto, usada nas retas |
