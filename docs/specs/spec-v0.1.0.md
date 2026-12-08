# Spec v0.1.0, alicerce

Status: Aprovada
Classificação: Interno
Data: 2026-12-08
Branch: `feature/alicerce`

## Objetivo
Deixar o repositório pronto para a primeira funcionalidade, sem nenhuma funcionalidade de produto. Só entra o que as próximas specs vão usar de verdade.

## Escopo
1. **Estrutura**, conforme a ADR 0001:
   - `sim/`, projeto Python gerenciado por `uv`, com `src/neural_delta/` e os pacotes `track`, `vehicle`, `aero`, `driving`, `learning` e `telemetry`, vazios além do `__init__.py`, e `platform`, com configuração, logs, registro de experimentos e manifesto de dados, e `cli`.
   - `web/`, projeto Next.js com TypeScript estrito, exportado como site estático, com uma página inicial mínima que mostra o nome do projeto e o aviso de projeto não oficial, pelos arquivos de tradução em português e inglês, nos temas claro e escuro.
   - `cfd/` e `infra/` não entram. Nascem na 0.2.0, que é quem os usa.
2. **Ambiente com um comando.** `docker compose up` sobe a web em modo de desenvolvimento e a interface do MLflow lendo `data/mlflow/`. Um serviço `sim` permite rodar a linha de comando dentro do contêiner. Versões fixadas: Python em `.python-version`, Node em `.nvmrc` e `engines`, imagens Docker com tag de versão e digest, `uv.lock` e `package-lock.json` commitados.
3. **Configuração validada na subida.** Variáveis com prefixo `ND_`, validadas por modelo tipado. Valor inválido ou faltando encerra a linha de comando com código diferente de zero e mensagem dizendo qual variável. `.env.example` documenta cada variável.
4. **Logs estruturados.** JSON em uma linha por evento, com nível, horário em UTC, nome do evento e o id da execução do MLflow quando houver. Sem segredo e sem dado pessoal. A linha de comando é um processo em lote, então o id da execução faz o papel do id de trace da seção 9. OpenTelemetry entra quando houver serviço de longa duração.
5. **Registro de experimentos**, conforme a ADR 0010. Toda execução grava no MLflow os campos obrigatórios. O comando `neural-delta experiment smoke --seed <n>` faz um cálculo determinístico pequeno, registra a execução e serve de teste de ponta a ponta da base.
6. **Manifesto de dados.** `data/manifest.json` com fonte, URL, data do download, licença e hash SHA-256 de cada arquivo, no formato de `docs/contratos/data-manifest.schema.json`. O hash do manifesto inteiro é a versão dos dados registrada em cada execução.
7. **Qualidade.**
   - Python: `ruff check`, `ruff format`, `pyright` em modo strict, `pytest`, e o teste de arquitetura com `import-linter`.
   - TypeScript: ESLint, Prettier, `tsc` sem emissão, Vitest e o build estático.
8. **Teste de arquitetura.** Contratos do `import-linter`:
   - `track`, `vehicle`, `aero` e `driving` não importam `platform`, `cli`, `learning`, `telemetry`, `mlflow`, `torch`, nem bibliotecas de rede, disco ou nuvem.
   - Nenhum contexto importa `cli`.
9. **CI.**
   - `.github/workflows/ci-python.yml` com o job `lint-test`.
   - `.github/workflows/ci-typescript.yml` com o job `lint-test-build`.
   - Job de CodeQL no `seguranca.yml` para Python, JavaScript e TypeScript e GitHub Actions.
   - `scripts/configurar-repo.sh GustavoQ-Mateus/neural-delta <checks>` rodado de novo, passando a lista explícita de checks com os nomes exatos que aparecerem no PR, já que o script não detecta o CodeQL sozinho.
10. **Documentação de base.**
    - `docs/produto/visao.md`, `docs/produto/glossario.md`, `docs/arquitetura/`, ADRs de 0001 a 0010, `docs/roadmap.md` e `docs/referencias.md`, já aprovados nesta sessão de planejamento.
    - `docs/seguranca/modelo-de-ameacas.md` inicial, cobrindo o repositório, o CI e as dependências.
    - `docs/contratos/data-manifest.schema.json`.
    - README em inglês e em português com o status, o aviso e como subir o ambiente.
    - `docs/vitrine.md` preenchida com o estado atual.

## Fora do escopo
- Qualquer física, pista, dado real, geometria, CFD, Terraform ou nuvem.
- Testes por propriedade com Hypothesis, que entram com a primeira física.
- PyTorch e Gymnasium, que entram na spec que treina.

