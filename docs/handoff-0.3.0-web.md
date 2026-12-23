# Handoff 0.3.0, web

Spec: `docs/specs/spec-v0.3.0.md`, aprovada e já na `main`
Branch: `feature/interlagos-web`
Worktree: `.worktrees/interlagos-web`
Relatório de fechamento: `docs/relatorio-0.3.0-web.md`

## Antes de começar
Leia, nesta ordem: `AGENTS.md`, a seção de skills de design do `CLAUDE.md`, a spec, as ADRs 0005 e 0012 e `docs/contratos/track-lap.schema.json`.

Este handoff completa a spec e não a substitui. Se os dois divergirem, ou se algo estiver ambíguo, pare e pergunte ao autor.

## Onde trabalhar
- Só dentro da worktree acima. Confira com `git rev-parse --show-toplevel` e `git branch --show-current` antes de editar.
- Pastas deste escopo: `web/` e prints em `docs/midia/`. Não altere `sim/`, `.gitignore` da raiz, specs, ADRs, contratos nem `.claude/`. Achou algo errado neles, escreva no relatório.
- Porta do servidor de desenvolvimento: 3010. `COMPOSE_PROJECT_NAME`: `nd-interlagos-web`.
- Commits locais pequenos. Sem push, PR, merge ou tag até a orquestradora revisar.

## Ordem sugerida
1. Cópia do contrato, tipos, validação e carga em `web/src/track/data/`, no mesmo formato de `web/src/aero/data/`, com o teste que compara a cópia com o original.
2. Volta e pista sintéticas para os testes, geradas por código e com forma que não imite Interlagos.
3. Desenho da tela com as skills, na ordem do `CLAUDE.md`. Registre no relatório qual skill guiou cada decisão.
4. Mapa em SVG, gráfico e ligação entre os dois, com mouse, toque e teclado.
5. Estados de carregando, dado ausente, erro e sucesso, e link na página inicial.
6. Textos em português e inglês.
7. Com o arquivo real da `sim`, os prints do CA-13.

## Detalhes que a spec deixa em aberto
- O arquivo fica em `web/public/track/lap.json` e está fora do git. Até a mudança do `.gitignore` da `sim` chegar pela `main`, não faça `git add` dessa pasta.
- Arquivo ausente, com 404, não é erro: mostra o que é a página e os comandos `neural-delta data fetch interlagos-2026` e `neural-delta track export`. Arquivo inválido ou rede fora é erro.
- A cor vai na linha central, pela distância de cada amostra. Nenhum texto ou legenda chama essa linha de traçado do piloto.
- O eixo Y do contrato aponta para cima, e o do SVG, para baixo.
- Trecho com `interpolated` verdadeiro tem aparência própria no gráfico, explicada na legenda.
- Velocidade em km/h na tela. O contrato traz m/s.
- A volta é identificada por pista, sessão, data, pneu e tempo. Uma frase diz que velocidade, marcha e pedais são medidos e que a fonte não informa combustível, modo de motor, vácuo nem posição lateral. Sem seção própria para isso. Nada de nome, equipe ou marca da Fórmula 1.
- Dependências novas: só as quatro da spec, com versão fixa e lockfile. Confira a API na documentação da versão antes de usar.
- Cor da velocidade em escala de calor, verde na mais lenta e vermelho na mais rápida, com contorno que separe o amarelo do fundo claro e os valores em km/h no mapa. A linha calculada usa uma cor fora dessa escala.
- Sem lupa.
- Divisas dos setores: some o tempo de cada trecho pela velocidade, ajuste a soma ao tempo de volta e ache a distância em que cada tempo de setor se completa. As linhas dos setores são neutras, fora da escala de velocidade.

## Verificação
- Em `web/`: `npm ci`, `npx eslint .`, `npx prettier --check .`, `npx tsc --noEmit`, `npx vitest run` e `npx next build`.
- Critérios deste escopo: CA-11 na parte do Vitest e CA-13 a CA-16 e CA-18.
- Print que for para `docs/midia/` leva os créditos visíveis. O material segue a licença das fontes, e isso vai escrito no relatório para a orquestradora levar ao README.
