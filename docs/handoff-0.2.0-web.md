# Handoff, web, spec 0.2.0

Status: Pronto para implementar
Spec: `docs/specs/spec-v0.2.0.md`, aprovada
Sessão: implementadora do projeto TypeScript em `web/`
Relatório de fechamento: `docs/relatorio-0.2.0-web.md`

## Antes de começar
Leia, nesta ordem: `AGENTS.md`, `CLAUDE.md` com a tabela de skills de design, a spec 0.2.0 com a seção "Decisões da aprovação", as ADRs 0005 e 0006, `docs/produto/glossario.md`, `docs/arquitetura/requisitos-nao-funcionais.md` e `docs/contratos/aero-scene.schema.json`. Este handoff não substitui a spec. Se os dois divergirem, vale a spec, e você para e avisa a orquestradora.

## Onde trabalhar
- Worktree `G:\Dev\Projetos\neural-delta-web`, na branch `feature/simulacao-aerodinamica-web`, criada a partir de `feature/simulacao-aerodinamica`.
- Você só cria e altera arquivos dentro de `web/`, mais o relatório e os prints em `docs/midia/`.
- Não toque em `sim/`, `cfd/`, `infra/`, `.github/`, `docs/referencias.md`, contratos, README, vitrine, specs nem ADRs.
- `web/public/aero/` recebe a cena real gerada pela orquestradora depois da CFD. Você não grava dados reais lá.
- `git add` só com os caminhos do seu escopo. Não faça push nem PR.
- O hook `Stop` não enxerga o worktree se a sessão nascer na pasta principal. Rode a verificação abaixo você mesmo.

## Escopo
1. **Página da cena** em `/[locale]/aero/`, com link a partir da página inicial. Exportação estática mantida.
2. **Leitura da cena** num módulo de dados fora do JSX: carrega `scene.json` e os glb, valida contra o contrato e trata os estados de carregando, erro e sucesso. Cena ausente ou inválida mostra erro claro, nunca tela vazia. Tipos do TypeScript derivados do schema do contrato, gerados se a ferramenta couber nas dependências permitidas, ou escritos à mão com um teste que os confronta com o schema.
3. **Cena 3D** com `@react-three/fiber` 9 sobre o `three`, sem `@react-three/drei`:
   - o carro em cor neutra, sem pintura de equipe, com o mapa de pressão do atributo `_PRESSURE_COEFFICIENT` do glb. Confirme como o `GLTFLoader` da versão em uso nomeia atributo próprio;
   - linhas de corrente animadas, coloridas pela razão de velocidade, com escala de cor legível nos dois temas e uma legenda com números. Cor nunca é o único sinal;
   - esteira a partir do plano do contrato;
   - setas de carga aerodinâmica e de arrasto com os valores em N, interpolados do `force_curve` na velocidade escolhida. A web não calcula força;
   - controle de velocidade em km/h e de modo, curva ou reta, acessíveis por teclado. A troca de modo anima pelo `mode_transition_seconds` do contrato;
   - rótulos apontando carga aerodinâmica, arrasto e esteira, em português e em inglês pelos arquivos de tradução;
   - todo elemento com `origin` igual a `illustration` recebe o rótulo de ilustração visível;
   - temas claro e escuro pelos tokens de `globals.css`, e `prefers-reduced-motion` respeitado, com as linhas paradas e a troca de modo sem animação;
   - órbita da câmera feita com `OrbitControls` de `three/examples`, sem biblioteca extra.
4. **Cena de teste sintética** em `web/src/` com pasta de fixture, gerada por código e marcada no nome e no conteúdo como dado de teste. Ela nunca vai para `web/public/` nem aparece no site.
5. **Testes do Vitest**: validação da fixture e de `web/public/aero/scene.json`, quando existir, contra o schema; conferência do que o schema não expressa, como três coordenadas por ponto e `rows` vezes `columns` valores na esteira; soma dos arquivos de `web/public/aero/` até 10 MB, CA-14; interpolação do `force_curve`; troca de modo.

## Design
Siga a tabela de skills do `CLAUDE.md`: `taste-skill` para a direção, `impeccable` para desenhar e revisar, `emil-design-eng` no acabamento, `break-ui` com velocidade zero, valores enormes e cena com erro, e `animate` com `animation-performance` nas linhas de corrente. Registre no relatório qual skill guiou cada decisão. Seção 10 do `AGENTS.md`: nada de gradiente roxo, glassmorphism decorativo ou cara de gerado.

## Dependências permitidas
`three` 0.187.0, `@types/three` na versão correspondente, `@react-three/fiber` 9.8.2 e `ajv` para validar o schema nos testes. Adicione `three` em `transpilePackages` do `next.config.ts`, como pede a documentação do react-three-fiber. Qualquer outra, pare e consulte a orquestradora. Consulte o Context7 na versão que vai fixar antes de usar cada uma.

## Critérios de aceite cobertos
| Id | O que você entrega |
|---|---|
| CA-13 | Medição de quadros por segundo e de tempo até ficar interativa, com a fixture e depois com a cena real, numa Intel UHD 630 em 1920x1080. A máquina do autor tem essa GPU |
| CA-14 | Teste do Vitest do tamanho e do contrato |
| CA-15 | Prints em `docs/midia/` nos temas claro e escuro e nos dois idiomas, e navegação por teclado nos controles conferida no navegador |

## Verificação
Em `web/`:
```
npm ci
npm run lint
npx prettier --check .
npx tsc --noEmit
npm test
npm run build
```
E a página vista no navegador nos dois temas e nos dois idiomas, conforme a seção 1 do `AGENTS.md`.

## Relatório
Feche em `docs/relatorio-0.2.0-web.md` com: o que foi feito por arquivo; versões fixadas com a documentação consultada; cada critério com o comando, a saída ou o print; as skills usadas por decisão; desvios e motivo; linhas prontas para `docs/referencias.md`; o que ficou em aberto.
