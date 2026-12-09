# Handoff, web, spec 0.1.0

Status: Pronto para implementar
Spec: `docs/specs/spec-v0.1.0.md`, aprovada
Sessão: implementadora do projeto Next.js em `web/`
Relatório de fechamento: `docs/relatorio-web.md`

## Antes de começar
Leia, nesta ordem: `AGENTS.md`, `CLAUDE.md`, a spec 0.1.0, a ADR 0005 e `docs/produto/visao.md`, seções Público e Aviso. Este handoff não substitui a spec. Se os dois divergirem, vale a spec, e você para e avisa a orquestradora.

## Onde trabalhar
- Worktree próprio, na branch `feature/alicerce-web`, criada a partir de `feature/alicerce`.
- Você só cria e altera arquivos dentro de `web/` e o arquivo `.github/workflows/ci-typescript.yml`, mais o relatório.
- Não toque em `sim/`, `compose.yaml`, `.env.example`, `.gitignore` da raiz, `docs/referencias.md`, README, vitrine, specs nem ADRs. Precisou mudar algum deles, escreva no relatório o que e por quê. Ignorados próprios da web, como `out/`, vão em `web/.gitignore`.
- `git add` só com os caminhos do seu escopo, nunca `git add -A` nem `git add .` na raiz.
- Não faça push nem PR. A orquestradora junta as branches.

## Escopo
1. Projeto Next.js com App Router e TypeScript em modo `strict`, exportado como site estático com `output: 'export'`. Node fixado em `web/.nvmrc` e em `engines` do `package.json`, `package-lock.json` commitado. Node na versão LTS ativa que a versão fixada do Next.js suporta.
2. Textos por `next-intl`, com os locais `pt-BR` e `en`, mensagens em `web/messages/pt-BR.json` e `web/messages/en.json`. Siga o caminho que a documentação do `next-intl` indica para exportação estática, com segmento `[locale]`, `generateStaticParams` e `setRequestLocale`, sem middleware, que não existe em site estático. Quem abre `/` vai para a página de um dos locais: o idioma do navegador quando for português ou inglês, e `en` nos demais casos, se a documentação permitir isso sem servidor. Se não permitir, `/` leva a `en`, com link visível para `pt-BR`. O `<html lang>` acompanha o local.
3. Página inicial mínima com:
   - o nome do projeto, Neural Delta;
   - o aviso de projeto não oficial, com o texto de `docs/produto/visao.md`, seção Aviso, em português, e o do `README.md`, seção Disclaimer, em inglês;
   - link para trocar de idioma.
   Nada além disso. Nenhum texto escrito direto no componente: tudo vem das mensagens.
4. Temas claro e escuro pela preferência do sistema, com `prefers-color-scheme` e `color-scheme`, sem botão e sem dependência nova. Cores, espaçamentos e tipografia em variáveis CSS, em CSS puro ou CSS Modules. Sem Tailwind e sem biblioteca de componentes, que não estão na lista de dependências. Fonte sem requisição externa em tempo de execução.
5. ESLint com a configuração do Next.js, Prettier e Vitest. Regra de lint que falha com texto literal no JSX, como `react/jsx-no-literals`, confirmada na documentação, valendo para os componentes da aplicação. Scripts no `package.json`: `lint`, `test` e `build`. O hook `Stop` roda `npm run lint` e `npm run test`.
6. Teste do Vitest que compara as chaves de `pt-BR.json` e `en.json` e falha se alguma faltar num dos dois, em qualquer nível de aninhamento. Teste do Vitest das funções puras que existirem, como a escolha do idioma.
7. `web/Dockerfile` e `web/.dockerignore`, usados pelo serviço `web` do `compose.yaml` da raiz. O contrato com o compose:
   - multi-stage, imagem base de Node com tag de versão e digest, igual à de `.nvmrc`;
   - um estágio de nome `dev` que roda o servidor de desenvolvimento em `0.0.0.0`, porta 3000, com o código em `/app`;
   - `node_modules` instalado por `npm ci` dentro da imagem em `/app/node_modules`, porque o compose monta `./web` em `/app` e preserva `node_modules` e `.next` em volumes anônimos;
   - `/app/.next` criado na imagem e pertencente ao usuário que roda o servidor, senão o volume anônimo nasce do root e o Next.js não consegue escrever;
   - usuário não root, como o `node` da imagem oficial.
   O compose define `WATCHPACK_POLLING=true`. Confirme se o recarregamento funciona com o empacotador padrão da versão fixada e registre no relatório. Não é critério de aceite.
