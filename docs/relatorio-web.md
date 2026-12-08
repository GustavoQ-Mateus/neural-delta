# Relatório, web, spec 0.1.0

Handoff: `docs/handoff-web.md`
Branch: `feature/alicerce-web`
Data: 2026-12-08

## Resumo
O projeto Next.js em `web/` está implementado, com página estática em `pt-BR` e `en`, temas claro e escuro, imagem de desenvolvimento e o workflow `ci-typescript.yml`. Os comandos de verificação passam em Node 26.14.0. Duas coisas não foram verificadas aqui e ficam para a junção das branches: o CA-01 completo num clone limpo e o job verde no GitHub.

## O que foi feito, por arquivo

| Arquivo | Conteúdo |
|---|---|
| `web/package.json`, `web/package-lock.json` | Dependências com versão exata, `engines` em 26.14.0 e scripts `dev`, `build`, `lint` e `test`. Lockfile gerado dentro da imagem de Node 26.14.0 |
| `web/.nvmrc` | 26.14.0 |
| `web/.gitignore` | `node_modules/`, `.next/`, `out/`, `next-env.d.ts`, `cache/` e `*.tsbuildinfo` |
| `web/.prettierrc.json` | `printWidth` 120 |
| `web/tsconfig.json` | TypeScript em modo `strict`, sem alias de caminho |
| `web/eslint.config.mjs` | `eslint-config-next` (`core-web-vitals` e `typescript`), `react/jsx-no-literals` e `no-restricted-syntax` para texto literal em atributos |
| `web/next.config.ts` | `output: 'export'`, `trailingSlash`, plugin do `next-intl` e geração de `AGENTS.md` desligada |
| `web/messages/pt-BR.json`, `web/messages/en.json` | Nome, aviso e nome do outro idioma |
| `web/src/i18n/routing.ts`, `request.ts` | Locais `en` e `pt-BR`, mensagens por local |
| `web/src/i18n/choose-locale.ts` | Função pura que escolhe o local pela lista de idiomas do navegador |
| `web/src/i18n/choose-locale.test.ts`, `messages.test.ts` | 15 casos da escolha de idioma e 2 testes de paridade de chaves em qualquer nível |
| `web/src/app/[locale]/layout.tsx`, `page.tsx` | Layout raiz por local, com `generateStaticParams`, `setRequestLocale` e `<html lang>`, e a página inicial |
| `web/src/app/(root)/layout.tsx`, `page.tsx` | Página `/`, com os dois links de idioma e o redirecionamento |
| `web/src/components/statement.tsx`, `locale-redirect.tsx` | Composição da página e redirecionamento no cliente |
| `web/src/app/globals.css` | Tokens de cor, tipografia e espaçamento e os dois temas |
| `web/Dockerfile`, `web/.dockerignore` | Estágios `dependencies` e `dev`, usuário `node`, `/app/.next` criado na imagem, `next dev --webpack` |
| `.github/workflows/ci-typescript.yml` | Job `lint-test-build`, sem `name`, com os seis passos do handoff |

Commits: `5482095`, `0c47f8a`, `b9c08f5`, `b968d0c`, `acd9529`, depois da revisão `8f8cf5f` e `daa5487`, depois do code-review `5b95e94` e `b3d541f`, mais os deste relatório. Sem push.

## Versões fixadas e documentação consultada
Consultas em 2026-12-08.

| Item | Versão | Documentação |
|---|---|---|
| Node.js | 26.14.0, LTS ativa | `schedule.json` de `nodejs/Release` e `nodejs.org/dist/index.json`. O Next 16.5.1 pede `>=20.9.0` |
| Imagem base | `node:26.14.0-trixie-slim@sha256:0266f6c9d930c7e62881a56f737231ea23fc02b0e96703da0784a09032f71389` | Digest lido do registro com `docker buildx imagetools inspect` |
| next | 16.5.1 | Context7 `/vercel/next.js` (documentação 16.4.5, a mais próxima): static exports, layout, redirecting, use-router, eslint, typescript, local-development |
| react, react-dom | 19.3.1 | Mesmas versões que o `create-next-app@16.5.1` gera |
| next-intl | 4.17.1 | Context7 `/amannn/next-intl`, https://next-intl.dev/docs/routing/setup, https://next-intl.dev/docs/routing/middleware e os tipos instalados |
| typescript | 6.0.3 | `peerDependencies` do `typescript-eslint` e do `eslint-config-next`, que pedem `<6.1.0` |
| eslint | 10.16.0 | Context7 `/vercel/next.js`, configuração plana, e o modelo do `create-next-app@16.5.1` |
| eslint-config-next | 16.5.1 | Idem |
| Regra `react/jsx-no-literals` | `eslint-plugin-react` 7.37.5 | Context7 `/jsx-eslint/eslint-plugin-react` |
| prettier | 3.10.2 | Context7 `/prettier/prettier` (documentação atual) |
| vitest | 5.1.2, com `vite` 8.4.2 como dependência par no lockfile | Context7 `/vitest-dev/vitest` (5.0.3) |
| @types/node, @types/react, @types/react-dom | 26.6.11, 19.3.3, 19.3.0 | Exigidos pela configuração de TypeScript |
| actions/checkout, actions/setup-node | v7.0.1 (`3d3c42e5aac5ba805825da76410c181273ba90b1`), v7.2.0 (`8fccf151e3ba8038c300f83b40c8fd1e94f9c5ce`) | Context7 `/actions/setup-node`, as releases e as referências de tag no GitHub |

