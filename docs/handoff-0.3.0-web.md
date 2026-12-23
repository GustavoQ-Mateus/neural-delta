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
- A pista é uma faixa neutra sobre a linha central, sem cor de velocidade. Nenhum texto ou legenda chama essa linha de traçado do piloto.
- O eixo Y do contrato aponta para cima, e o do SVG, para baixo.
- Trecho com `interpolated` verdadeiro tem aparência própria no gráfico, explicada na legenda.
- Velocidade em km/h na tela. O contrato traz m/s.
- A volta é identificada por pista, sessão, data, pneu e tempo. Uma frase diz que velocidade, marcha e pedais são medidos e que a fonte não informa combustível, modo de motor, vácuo nem posição lateral. Sem seção própria para isso. Nada de nome, equipe ou marca da Fórmula 1.
- Dependências novas: só as cinco da spec, com versão fixa e lockfile. Confira a API na documentação da versão antes de usar.
- Sem lupa.
- Divisas dos setores: com `session.json`, a distância em que o tempo medido completa cada setor. Sem ele, some o tempo de cada trecho pela velocidade e ajuste a soma ao tempo de volta.
- O protótipo aprovado é entregue pela orquestradora, fora do git, porque contém dado de terceiro. Use como referência de aparência e comportamento, não como código pronto: ele não tem testes, tradução nem estados de erro. A vista Rede do protótipo não entra nesta spec.
- `session.json` ainda não existe. Comece com dado sintético no contrato `docs/contratos/session-laps.schema.json` e confira se o manifesto dele é o mesmo do `lap.json`.
- O ponto do mapa muda por clique, teclado e controle deslizante. Passar o mouse não move o carro, para não brigar com a volta rodando.
- Posições aproximadas, em tabela na web com a fonte ao lado, medidas pela linha central a partir da chegada:
  - Zonas de aerodinâmica ativa: de 3800 m, passando pela chegada, até 290 m, e de 800 a 1300 m.
  - Ultrapassagem: detecção em 3320 m e ativação em 3480 m.
  - Curvas 1 a 15, no ponto de maior curvatura: 370, 460, 640, 1425, 1595, 2030, 2165, 2335, 2455, 2780, 3010, 3265, 3390, 3665 e 4045 m. A contagem de 15 é a da imprensa, e a posição é medida pela curvatura.
  - Nomes dos trechos, até a distância em metros: Reta dos Boxes 300, S do Senna 540, Curva do Sol 800, Reta Oposta 1340, Curva do Lago 1720, Ferradura 2250, Laranjinha 2400, Pinheirinho 2600, Bico de Pato 2860, Mergulho 3130, Junção 3340, Subida dos Boxes 3900 e Reta dos Boxes até o fim. Os nomes têm fonte em `docs/referencias.md`, e os limites são aproximados.
- `aero demand` numera os trechos de outro jeito. Não misture os dois números.
- Animação por quadro só no que se move. Os gráficos não são refeitos a cada quadro: o cursor é um elemento por cima.

## Verificação
- Em `web/`: `npm ci`, `npx eslint .`, `npx prettier --check .`, `npx tsc --noEmit`, `npx vitest run` e `npx next build`.
- Critérios deste escopo: CA-11 na parte do Vitest e CA-13 a CA-16, CA-18, CA-20 na parte do Vitest e CA-21 a CA-23. O relatório traz também os quadros por segundo com a volta rodando.
- Print que for para `docs/midia/` leva os créditos visíveis. O material segue a licença das fontes, e isso vai escrito no relatório para a orquestradora levar ao README.
