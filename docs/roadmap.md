# Roadmap

Status: Draft da revisão de 2026-12-31, sobre a versão aprovada em 2026-12-29
Revisado em: 2026-12-31, depois do fechamento da spec 0.3.0

**Núcleo:** uma rede neural pilota um carro com física real numa pista real e melhora sozinha.
**O que do núcleo já funciona:** peças soltas. A 0.2.0 calcula as forças do ar no carro do projeto, e a 0.3.0 monta Interlagos e as voltas reais. Física, controle e rede ainda não existem e nunca rodaram juntos.

**Base primeiro, tela depois.** As specs 0.4.0 a 0.6.0 cuidam da física e do aprendizado, e o visual fica para a 0.7.0. Cada spec só começa quando a anterior foi entregue, menos o redesenho do carro, que corre em paralelo. O post principal do Marco 1 sai na 0.7.0 e conta juntas as specs de 0.3.0 a 0.7.0. Além dele, saem mini posts de tecnologia ao longo das specs.

## Entregues
| Spec | Entrega | O que do núcleo faz funcionar | Classificação |
|---|---|---|---|
| 0.1.0 | Alicerce, com a estrutura da ADR 0001, CI, registro de experimentos e manifesto de dados | Base para todas | Interno |
| 0.2.0, com a 0.2.1 | Carro próprio dentro do regulamento de 2026, CFD no OpenFOAM na AWS, modelo de forças e cena 3D no navegador | Forças do ar | Post, idealização |
| 0.3.0 | Interlagos com as bordas reais, volta de referência, comparação entre oito carros e diagnóstico da carga | Pista e voltas reais | Agrupa com a 0.7.0 |

## Até o núcleo funcionar inteiro
| Spec | Entrega | O que do núcleo faz funcionar | Maior dúvida | Pronta quando | Classificação |
|---|---|---|---|---|---|
| 0.4.0, o carro anda | Modelo físico versão 1, conforme a ADR 0003, com o carro provisório de fonte pública da ADR 0013. Um controle clássico, sem rede, dá a volta na linha de curvatura mínima. Efeito do relevo e benchmark. Sem tela nova | Física, pista e controle juntos | Um carro sem ajuste pela telemetria anda parecido com o real? | A volta fecha e os erros ficam nas faixas da spec | Agrupa com a 0.7.0 |
| Redesenho do carro, em paralelo, com o número dado quando a spec for escrita | Conta de carga por parte, geometria nova e CFD sob demanda, com os limites da ADR 0014 | O carro do projeto no lugar do provisório | Cinco ajustes bastam para o assoalho e a asa traseira chegarem à meta? | A prova roda e o carro tem os próprios coeficientes, na meta ou com o número real | A definir |
| 0.5.0, aprende por imitação | Ambiente Gymnasium, observação, ação e recompensa, e a primeira rede, a mais simples que serve, que aprende a completar a volta copiando a velocidade e os pedais da telemetria. Começa com o carro provisório. Sem tela nova | A rede pilota | A rede aprende com pedais de um carro diferente do simulado? | A rede completa a volta sem sair da pista | Agrupa com a 0.7.0 |
| 0.6.0, volta rápida, Marco 1 | O piloto melhora sozinho, por neuroevolução ou reforço, decidido na spec, e treina de novo com o carro próprio. Tempo, setores e velocidade ao lado da volta real, e traçado ao lado da linha calculada. A volta simulada aparece na página da pista que já existe, sem redesenho | O núcleo inteiro | A rede melhora além do que imitou? | A meta de pilotagem dos requisitos não funcionais passa com o carro próprio | Agrupa com a 0.7.0 |