O `next-intl` suporta exportação estática na 4.17.1, com quatro condições documentadas: prefixo de local obrigatório, sem negociação no servidor, sem `pathnames` e renderização estática obrigatória. As quatro são atendidas.

## Verificação

### Comandos do handoff
Rodados em contêiner Linux com a imagem fixada, sobre uma cópia de `web/` sem `node_modules`, `.next`, `out` e `next-env.d.ts`, como o CI faz. A máquina local tem Node 24.14.0, por isso o contêiner. A saída abaixo é da rodada feita depois das correções do code-review.

```
$ node --version
v26.14.0
$ npm ci
added 391 packages, and audited 392 packages in 27s
found 0 vulnerabilities
$ npx eslint .
(exit 0)
$ npx prettier --check .
All matched files use Prettier code style!
$ npx tsc --noEmit
(exit 0)
$ npx vitest run
 ✓ src/i18n/messages.test.ts (2 tests)
 ✓ src/i18n/choose-locale.test.ts (15 tests)
 Test Files  2 passed (2)
      Tests  17 passed (17)
$ npx next build
✓ Compiled successfully
✓ Generating static pages using 5 workers (5/5)
┌ ○ /
├ ○ /_not-found
└   /[locale]
  ├ ● /en
  └ ● /pt-BR
```

### Prova da regra de texto literal
Com um `<p>Texto solto</p>` e um `aria-label="rótulo solto"` colocados em `statement.tsx`, e depois removidos:

```
src/components/statement.tsx
  12:52  error  Interface text comes from the translation files  no-restricted-syntax
  14:12  error  Strings not allowed in JSX files: "Texto solto"  react/jsx-no-literals
✖ 2 problems (2 errors, 0 warnings)
```

### Trivy, na versão 0.70.0, a mesma da `trivy-action@v0.36.0`
```
trivy config --severity HIGH,CRITICAL web
  Dockerfile         dockerfile   Misconfigurations: 0
trivy fs --scanners vuln,secret,misconfig --severity HIGH,CRITICAL --ignore-unfixed web
  package-lock.json  npm          Vulnerabilities: 0
  Dockerfile         dockerfile   Misconfigurations: 0
```

### Critérios de aceite

| Id | Resultado | Evidência |
|---|---|---|
| CA-01, parte web | Verificado só o serviço `web` | `docker build --target dev -t neural-delta-web web` concluiu, com `user=node` e `--webpack` no `CMD`. `docker compose -p neural-delta-web-check up -d --build web` respondeu 200 em `localhost:3000/`, `/en/` e `/pt-BR/`. Não precisou de `.env`. O clone limpo com MLflow não foi testado |
| CA-02 | Passa | Descrição abaixo, teste de paridade de chaves e regra de lint |
| CA-10, parte web | Passa | Saída dos comandos acima |
| CA-11, parte web | Não verificado | O job só roda no PR. Os mesmos passos passaram no Linux |

### Visto no navegador
Chrome da máquina, no tema escuro do sistema, e Chrome sem janela com `prefers-color-scheme` e tamanho de tela emulados pelo protocolo do DevTools. Os arquivos servidos vieram de `python -m http.server`. Larguras: 1440x900, 390x844, 320x568 e 844x390.

| Idioma e tema | O que apareceu | Contraste texto e link |
|---|---|---|
| pt-BR claro | Fundo branco, "Neural Delta" preto, aviso embaixo à esquerda, link "English" azul embaixo à direita | 18,88 e 6,72 |
| pt-BR escuro | Fundo quase preto, texto claro, link azul claro, mesma composição | 17,17 e 8,62 |
| en claro | Mesma composição, aviso em inglês e link "Português" | 18,88 e 6,72 |
| en escuro | Idem no tema escuro | 17,17 e 8,62 |

