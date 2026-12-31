# Visão do produto

Status: Aprovada

## Em uma frase
O Neural Delta é um simulador de corrida de Fórmula 1 em que redes neurais pilotam carros com física real, aprendem o próprio traçado e, no fim, simulam a próxima corrida para prever o resultado.

**Núcleo:** uma rede neural pilota um carro com física real numa pista real e melhora sozinha.

## Problema
Previsão de corrida costuma vir de estatística sobre posição de largada, ritmo médio e histórico. Ela diz quem tende a ganhar, mas não explica por quê, e não responde perguntas como "e se esse piloto estivesse naquele carro" ou "qual estratégia de pneu ganha esta corrida".

O Neural Delta parte do lado oposto. Ele simula a corrida a partir da física do carro, do comportamento do pneu e do estilo de cada piloto, e confere o que simulou contra o que aconteceu de verdade. Cada afirmação do projeto vem com a métrica e o método que a produziram.

## Público
Qualquer pessoa curiosa sobre o tema: desenvolvedores, engenheiros, recrutadores e fãs de Fórmula 1. O projeto mostra engenharia de software, física e aprendizado de máquina no mesmo lugar. O tom do README e da interface é neutro e direto, sem mirar um perfil específico.

## Como o projeto evolui
A evolução é por marcos. Cada marco funciona sozinho e vira um post.

| Momento | Entrega |
|---|---|
| Spec 0.1.0 | Alicerce do repositório, sem funcionalidade de produto |
| Spec 0.2.0 | Simulação aerodinâmica em 3D no navegador, com o ar passando pelo carro, as forças calculadas e os conceitos apontados |
| Marco 1 | Um carro com física real aprende a volta rápida numa pista real e é comparado com a volta real |
| Marco 2 | Cada piloto virtual tem a própria rede e aprende por imitação o estilo do piloto real que o alimenta |
| Marco 3 | Corrida com os 22 carros do grid de 2026, largada, disputa roda a roda e pneus |
| Marco 4 | Estratégia de pneus, safety car e classificação simulada |
| Marco 5 | Previsão da próxima corrida por Monte Carlo, com placar de acertos depois da corrida real |

## MVP
O MVP é o **Marco 1**. Ele está pronto quando:
- um carro com massa, potência, aerodinâmica e pneu tirados de fonte pública, citada em `docs/referencias.md`, percorre os limites reais de uma pista;
- esse carro é o do próprio projeto, com os coeficientes calculados pela CFD da geometria dele;
- uma rede neural aprende a pilotar esse carro, primeiro por imitação da telemetria e depois melhorando sozinha, com liberdade para achar a própria linha;
- o tempo de volta, os setores e a velocidade simulados aparecem no mesmo gráfico que a volta real, com o erro medido, e o traçado simulado aparece ao lado da linha de curvatura mínima, calculada, porque o traçado real não é público;
- o experimento é reproduzível, com semente, versão do código, versão dos dados e hiperparâmetros registrados;
- a volta pode ser vista no navegador.

## Princípios
- **Física antes de efeito.** Modelo físico novo entra com o teste que compara o simulado com o dado medido. Visual que não vem de cálculo é marcado como ilustração.
- **A telemetria é o professor, não o trilho.** Ela ensina a rede no começo e confere o resultado, e a rede pode encontrar outro traçado. Nunca ajusta o carro, que vem de física e de fonte pública.
- **Simular, não copiar.** A diferença para a corrida real é medida e mostrada, nunca escondida por ajuste.
- **Reproduzível.** Toda execução registra semente, versão do código, versão dos dados, edição do regulamento e versão do modelo físico.
- **Dado real fica fora do repositório.** A telemetria do OpenF1 é baixada por script na máquina de quem roda.
- **Nomes fictícios.** Pilotos, equipes e campeonato têm nomes próprios do projeto, ligados por dentro ao dado real. Nada de logo, nome ou identidade visual da Fórmula 1, da FIA ou das equipes.

## Fora do escopo por enquanto
Ficam de fora do MVP e só voltam numa spec própria, se resolverem um problema real do projeto:
- marcos 2 a 5;
- replay de corrida antiga como se fosse ao vivo, com EventBridge, Step Functions, DynamoDB, WebSocket pela API Gateway e alertas pelo SNS;
- temporadas históricas em Parquet com dbt e Airflow;
- comentarista com LLM em LangGraph;
- treino distribuído com Ray. A CFD roda na AWS desde a 0.2.0, e o treino só sai da máquina local quando uma medição pedir, conforme a ADR 0009;
- simulador 2D em Pygame ou Arcade. A física e o treino rodam em Python sem tela, e a única interface é no navegador, em TypeScript com three.js.

## Nome do campeonato
O campeonato simulado se chama **Delta Rule Championship**, decisão do autor em 08/12. A regra delta é a regra clássica de aprendizado das redes neurais, que ajusta o peso pelo erro, e liga o nome do projeto ao aprendizado de máquina e ao "delta" dos gráficos de comparação de volta.

## Aviso
Projeto não oficial e sem fins comerciais, sem vínculo com a Fórmula 1, a FIA ou qualquer equipe.