## Dúvidas que podem mudar a ordem
| Dúvida | Teste que responde | Resultado | O que depende dela |
|---|---|---|---|
| O carro de fonte pública anda parecido com o real? | CA-09 a CA-11 da 0.4.0 | Sem resposta ainda. A prévia indica a faixa aproximada | 0.5.0 e 0.6.0 |
| A física roda 100 vezes mais rápido que o tempo real? | CA-14 da 0.4.0 | Sem resposta ainda. Com a consulta à pista atual, a estimativa é de 20 vezes | Treino da 0.5.0 e da 0.6.0 |
| 2000 iterações de CFD servem para comparar desenhos? | Média das três execuções da 0.2.1 | Passou, com diferença de até 0,012 m² em CL·A na geometria atual | Custo do redesenho |
| O redesenho chega a 3,4 m² com 40 a 50% na frente? | Prova final do redesenho | Sem resposta ainda. Hoje são 0,39 m² | Fechamento do Marco 1 |
| A retomada da CFD funciona na AWS? | Interrupção proposital num ajuste curto do redesenho, se couber no teto | Nunca testada lá | Custo do redesenho |

## Depois do núcleo
| Spec | Entrega | Classificação |
|---|---|---|
| 0.7.0, visual do Marco 1 | Redesenho da interface, que é provisória desde a 0.3.0. Vista própria da rede com o fluxo das entradas, dos neurônios e das decisões, em uma cor só e com linhas retas. O que a rede enxerga no mapa, as linhas de tipo de curva e a tela com o carro 3D na pista. Tudo gravado da simulação, no começo e no fim do treino | Post, Marco 1 |
| 0.8.0, energia elétrica | Bateria, recarga e estratégia de uso, com os limites do regulamento, no lugar da fração de uso constante da 0.4.0. Muda a versão do modelo físico e pede novo treino da rede | A definir |

## O que a fonte não mede e o projeto simula
A telemetria pública não informa combustível, modo de motor, vácuo nem posição lateral. O regulamento também não diz os valores usados na volta real, mas dá os limites. O projeto simula esses efeitos no próprio carro, e nenhum valor simulado é mostrado como se fosse medido.

| Efeito | Entra em | Base no regulamento de 2026 |
|---|---|---|
| Massa e consumo de combustível | 0.4.0 | Section C, C4.1, massa mínima, e C5.2, fluxo de energia do combustível de até 3000 MJ/h |
| Potência elétrica por velocidade | 0.4.0, com uma fração de uso constante e declarada | Section C, C5.2, até 350 kW no ERS-K, com queda conforme a velocidade |
| Bateria, recarga e modo de motor | 0.8.0 | Section C, C5.2, variação de até 4 MJ na carga da bateria e recarga de até 8,5 MJ por volta, com exceções |
| Potência no modo de ultrapassagem, `Overtake` | 0.4.0 na volta sozinho, Marco 3 na disputa | Section C, C5.2, curva de potência própria. Section B, B7.2, liberado o tempo todo em treino e classificação, e na corrida só para quem está perto do carro da frente |
| Asas em modo de reta e de curva | 0.4.0 | Section B, B7.1, só nas zonas de ativação de cada circuito |
| Posição lateral | 0.4.0 | Não vem do regulamento. Sai do modelo físico da ADR 0003 |
| Setores de velocidade e tipos de curva | 0.4.0 no cálculo e 0.7.0 no mapa | Não vêm do regulamento. Curva lenta, média e rápida e reta, classificadas pela velocidade medida. No mapa, linhas finas ao lado da pista, como as dos setores da 0.3.0, que também marcam as zonas das asas e as linhas do `Overtake` quando houver fonte |
| Vácuo e ar sujo | Marco 3 | Não vêm do regulamento. Precisam de dois carros, então não existem numa volta sozinho |

O regulamento manda a FIA informar às equipes, para cada circuito, as zonas de ativação das asas, as linhas de detecção e de ativação do `Overtake` e os ajustes de potência. O texto não traz esses valores para Interlagos. A imprensa descreve duas zonas de ativação, da saída da curva 14 até a chegada da curva 1 e na Reta Oposta, com detecção do `Overtake` na saída da curva 12 e ativação depois da 13, sem dar os metros. A 0.3.0 marca esses lugares como aproximados, e a 0.4.0 usa as mesmas posições como suposição escrita.