- Em paisagem larga o nome fica em uma linha. No celular fica em duas e o link desce para baixo do aviso.
- Depois da revisão o aviso em português ficou com o mesmo tamanho do inglês. Refiz as capturas no Chrome sem janela: em 390x844 e 320x568, nos dois temas, o texto cabe sem rolagem e sem encostar no nome ou no link. Em 1440x900 e 844x390 a composição se mantém.
- Sem rolagem horizontal em nenhuma combinação. Área de toque do link de pelo menos 55x50 px.
- Foco por teclado com contorno de 2 px na cor do link.
- `<html lang>` certo em `/en/` e `/pt-BR/`, inclusive depois da troca de idioma por clique.
- `/` levou `pt-BR`, `pt-PT` e a lista `es, pt-BR` para `/pt-BR/`, e `en-US`, `fr-FR` e as listas `en-US, pt-BR` e `es, fr-FR` para `/en/`. Sem JavaScript fica em `/`, com os dois links visíveis.
- Nenhuma requisição a outro domínio e nenhum cookie.
- Erro de console restante no build do Linux: 404 de `favicon.ico`.

Não foi visto em aparelho real.

### Recarregamento no Docker
Com o empacotador padrão, o Turbopack, não funcionava no Docker Desktop para Windows: o contêiner enxergava o arquivo novo, mas a página não mudava. O `WATCHPACK_POLLING` só tem efeito com o Webpack.

Por decisão da orquestradora, o `CMD` do estágio `dev` passou a usar `next dev --webpack`. Com o compose no ar, o log mostra `Next.js 16.5.1 (webpack)`, e dez segundos depois de mudar uma mensagem e um componente a página já trazia os dois:

```
component=true message=true
```

O `npm run dev` e o build continuam no Turbopack. Não testei em host Linux.

## Design

| Decisão | Origem |
|---|---|
| Página feita só de tipografia e cor: nome enorme, aviso embaixo à esquerda e link embaixo à direita | `taste-skill`, direção `type-only-statement`, semente 602277026 |
| Paleta de papel, tinta e um azul usado só no link | `taste-skill`, paleta "Sheet and biro" |
| Valores do tema escuro (`#111111`, `#f4f4f4`, `#8fadff`) | Derivados da paleta por mim, porque o sorteio só trouxe o claro. Contraste medido |
| Pilha de fontes do sistema, peso 800 no nome | Restrição do handoff, passada à `taste-skill` com `--keep type` |
| Uma linha em paisagem larga e duas em retrato | `taste-skill`, que pede o título ocupando a largura. Ajustado depois de ver a captura |
| `14vw` sem `nowrap` no título largo | Revisão de `impeccable audit`. A `15vw` e com `nowrap`, uma fonte larga (testada com Verdana) estourava a tela em até 18 px |
| Foco visível, área de toque e destaque no hover só com ponteiro | Escritos junto com o CSS, a partir da seção 10 do `AGENTS.md`. A `impeccable audit` depois os conferiu |

Resultado da `impeccable audit`: detector com zero achados. Contraste de 6,72:1 no mínimo, foco visível, área de toque de 55x50 px ou mais e nenhuma rolagem horizontal. A única mudança que saiu dela foi o título largo.

Da `taste-skill` ficaram de fora o hero em dois campos, as seções, as fotos, o movimento e os scripts de inspeção, porque pedem conteúdo e animação que o handoff exclui. A `impeccable audit` rodou sobre o código, sem `PRODUCT.md` nem `DESIGN.md`, e não criei esses arquivos.

## Desvios e decisões a revisar
1. **`setRequestLocale`.** Usado como o handoff pede. A documentação atual do `next-intl` o chama de legado e recomenda `next/root-params`. Migrar exigiria `next typegen` antes do `tsc` no CI.
2. **Idioma em `/`.** A documentação do `next-intl` só mostra `redirect('/en')` e diz que não há negociação no servidor. O guia de exportação estática do Next permite usar `navigator` em Client Component, então a escolha é feita no navegador, pelo primeiro idioma suportado de `navigator.languages`, e `en` quando nenhum serve.
3. **`trailingSlash: true`.** Sem ele o build gera `en.html`, e o `python -m http.server` responde 404 em `/en`.
4. **`agentRules: false` e `experimental.agentUpgrade: false`.** O `next dev` da 16.5.1 criava `web/AGENTS.md` sozinho.
5. **Segunda regra de lint.** A `jsx-no-literals` 7.37.5 não filtra por atributo, então `no-restricted-syntax` cobre `alt`, `title`, `placeholder`, `aria-label` e `aria-description`.
6. **ESLint 10 com avisos de par.** `eslint-plugin-react`, `eslint-plugin-import` e `eslint-plugin-jsx-a11y`, trazidos pelo `eslint-config-next`, declaram suporte só até o ESLint 9. O `npm ci` avisa e o lint funciona. A 9 está marcada como sem suporte no npm.
7. **TypeScript 6.0.3.** A 7.0.2 já saiu, mas o `typescript-eslint` não a aceita.
8. **`NEXT_TELEMETRY_DISABLED=1`** no Dockerfile e no workflow.
9. **Compose testado com `-p neural-delta-web-check`**, para não mexer em contêineres do projeto `neural-delta` de outra sessão. Removi o que subi.
10. **Aviso em português.** O handoff indicava a seção Aviso de `docs/produto/visao.md`, mais curta que o inglês. A orquestradora corrigiu para a seção Aviso do `README.pt-BR.md`.
11. **`next dev --webpack` no contêiner.** Decisão da orquestradora. O desenvolvimento no Docker usa um empacotador diferente do build.

