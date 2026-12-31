# Handoff 0.4.1, sim, desenho do carro

Spec: `docs/specs/spec-v0.4.1.md`, aprovada e já na `main`
Branch: `feature/carro-redesenho`
Worktree: `.worktrees/carro-redesenho`
Relatório de fechamento: `docs/relatorio-0.4.1-sim-desenho.md`

## Antes de começar
Leia, nesta ordem: `AGENTS.md`, a spec, as ADRs 0006, 0007, 0008, 0013 e 0015 e `cfd/OUTPUT.md`.

Este handoff completa a spec e não a substitui. Se os dois divergirem, ou se algo estiver ambíguo, pare e pergunte ao autor.

## Onde trabalhar
- Só dentro da worktree acima. Confira com `git rev-parse --show-toplevel` e `git branch --show-current` antes de editar.
- Pastas deste escopo: em `sim/`, só `geometry`, `cfd_results`, os testes deles e o mínimo na `cli`. Outra sessão está mexendo em `vehicle`, `driving`, `aero`, `track` e no `import-linter`. Não altere essas partes, nem `web/`, `cfd/`, `infra/`, specs, ADRs ou contratos.
- `COMPOSE_PROJECT_NAME` desta worktree: `nd-carro-redesenho`. Este escopo não abre porta.
- O `.env` não vai para a worktree. Passe `ND_DATA_DIR` e `ND_MLFLOW_TRACKING_URI` no comando, com uma pasta `data/` da própria worktree.
- Commits locais pequenos. Sem push, PR, merge ou tag até a orquestradora revisar.
- Nenhuma CFD roda nesta entrega, nem local nem na nuvem.

## Ordem sugerida
1. Carga por parte e por eixo, conferida com os três resultados existentes. CA-06.
2. Relatório de ajuste, separado do de convergência.
3. Regras que faltam no teste do regulamento, cada uma com um caso que reprova. CA-07.
4. Previsão por parte, com método e referência pública.
5. Desenho 2.0.0 nos dois modos.

Antes do passo 5, mostre ao autor a previsão e o que pretende mudar em cada parte. Se a previsão não chegar a 3,4 m², ele decide.

## Detalhes que a spec deixa em aberto
- Resultados existentes, só para leitura: `C:\Dev\Projetos\neural-delta\sim\data\container\cfd\1.0.2\<MODO>\<malha>\result.tar.gz`. A geometria correspondente está em `sim\data\container\geometry\1.0.2\`. Copie para a sua pasta `data/`. Nada disso entra no git.
- `Cp_car.raw` não diz a que parte cada ponto pertence, e traz o centro da face sem a área. A orquestradora obteve os números da spec dividindo os triângulos do STL e usando a pressão do ponto mais próximo. A diferença para o total foi de 0,03 m² nas duas `standard` e de 0,06 m² na `fine`.
- A pressão é a do fim da execução, e o total é a média da janela. Parte da diferença vem daí, e parte do atrito, que essa conta não inclui.
- `Cl(f)` e `Cl(r)` já incluem a transferência de carga causada pelo arrasto.
- Valores de conferência, nas iterações 1001 a 7000: curva `fine`, `Cl(f)` -0,324155 e `Cl(r)` 0,036780. Curva `standard`, -0,309650 e -0,021844. Reta `standard`, -0,154472 e -0,008996.
- `check_convergence` exige janela de 6000 iterações. O relatório de ajuste não pode afrouxar essa regra.
- O caminho do resultado passa a ser `results/<versão>/<modo>/<malha>-<iterações>/`, e `registration.py` acompanha. A entrega 1 faz a mesma mudança na nuvem.
- O PDF da Section C está em `C:\Dev\Projetos\neural-delta\data\regulamentos\`. Ele nunca entra no repositório. Confira cada artigo no PDF, porque o texto extraído embaralha a numeração das margens.
- `RS-FLOOR-REF` e `RS-FLOOR-STEP` não têm medida no texto público. Declare a região adotada e o motivo.
- A geometria precisa continuar com os cinco sólidos que a `cfd` espera: `body` e as quatro rodas.
- Rodas, entre-eixos e altura do carro não mudam.
- A versão 1.0.2 pode ser gerada de novo pelo commit que a criou. Não mantenha dois carros no código.

## TDD
Carga por parte, carga por eixo, relatório de ajuste e regras novas começam pelo teste. O relatório mostra a saída falhando antes e passando depois. O CI usa só dado sintético.

## Verificação
- Em `sim/`: `uv sync --locked`, `uv run ruff check .`, `uv run ruff format --check .`, `uv run pyright` e `uv run pytest`.
- Critérios desta entrega: CA-06 e CA-07, este para a 2.0.0. O CA-08 começa com o commit da previsão.
- Imagem do carro 2.0.0 nos dois modos no relatório, para o autor ver o desenho. O arquivo vai para `docs/midia/`, com até 10 MB.
- O relatório traz as linhas novas para `docs/referencias.md`, que a orquestradora consolida.