8. `.github/workflows/ci-typescript.yml`, com um único job de id `lint-test-build`, sem `name` próprio, para o check aparecer com esse nome exato. Dispara em `pull_request` e em `push` na `main`, sem filtro de caminho, porque check obrigatório que não roda trava o PR. `permissions: contents: read`. Node lido de `web/.nvmrc`, cache do npm por `web/package-lock.json`. Passos em `web/`: `npm ci`, `npx eslint .`, `npx prettier --check .`, `npx tsc --noEmit`, `npx vitest run` e `npx next build`. Ações com versão fixada.

## Design
Siga a tabela de skills do `CLAUDE.md`, na medida desta página:
- `taste-skill` para a direção: tipografia, paleta dos dois temas e espaçamento, que viram os tokens base da 0.2.0;
- `impeccable:impeccable` com `audit` no fim, para contraste AA nos dois temas, foco visível, hierarquia e leitura no celular.
Restrições da seção 10 e da seção 20 do `AGENTS.md`: sem gradiente roxo, glassmorphism, emoji como ícone nem texto de marketing. Nada que lembre a identidade visual da Fórmula 1, da FIA ou de equipe. Registre no relatório qual skill guiou cada decisão.

## Regras que valem aqui
- Seções 4, 10 e 14 do `AGENTS.md`. Sem comentário, sem `any`, arquivos em `kebab-case`, componente funcional, um por arquivo.
- Dependências: só as da tabela da spec e o que a configuração oficial delas exige, como `eslint-config-next`, `typescript-eslint` e os `@types` de React e Node. Qualquer outra, pare e consulte a orquestradora.
- Antes de escrever código que use uma biblioteca, consulte o Context7 na versão que você vai fixar: Next.js com exportação estática, `next-intl` com exportação estática, ESLint em configuração plana com o Next.js, Prettier, Vitest e a ação `actions/setup-node`. Confirme no `next-intl` da versão fixada que a exportação estática é suportada, como a spec exige.
- Interface só é dada como pronta depois de vista no navegador, nos dois idiomas e nos dois temas, emulando o tema pelas ferramentas do navegador, e na largura de celular.

## Critérios de aceite cobertos
| Id | O que você entrega |
|---|---|
| CA-01 | Parte: `web/Dockerfile` que funciona no serviço `web` do compose, em `localhost:3000` |
| CA-02 | Página com nome e aviso nos dois idiomas e nos dois temas, sem texto no componente, vista no navegador, e o teste de chaves do Vitest |
| CA-10 | Parte: os comandos de `web/` abaixo passando |
| CA-11 | Parte: o job `lint-test-build` verde |

## Verificação
Em `web/`:
```
npm ci
npx eslint .
npx prettier --check .
npx tsc --noEmit
npx vitest run
npx next build
```
Mais:
```
python -m http.server 3001 -d out
docker build --target dev -t neural-delta-web web
docker run --rm aquasec/trivy:<versão fixada> config web
```
O primeiro comando serve o resultado do build para abrir no navegador, sem dependência nova. O Trivy de configuração é o mesmo que o `seguranca.yml` roda no PR, com severidade HIGH e CRITICAL. Rode antes para não descobrir no CI. Para provar a regra de texto literal, coloque um texto solto num componente, rode o ESLint, registre a falha no relatório e desfaça.

## Relatório
Feche em `docs/relatorio-web.md` com:
- o que foi feito, por arquivo;
- versão fixada de cada dependência, com a página do Context7 ou da documentação consultada;
- cada critério de aceite da tabela acima, com o comando rodado e a saída que comprova, e a descrição do que foi visto no navegador em cada idioma e tema;
- qual skill de design guiou cada decisão;
- desvios do handoff e o motivo;
- linhas prontas para `docs/referencias.md`, no formato da tabela de lá, uma por dependência nova, com data de consulta;
- o que ficou em aberto.
