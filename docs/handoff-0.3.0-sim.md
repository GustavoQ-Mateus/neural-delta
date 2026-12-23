# Handoff 0.3.0, sim

Spec: `docs/specs/spec-v0.3.0.md`, aprovada e já na `main`
Branch: `feature/interlagos-sim`
Worktree: `.worktrees/interlagos-sim`
Relatório de fechamento: `docs/relatorio-0.3.0-sim.md`

## Antes de começar
Leia, nesta ordem: `AGENTS.md`, a spec, as ADRs 0001, 0010 e 0012, `docs/contratos/track-lap.schema.json`, `docs/contratos/data-manifest.schema.json` e `docs/produto/glossario.md`.

Este handoff completa a spec e não a substitui. Se os dois divergirem, ou se algo estiver ambíguo, pare e pergunte ao autor.

## Onde trabalhar
- Só dentro da worktree acima. Confira com `git rev-parse --show-toplevel` e `git branch --show-current` antes de editar.
- Pastas deste escopo: `sim/`, o `.gitignore` da raiz e `docs/seguranca/modelo-de-ameacas.md`. Não altere `web/`, `cfd/`, `infra/`, specs, ADRs, contratos nem `.claude/`. Achou algo errado neles, escreva no relatório.
- `COMPOSE_PROJECT_NAME` desta worktree: `nd-interlagos-sim`. Este escopo não abre porta.
- O `.env` não vai para a worktree. Passe `ND_DATA_DIR` e `ND_MLFLOW_TRACKING_URI` no comando, com uma pasta `data/` da própria worktree.
- Commits locais pequenos. Sem push, PR, merge ou tag até a orquestradora revisar.

## Ordem sugerida
1. `add_file` com temporada, evento e sessão, opcionais, e `.gitignore` com `web/public/track/`. Teste de arquivo rastreado cobrindo `data/` e `web/public/track/`.
2. `Track` no contexto `track`, com teste do círculo antes do código.
3. Cliente de download e leitura no contexto `telemetry`, com servidor falso nos testes.
4. Volta de referência: seleção, alinhamento, projeção na linha central e falhas.
5. `track export`, validado contra o contrato.
6. `aero demand`.
7. Modelo de ameaças e execução com dado real.

## Detalhes que a spec deixa em aberto
- Endereços do OpenF1: `https://api.openf1.org/v1/` com `laps`, `stints`, `weather`, `race_control`, `car_data` e `location`. Filtros por `session_key`, `driver_number` e intervalo de `date`. Consulte a documentação da versão atual antes de escrever.
- A posição vem em décimos de metro. O alinhamento encontrado na prévia foi rotação de cerca de 0,003 rad e translação de cerca de (361, 531) m. Use só para conferir, não como constante.
- O alinhamento com escala livre degenera para escala zero. Por isso a escala é fixa em 1. Teste vários ângulos iniciais.
- A linha central é anti-horária, e a coluna 3 do CSV é a largura à direita e a 4, à esquerda.
- Peça alguns segundos antes e depois da volta, para interpolar no começo e no fim. A distância zero é a posição no instante de início da volta.
- A direção de prova anula volta por mensagem de texto, com o número do carro e da volta. O horário de Brasília aparece no fim da mensagem.
- `aero demand` usa a curvatura da linha de curvatura mínima e lê os coeficientes de `web/public/aero/scene.json`. A massa supõe o mínimo do artigo C4.1. A massa dos pneus precisa de fonte pública. Sem fonte, relate como suposição.
- O número do carro fica no código de download. Ele não vai para o log, para o arquivo da web nem para o README.
- Código do contexto `telemetry` precisa entrar nos contratos do `import-linter` e no que mais listar os pacotes.

## Verificação
- Em `sim/`: `uv sync --locked`, `uv run ruff check .`, `uv run ruff format --check .`, `uv run pyright` e `uv run pytest`.
- Critérios deste escopo: CA-01 a CA-12 e CA-17. Os de dado real precisam da autorização do autor para baixar, e os números vão para o relatório.
- O relatório traz as linhas novas para `docs/referencias.md`, que a orquestradora consolida.

## Segunda entrega, voltas de comparação
Branch `feature/interlagos-voltas`, worktree `.worktrees/interlagos-voltas`, a partir da `main` com a primeira entrega. Relatório em `docs/relatorio-0.3.0-sim-voltas.md`. Mesmas pastas e mesma verificação.

- Critérios: CA-19, CA-20 e CA-24, com CA-01, CA-02, CA-03 e CA-12 repetidos para os arquivos novos.
- `data fetch interlagos-2026` baixa também os dados do carro e a posição da melhor volta não anulada dos outros sete carros mais rápidos. São 14 requisições a mais, no mesmo ritmo.
- Quem já tem os 8 arquivos da primeira entrega baixa só os novos.
- O alinhamento com a pista é o da volta de referência, porque o ajuste próprio de cada volta não mudou a mediana em mais de 0,11 m.
- As oito voltas usam as mesmas distâncias, para a comparação ser ponto a ponto.
- O tempo de cada ponto vem da velocidade medida, como no item 3 da spec, com o CA-24. A posição serve só para o alinhamento e o instante de partida.
- Amostra de posição que recua não recusa a volta de comparação. Ela é contada no log.
- Se uma volta de comparação for recusada, o `session.json` não é escrito, o log diz qual posição na ordem falhou e por quê, e o `lap.json` sai normalmente. Um `session.json` antigo não pode ficar ao lado de um `lap.json` novo.
- Maior falha entre amostras, medida na prévia: 1,18 s em uma das voltas, 1,04 s em outra e até 0,88 s nas outras seis.
- O número do carro continua só no código de download e no manifesto local.
- `track export` escreve os dois arquivos com o mesmo manifesto e o mesmo commit.