## Riscos conhecidos para as próximas specs
- **Carro provisório.** Ele junta valores de um carro anterior a 2026 com reduções anunciadas. A telemetria não separa a carga do atrito do pneu, nem o arrasto da potência elétrica, e só uma curva média e uma rápida de Interlagos medem a carga.
- **Pouca tentativa no redesenho.** Faltam cerca de 9 vezes de carga, com 5 ajustes e teto de US$ 25. O carro próprio pode ficar abaixo da meta e bem mais lento que o real, e a ADR 0013 diz o que acontece.
- **Treino com carro que vai mudar.** A rede começa com o carro provisório e treina de novo com o próprio. A 0.5.0 só começa se a 0.4.0 ficar dentro das faixas da spec, e todo resultado com carro aproximado diz isso.
- **Carro desenhado diferente do simulado.** Até o carro próprio ficar pronto, o carro da cena 3D e o da corrida não são o mesmo. README e cena dizem isso.
- **Pista plana.** A posição pública varia cerca de 43 m na vertical em Interlagos, e a ADR 0003 usa pista plana. A 0.4.0 mede o quanto isso pesa na velocidade.
- **Limites da telemetria, na 0.5.0.** Não há esterçamento medido, o freio é só ligado ou desligado e a posição não mostra o traçado, conforme a ADR 0012. A volta de referência é o conjunto de avaliação e fica fora do treino, que imita outras voltas.
- **Interface da 0.3.0 é provisória.** O autor aprovou a página da pista em 2026-12-23 só como protótipo, porque ela parece um painel de monitoramento. Antes de desenhar a 0.7.0, a orquestradora pergunta ao autor como a tela deve ser. O redesenho também resolve o que ficou aberto: a faixa de trecho interpolado tem contraste de 1,31:1 no claro e 1,35:1 no escuro, abaixo dos 3:1 da WCAG 1.4.11, o texto de notas passa de 15 linhas no celular, e nada indica que o mapa e as linhas da tabela são clicáveis. A lista completa está em `docs/relatorio-0.3.0-web.md`.
- **Nova sessão de telemetria.** Uma amostra de posição que salta para a frente desloca o instante de partida da volta de comparação sem recusar a volta. As oito voltas da 0.3.0 foram conferidas e não têm o problema. A spec que trouxer outra sessão define uma regra de recusa, a partir da proposta em `docs/relatorio-0.3.0-sim-voltas.md`.
- **Máquina do autor.** Trocada em dezembro de 2026 por um Intel Core i9-14900HX, com 24 núcleos, 32 GB de RAM e RTX 4060 de 8 GB. O treino continua começando nela, conforme a ADR 0009, e o benchmark da 0.4.0 diz se ela basta.
- **Correção da CFD.** As specs 0.2.0 e 0.2.1 foram entregues com quatro critérios aceitos pelo autor sem passar. A próxima spec que rodar CFD resolve cada um, com execução nova:
  - **CA-05, convergência.** A `standard` do modo de curva reprovou só na estacionariedade do Cl, com as metades da janela diferindo 0,0119 contra o limite de 0,0078. Rever o teste de estacionariedade e o número de iterações a partir desses dados.
  - **CA-06, dependência de malha.** Entre a `standard` e a `fine` da curva, o Cd mudou 3,83% e passou, e o Cl mudou o equivalente a 5,95% do Cd, contra 5%. Rever a malha e, se preciso, o critério com uma terceira malha.
  - **CA-10, reta contra curva.** Os números passam com folga (arrasto 0,0103 contra o limite de 0,0018 e carga 0,168 contra 0,0059), mas o comando reprova porque a `standard` da curva não passou no CA-05. Passa junto com o CA-05.
  - **CA-07, retomada depois de interrupção.** Não testado na AWS, por decisão do autor. A retomada a partir do checkpoint só foi provada localmente e com host falso. Testar num ajuste curto do redesenho, se couber no teto da ADR 0014.
  - **A cena da 0.2.0 usa malhas diferentes por modo**, a curva da `fine` e a reta da `standard`, porque a `standard` da curva não convergiu. A cena nova usa a mesma malha nos dois modos.