## Dependências novas
| Dependência | Onde | Por quê |
|---|---|---|
| uv | `sim/` | Gerência de dependências e lockfile, exigido pela seção 14 |
| ruff, pyright, pytest | `sim/`, desenvolvimento | Lint, formatação, tipos e testes, exigidos pela seção 14 |
| import-linter | `sim/`, desenvolvimento | Teste de arquitetura da seção 3 |
| pydantic-settings | `sim/` | Configuração por variável de ambiente validada na subida, seção 5 |
| structlog | `sim/` | Log JSON estruturado com contexto da execução, seção 9 |
| typer | `sim/` | Linha de comando tipada, sem análise manual de argumentos |
| mlflow | `sim/` | Registro de experimentos, ADR 0010 |
| Next.js, React, TypeScript | `web/` | ADR 0005 |
| ESLint, Prettier, Vitest | `web/`, desenvolvimento | Exigidos pela seção 14 |
| next-intl | `web/` | Texto de interface por arquivo de tradução, seção 4, compatível com exportação estática. A compatibilidade é confirmada na documentação da versão antes de usar |

Cada dependência entra com versão fixada, lockfile e linha em `docs/referencias.md`.

## Critérios de aceite
| Id | Critério | Como verificar |
|---|---|---|
| CA-01 | Num clone limpo, `docker compose up` sobe a web em `localhost:3000` e o MLflow em `localhost:5000` sem passo manual além de copiar `.env.example` para `.env` | Rodar num clone limpo e abrir as duas páginas |
| CA-02 | A página inicial mostra o nome e o aviso em português e em inglês, nos temas claro e escuro, sem texto escrito direto no componente | Navegador nos dois idiomas e temas, e teste do Vitest que compara as chaves dos dois arquivos de tradução |
| CA-03 | Com `ND_` obrigatória faltando ou inválida, a linha de comando sai com código diferente de zero e diz qual variável | Teste do pytest |
| CA-04 | `neural-delta experiment smoke --seed 7` cria uma execução no MLflow com semente, commit, indicação de alteração não commitada, hash do manifesto, edição do regulamento `2026-C-Iss21`, versão do modelo físico `none`, parâmetros e versões do ambiente | Teste de integração que lê a execução do MLflow local |
| CA-05 | Duas execuções do `smoke` com a mesma semente geram métricas idênticas, e com sementes diferentes geram métricas diferentes | Teste do pytest |
| CA-06 | Sem um dos campos obrigatórios, o registro recusa a execução com erro claro | Teste do pytest |
| CA-07 | Cada linha de log é JSON válido com nível, horário UTC, evento e id da execução quando houver | Teste do pytest que captura a saída |
| CA-08 | Adicionar um arquivo ao manifesto grava fonte, URL, data, licença e SHA-256, e o manifesto valida contra o JSON Schema | Teste do pytest |
| CA-09 | Um import proibido, como `neural_delta.vehicle` importando `mlflow`, faz o teste de arquitetura falhar | Teste do pytest que roda o `import-linter` num caso proibido montado no próprio teste |
| CA-10 | `ruff check`, `ruff format --check`, `pyright` e `pytest` passam em `sim/`. `eslint`, `prettier --check`, `tsc --noEmit`, `vitest run` e `next build` passam em `web/` | Comandos abaixo e CI verde |
| CA-11 | O PR mostra verdes `lint-test`, `lint-test-build`, `segredos`, `vulnerabilidades` e o CodeQL, e todos aparecem como obrigatórios na proteção da `main` | Página do PR e `gh api repos/GustavoQ-Mateus/neural-delta/branches/main/protection` |
| CA-12 | Nenhum arquivo dentro de `data/` está rastreado pelo git | Teste do pytest que roda `git ls-files data` |
| CA-13 | README em inglês e em português com a mesma estrutura, vitrine preenchida, modelo de ameaças inicial e linha em `docs/referencias.md` para cada dependência nova | Revisão no PR |

## Impacto em contrato e schema
- Novo: `docs/contratos/data-manifest.schema.json`.
- Sem banco e sem API.

## Impacto em segurança
- Superfície nova: dependências de Python e de Node, e o CI. Coberta pelo gitleaks, pelo Trivy, pelo CodeQL e pelo Renovate.
- `.env` fora do git, com `.env.example` sem segredo. A 0.1.0 não tem segredo nenhum.
- Imagens Docker com usuário não root e tag com digest.
- Primeira versão do modelo de ameaças em `docs/seguranca/`.

## O que observar
Sem produção nesta spec. O que conta é o CI. Teste instável é tratado como bug, conforme a seção 8.

## Verificação
Em `sim/`:
```
uv sync --locked
uv run ruff check .
uv run ruff format --check .
uv run pyright
uv run pytest
```
Em `web/`:
```
npm ci
npx eslint .
npx prettier --check .
npx tsc --noEmit
npx vitest run
npx next build
```
Na raiz: `docker compose up` num clone limpo, conforme o CA-01.

## Changelog
Preenchido na entrega, com o resultado de cada critério.
