# Handoff 0.4.0, sim

Spec: `docs/specs/spec-v0.4.0.md`, aprovada e já na `main`
Branch: `feature/carro-fisica`
Worktree: `.worktrees/carro-fisica`
Relatório de fechamento: `docs/relatorio-0.4.0-sim-fisica.md`

## Antes de começar
Leia, nesta ordem: `AGENTS.md`, a spec, as ADRs 0001, 0003, 0004, 0010, 0013 e 0015 e `docs/produto/glossario.md`.

Este handoff completa a spec e não a substitui. Se os dois divergirem, ou se algo estiver ambíguo, pare e pergunte ao autor.

## Onde trabalhar
- Só dentro da worktree acima. Confira com `git rev-parse --show-toplevel` e `git branch --show-current` antes de editar.
- Pastas deste escopo: `sim/`. Não altere `web/`, `cfd/`, `infra/`, specs, ADRs, contratos nem `.claude/`. Achou algo errado neles, escreva no relatório.
- `COMPOSE_PROJECT_NAME` desta worktree: `nd-carro-fisica`. Este escopo não abre porta.
- O `.env` não vai para a worktree. Passe `ND_DATA_DIR` e `ND_MLFLOW_TRACKING_URI` no comando, com uma pasta `data/` da própria worktree.
- Commits locais pequenos. Sem push, PR, merge ou tag até a orquestradora revisar.

## Primeira entrega, camadas 1 e 2
A camada 2 só começa com o CA-01 ao CA-04 passando. Reprovou, pare e leve ao autor.

1. Dependências da ADR 0015 no `import-linter`, com casos novos em `sim/tests/architecture/test_import_contracts.py`. O teste confere a contagem de contratos, que muda.
2. `TireModel`, com o círculo de aderência.
3. `CarParameters`, `CarState` e `Controls`, imutáveis e com as recusas da spec.
4. `PhysicsModel.step`: transferência de carga, potência, combustível e asas. CA-01 a CA-04.
5. Leitura e validação de `sim/parameters/car-1.0.0.json` na borda. Parte do CA-08.
6. Carga por eixo no `AeroForceModel`, sem mudar o resultado de quem já o usa. CA-05.
7. `TrackLookup` no contexto `track`.
8. `SpeedProfile` e a fração de uso elétrico. Resto do CA-08.
9. `LineFollower`. CA-06 e CA-07.

O CA-05 também serve ao redesenho do carro: a primeira execução paga de CFD espera esse teste. Ele precisa aceitar os coeficientes por eixo de qualquer carro, e não só os do provisório.

## Detalhes que a spec deixa em aberto
- O arquivo de parâmetros guarda CL·A e CD·A, em m². O `AeroForceModel` recebe coeficientes, com carga negativa, e a área de referência do projeto, de 1,365188 m².
- A densidade do ar vem do tempo da sessão, por `dry_air_density`. Ela é condição do dia, e não parâmetro do carro.
- A linha de curvatura mínima já é lida em `telemetry`, no `ReferenceLap`. A `cli` passa os pontos para `driving`, que não conhece `telemetry`.
- `Track.project` e `Track.width_at` recalculam as distâncias a cada chamada e levam cerca de 120 µs cada. O orçamento é de 50 µs por passo de 5 ms para tudo. A `TrackLookup` devolve o mesmo que elas, e um teste compara as duas em toda a pista, inclusive na linha de chegada.
- O passo de 5 ms é ponto de partida da prévia. O valor final sai do CA-06.
- Números simples do Python foram mais rápidos que vetores do NumPy no passo de um carro só.
- A curva do `Overtake` na prévia foi `7100 - 20 v`, em kW com `v` em km/h, limitada a 350 kW. Confira no artigo C5.2 antes de usar.
- As zonas de asa cruzam a linha de chegada, de 3800 a 290 m.

## TDD
Cada item da lista `Em TDD` da spec começa pelo teste. O relatório mostra a saída de cada teste falhando antes e passando depois.

Na revisão, a orquestradora pede a quebra proposital do círculo de aderência. O teste do CA-04 tem de reprovar, e a saída vai para o relatório.

## Verificação
- Em `sim/`: `uv sync --locked`, `uv run ruff check .`, `uv run ruff format --check .`, `uv run pyright` e `uv run pytest`.
- Critérios desta entrega: CA-01 a CA-08, CA-15 e CA-17. O CA-06 e a parte do CA-07 com a pista real rodam na máquina do autor, com a autorização dele.
- O relatório traz as linhas novas para `docs/referencias.md`, que a orquestradora consolida.

## Segunda entrega, camada 3
Branch `feature/carro-comparacao`, worktree `.worktrees/carro-comparacao`, a partir da `main` com a primeira entrega. `COMPOSE_PROJECT_NAME`: `nd-carro-comparacao`. Relatório em `docs/relatorio-0.4.0-sim-comparacao.md`. Mesmas pastas e mesma verificação.

- Critérios: CA-09 a CA-14 e CA-16, com CA-15 e CA-17 repetidos.
- **Nenhum parâmetro do carro muda nesta entrega.** Resultado fora da faixa é registrado como saiu e vai para o autor.
- `vehicle compare` mostra a faixa de cada critério, `pass`, `approximate` ou `fail`. Ele sai com 0 só se tudo estiver em `pass`, e com 6 nos outros casos, sempre com o resultado salvo.
- Carro aproximado leva esse rótulo na saída, no MLflow e no arquivo da volta.
- As curvas são classificadas pela média das voltas B a H. O erro é medido contra a volta de referência.
- Na prévia, a velocidade máxima ficou 4,8% acima da média das sete voltas, perto do limite de 5%. É um resultado possível, e não um defeito a corrigir.
- O relevo usa a altura das voltas B a H, já baixada pela 0.3.0. Ela só entra no perfil de velocidade.
- O benchmark mede a volta inteira, com a consulta à pista e o seguidor, e o relatório descreve a máquina.
- O número do carro continua só no código de download e no manifesto local.