## Depois do Marco 1, ainda sem ordem
- **Termodinâmica de pista, pneu e freio.** Temperatura da pista e do ar, calor da frenagem nos discos, aquecimento e resfriamento do pneu, janela de operação de cada composto e desgaste. A origem dos números é decidida na spec, porque a ADR 0013 não deixa ajustar o carro pela telemetria.
- **Marcos 2 a 5**, conforme a visão. Até o Marco 1 há uma rede só. No Marco 2 cada piloto virtual passa a ter a própria, e a vista da rede ganha a escolha de qual piloto acompanhar. No Marco 3 as redes correm juntas, na mesma pista, e cada uma passa a perceber também os carros em volta. As regras de corrida vêm da Section B [Sporting] 2026 Issue 09.
- **Regulamento de 2027.** Spec própria com ADR que substitui a 0008, listando o que muda e refazendo a validação com a telemetria de 2027.
- **Ar sujo e vácuo**, no Marco 3, com CFD de dois carros.
- **Visual da cena aerodinâmica.** Pressão em escala de cor contínua e perceptualmente uniforme em toda a superfície, linhas de corrente contínuas coloridas pela velocidade do ar, linhas semeadas nas rodas e nas pontas das asas para mostrar os vórtices, e acabamento visual do carro que não altere a geometria da CFD. Tudo vindo do resultado calculado, dentro do teto de tamanho da cena, com um sinal além da cor para acessibilidade. Para posts e README, renders estáticos e vídeo feitos com o ParaView a partir do mesmo resultado. Os ajustes de interface que o autor listar entram aqui.
- **Linhas de corrente nas rodas traseiras.** No modo de curva, uma linha termina em cada roda traseira, entrando poucos milímetros nela, já no resultado bruto da CFD. A próxima spec que mexer na cena acha a causa e corrige ou explica na tela.
- **Teste do FastF1.** A partir de março de 2027, com a assinatura F1TV do autor, comparando a mesma volta com a do OpenF1, conforme a ADR 0012.
- **Modelo substituto da CFD.** Uma rede neural treinada com os resultados da CFD do projeto, que prevê os coeficientes de uma geometria nova em segundos, sem rodar a CFD de novo. Entra com spec própria, com o erro medido contra a CFD num conjunto de avaliação fixo e com as referências públicas do método.

## Cobertura prevista
Marco em que cada tecnologia está prevista para entrar. É previsão, não compromisso: cada item só entra pela spec que o usar, com o problema que ele resolve naquele momento, e a lista de fora do escopo da `docs/produto/visao.md` continua valendo até lá. Item que mexe numa decisão aceita entra com a ADR que a substitui.

| Item | Entra em | Condição |
|---|---|---|
| Camadas bronze, prata e ouro com DuckDB e Polars | Quando uma spec consultar muitas sessões de uma vez, como na comparação do desgaste de pneu | Spec própria. Avaliado na 0.3.0 e adiado, com cerca de 2 MB de dados |
| ONNX para rodar o piloto virtual no navegador | Marco 1, spec 0.6.0 | Spec própria, conforme a ADR 0004 |
| Ray | Marco 3 | Medição que mostre a máquina local insuficiente, conforme a ADR 0009 |
| Comentarista com LangGraph | Depois do Marco 3 | Spec própria |
| ClickHouse com as temporadas históricas | Marco 5 | Spec própria com ADR |
| dbt e Airflow para o histórico | Marco 5 | Spec própria com ADR |
| Serverless na AWS para a previsão | Marco 5 | ADR que substitui a parte da ADR 0001 sobre não haver servidor |

Ficam fora, sem marco previsto: Go, porque o projeto segue com Python e TypeScript, conforme a ADR 0002. SBOM, assinatura de imagem, OWASP ZAP e testes de mutação entram com a parte que os usa.

## Metadados, em todas as specs
Cada dado, experimento e simulação guarda a origem, a edição do regulamento, a temporada, a corrida, a versão do modelo físico, a versão da geometria e a semente, conforme a ADR 0010. A base entra na 0.1.0 e cada spec acrescenta os campos que passar a usar.

## Revisões
| Data | Spec fechada | O que mudou na ordem | Motivo |
|---|---|---|---|
| 2026-12-29 | 0.3.0 | Física e rede antes do visual, que foi para a 0.7.0, e energia elétrica na 0.8.0 | Decisão do autor, para fazer a base primeiro |
| 2026-12-31 | Nenhuma | Redesenho do carro em paralelo e obrigatório para o Marco 1. A telemetria deixa de ajustar o carro. A 0.5.0 pode começar com carro aproximado | Decisão do autor, para simular em vez de copiar a corrida real |