Os desvios 3 a 7 e a escolha do idioma (2) foram aceitos pela orquestradora na revisão.

## Correções do code-review
Pedidas pela orquestradora depois do `/code-review`.

| Achado | Correção | Verificação |
|---|---|---|
| A escolha do idioma em `/` olhava só `navigator.language` | `chooseLocale` recebe `navigator.languages` e escolhe o primeiro idioma com subtag principal suportada, caindo em `en` | Testes novos para `es, pt-BR`, `en-US, pt-BR`, lista sem idioma suportado e lista vazia. Antes da mudança, 15 testes falharam com a assinatura antiga. Depois, 17 de 17 passam. No Chrome, `es, pt-BR` leva a `/pt-BR/` |
| `actions/checkout` guardava a credencial no clone | `persist-credentials: false` | Revisão do arquivo. O job só roda no PR |
| Ações fixadas por tag, que pode ser movida | As duas fixadas por SHA de commit, com a versão em comentário, como no `ci-python.yml` | SHAs lidos das referências de tag com `gh api` |

Verificação repetida depois das correções: os seis comandos do handoff em Node 26.14.0 numa cópia limpa em Linux, `docker build --target dev`, o serviço `web` do compose com 200 em `/`, `/en/` e `/pt-BR/`, e o Trivy 0.70.0 `config` e `fs` sem achados HIGH ou CRITICAL.

## Linhas prontas para `docs/referencias.md`

A linha do Next.js abaixo atualiza a que já existe lá, "Next.js, exportação estática", em vez de criar outra. As linhas que juntam dois pacotes podem ser separadas, se a tabela pedir um por linha.

| Item | Onde é usado | Referência pública | Licença | Consultado em |
|---|---|---|---|---|
| Node.js 26.14.0 LTS e imagem oficial `node` | `web/.nvmrc`, Dockerfile e CI | https://github.com/nodejs/Release e https://hub.docker.com/_/node | MIT | 2026-12-08 |
| Next.js 16.5.1 | `web/` | https://nextjs.org/docs/app/guides/static-exports | MIT | 2026-12-08 |
| React e React DOM 19.3.1 | `web/` | https://github.com/facebook/react | MIT | 2026-12-08 |
| next-intl 4.17.1 | `web/`, textos de interface | https://next-intl.dev/docs/routing/middleware | MIT | 2026-12-08 |
| TypeScript 6.0.3 | `web/` | https://www.typescriptlang.org/docs/ | Apache-2.0 | 2026-12-08 |
| ESLint 10.16.0 e eslint-config-next 16.5.1 | `web/`, lint | https://nextjs.org/docs/app/api-reference/config/eslint | MIT | 2026-12-08 |
| Regra `react/jsx-no-literals` | `web/eslint.config.mjs` | https://github.com/jsx-eslint/eslint-plugin-react/blob/master/docs/rules/jsx-no-literals.md | MIT | 2026-12-08 |
| Prettier 3.10.2 | `web/`, formatação | https://prettier.io/docs/ | MIT | 2026-12-08 |
| Vitest 5.1.2 | `web/`, testes | https://vitest.dev/ | MIT | 2026-12-08 |
| Tipos do DefinitelyTyped para Node e React | `web/` | https://github.com/DefinitelyTyped/DefinitelyTyped | MIT | 2026-12-08 |
| actions/checkout v7.0.1 e actions/setup-node v7.2.0 | `ci-typescript.yml` | https://github.com/actions/setup-node | MIT | 2026-12-08 |

## Em aberto
- **Para a orquestradora:** CA-01 num clone limpo, CA-11 no PR e as linhas de referência acima.
- **Sem favicon:** o navegador registra um 404. O handoff não pede ícone.
- **Página 404:** é a padrão do Next, só em inglês.
- **GitHub Pages:** publicar num subcaminho vai exigir `basePath`.
- **Build no Windows:** os arquivos de pré-busca saem com nome diferente e geram 404 no console quando servidos. No Linux saem certos, então CI e hospedagem não são afetados.
- **Pasta `web/cache`:** o `next dev` no contêiner cria essa pasta vazia. Está no `web/.gitignore`.
- **npm 12:** o npm avisa que os scripts de instalação de `@parcel/watcher` e `@swc/core`, trazidos pelo `next-intl`, não estão aprovados. Hoje instala normalmente. Rever quando o npm subir de major.
