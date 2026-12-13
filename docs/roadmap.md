# Roadmap

Status: Aprovada

Specs da 0.1.0 até o Marco 1. Cada spec só começa depois que a anterior foi entregue, e o escopo de cada uma é fechado quando ela é escrita. A classificação de divulgação segue a seção 2 do `AGENTS.md`, e os posts seguem a regra do projeto grande, com um post principal por marco.

| Spec | Nome | Entrega | Classificação |
|---|---|---|---|
| 0.1.0 | Alicerce | Estrutura conforme a ADR 0001, ambiente com um comando, configuração validada, logs estruturados, lint, tipos e testes, teste de arquitetura, CI de Python e TypeScript, CodeQL, registro de experimentos e manifesto de dados | Interno |
| 0.2.0 | Simulação aerodinâmica | Carro próprio dentro do regulamento de 2026, CFD no OpenFOAM na AWS nos modos de curva e de reta, modelo de forças e cena 3D no navegador com o ar, as forças e os conceitos | Post, idealização |
| 0.3.0 | Interlagos real | Script que baixa as bordas da pista do racetrack-database e a telemetria do GP de 2026 pelo FastF1, com manifesto. Pista no contexto `track`, volta real de referência e o traçado real desenhado sobre a pista | Agrupa com a 0.4.0 |
| 0.4.0 | O carro anda | Modelo físico versão 1, conforme a ADR 0003, com massa e potência do regulamento e o modelo de forças da 0.2.0. Validação seguindo o traçado e os comandos da volta real, comparando a velocidade simulada com a medida | Agrupa, bastidor com o gráfico de velocidade |
| 0.5.0 | Aprende por imitação | Ambiente Gymnasium, observação, ação e recompensa, e um piloto virtual que aprende a completar a volta copiando a telemetria | Agrupa com a 0.6.0 |
| 0.6.0 | Volta rápida, Marco 1 | O piloto melhora sozinho, por neuroevolução ou reforço, decidido na spec. Traçado e tempo comparados com a volta real no mesmo gráfico, meta de erro dos requisitos não funcionais e a volta vista no navegador | Post, Marco 1 |

## Riscos conhecidos para as próximas specs
- **Validação física da aerodinâmica, na 0.4.0.** A CFD da 0.2.0 dá, no modo de curva, Cd 0,741 e Cl -0,287, ou seja, cerca de 0,39 N de carga para cada N de arrasto, bem abaixo de um carro de fórmula real. A 0.4.0 testa os coeficientes contra a telemetria: a velocidade máxima nas retas mede o arrasto, e a velocidade nas curvas mede a carga. A spec traz critério de aceite para as duas comparações, separadas, e o resultado é registrado mesmo se reprovar. Se o carro ficar lento nas curvas, a decisão entre melhorar a geometria, com nova CFD, ou calibrar os coeficientes pela telemetria vem numa ADR, e o README diz qual foi feita.
- **Correção da CFD.** As specs 0.2.0 e 0.2.1 foram entregues com quatro critérios aceitos pelo autor sem passar. A próxima spec que rodar CFD resolve cada um, com execução nova:
  - **CA-05, convergência.** A `standard` do modo de curva reprovou só na estacionariedade do Cl, com as metades da janela diferindo 0,0119 contra o limite de 0,0078. Rever o teste de estacionariedade e o número de iterações a partir desses dados.
  - **CA-06, dependência de malha.** Entre a `standard` e a `fine` da curva, o Cd mudou 3,83% e passou, e o Cl mudou o equivalente a 5,95% do Cd, contra 5%. Rever a malha e, se preciso, o critério com uma terceira malha.
  - **CA-10, reta contra curva.** Os números passam com folga (arrasto 0,0103 contra o limite de 0,0018 e carga 0,168 contra 0,0059), mas o comando reprova porque a `standard` da curva não passou no CA-05. Passa junto com o CA-05.
  - **CA-07, retomada depois de interrupção.** Não testado na AWS, por decisão do autor. A retomada a partir do checkpoint só foi provada localmente e com host falso. Testar na próxima execução paga.
  - **A cena da 0.2.0 usa malhas diferentes por modo**, a curva da `fine` e a reta da `standard`, porque a `standard` da curva não convergiu. A cena nova usa a mesma malha nos dois modos.

## Depois do Marco 1, ainda sem ordem
- **Termodinâmica de pista e pneu.** Temperatura da pista e do ar, aquecimento e resfriamento do pneu, janela de operação de cada composto e desgaste calibrado pela queda real do tempo de volta.
- **Marcos 2 a 5**, conforme a visão. As regras de corrida vêm da Section B [Sporting] 2026 Issue 09.
- **Regulamento de 2027.** Spec própria com ADR que substitui a 0008, listando o que muda e refazendo a validação com a telemetria de 2027.
- **Ar sujo e vácuo**, se a corrida precisar, com CFD de dois carros.
- **Visual da cena aerodinâmica.** Pressão em escala de cor contínua e perceptualmente uniforme em toda a superfície, linhas de corrente contínuas coloridas pela velocidade do ar, linhas semeadas nas rodas e nas pontas das asas para mostrar os vórtices, e acabamento visual do carro que não altere a geometria da CFD. Tudo vindo do resultado calculado, dentro do teto de tamanho da cena, com um sinal além da cor para acessibilidade. Para posts e README, renders estáticos e vídeo feitos com o ParaView a partir do mesmo resultado. Os ajustes de interface que o autor listar entram aqui.
- **Modelo substituto da CFD.** Uma rede neural treinada com os resultados da CFD do projeto, que prevê os coeficientes de uma geometria nova em segundos, sem rodar a CFD de novo. Entra com spec própria, com o erro medido contra a CFD num conjunto de avaliação fixo e com as referências públicas do método.

## Cobertura prevista
Marco em que cada tecnologia está prevista para entrar. É previsão, não compromisso: cada item só entra pela spec que o usar, com o problema que ele resolve naquele momento, e a lista de fora do escopo da `docs/produto/visao.md` continua valendo até lá. Item que mexe numa decisão aceita entra com a ADR que a substitui.

| Item | Entra em | Condição |
|---|---|---|
| Camadas bronze, prata e ouro com DuckDB e Polars | Spec 0.3.0, com os primeiros dados reais | Spec própria |
| ONNX para rodar o piloto virtual no navegador | Marco 1, spec 0.6.0 | Spec própria, conforme a ADR 0004 |
| Ray | Marco 3 | Medição que mostre a máquina local insuficiente, conforme a ADR 0009 |
| Comentarista com LangGraph | Depois do Marco 3 | Spec própria |
| ClickHouse com as temporadas históricas | Marco 5 | Spec própria com ADR |
| dbt e Airflow para o histórico | Marco 5 | Spec própria com ADR |
| Serverless na AWS para a previsão | Marco 5 | ADR que substitui a parte da ADR 0001 sobre não haver servidor |

Ficam fora, sem marco previsto: Go, porque o projeto segue com Python e TypeScript, conforme a ADR 0002. SBOM, assinatura de imagem, OWASP ZAP e testes de mutação entram com a parte que os usa.

## Metadados, em todas as specs
Cada dado, experimento e simulação guarda a origem, a edição do regulamento, a temporada, a corrida, a versão do modelo físico, a versão da geometria e a semente, conforme a ADR 0010. A base entra na 0.1.0 e cada spec acrescenta os campos que passar a usar.
