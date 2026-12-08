# ADR 0003, motor de física

Status: Aceita
Data: 2026-12-08

## Contexto
A rede precisa de física que reproduza a pilotagem real: círculo de aderência, frenagem no limite, trail braking, carga aerodinâmica que cresce com a velocidade e transferência de carga ao frear e acelerar. A física tem de ser validada contra a telemetria, conforme a seção 20 do `AGENTS.md`, e rápida o bastante para treino, conforme os requisitos não funcionais. O carro anda no plano da pista. Pulo, capotamento e contato entre corpos não fazem parte do Marco 1.

## Decisão
Motor de física próprio, em Python com NumPy, começando pelo modelo mais simples que reproduz os efeitos acima:
- modelo de bicicleta dinâmico no plano, com posição, orientação, velocidades longitudinal e lateral e velocidade de giro;
- transferência longitudinal de carga entre os eixos;
- pneu pela fórmula de Pacejka simplificada, com escorregamento combinado limitado pelo círculo de aderência;
- carga aerodinâmica e arrasto pelo modelo de forças da ADR 0006, nos modos de curva e de reta;
- massa, potência e distribuição de peso tirados do regulamento, conforme a ADR 0008.

Cada versão do modelo físico tem número próprio, registrado em todo experimento. Modelo novo entra com o teste que compara o simulado com o dado medido.

O modelo de quatro rodas, com transferência lateral de carga, só entra se a validação do Marco 1 mostrar que o modelo de bicicleta não atinge a meta de erro do tempo de volta. A troca vira ADR nova.

## Alternativas descartadas
- **PyBullet, MuJoCo ou Project Chrono.** São motores de corpos rígidos em 3D. O modelo de pneu deles não é o que a pilotagem de corrida precisa, a validação contra telemetria fica escondida dentro da biblioteca e o custo por passo é maior que o necessário para um carro no plano.
- **Modelo cinemático de ponto de massa.** Mais rápido, mas não tem escorregamento, logo não tem trail braking nem círculo de aderência de verdade.

## Consequências
- A física é pequena, legível e testável por propriedade, com Hypothesis.
- O projeto assume a responsabilidade de validar cada efeito, o que é justamente o que os posts mostram.
- Se o desempenho em Python não atingir a meta, a otimização segue a seção 18, com benchmark antes e depois.

## Referências
- Hans B. Pacejka, Tire and Vehicle Dynamics, 3ª edição, Butterworth-Heinemann, 2012.
- Rajesh Rajamani, Vehicle Dynamics and Control, 2ª edição, Springer, 2012, capítulo do modelo de bicicleta dinâmico.
- Hypothesis, https://hypothesis.readthedocs.io/
