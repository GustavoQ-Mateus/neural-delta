# Vitrine, Neural Delta

Ficha de divulgação. Atualizada ao fechar cada spec, é a base dos posts no LinkedIn e das frases de currículo. Só fatos que existem no código, com o arquivo que comprova quando for afirmação técnica.

## Estado atual
- **Em uma frase:** simulador de corrida em que redes neurais vão pilotar carros com física real. Hoje é o alicerce do repositório, sem física, pista nem carro.
- **Última spec entregue:** v0.1.1, governança do repositório, 2026-12-08
- **Spec em andamento:** v0.2.0, simulação aerodinâmica, em Draft
- **Situação do projeto:** ativo

## O que mudou na última spec
O repositório ganhou o que um projeto aberto precisa para receber contribuição: política de segurança com canal privado para relatar falhas, guia de contribuição, código de conduta e formulários de issue. Uma análise automática do OpenSSF passa a medir toda semana as práticas de segurança do repositório. O roadmap agora diz em que marco cada tecnologia prevista entra.

Na 0.1.0, o projeto ganhou a base: um comando sobe o site, em português e inglês, e o painel que registra cada experimento, que guarda semente, versão do código e versão dos dados e se recusa a rodar sem elas.

## O que dá para mostrar agora
| Mídia | Arquivo | O que mostra |
|---|---|---|
| Nenhuma | | A 0.1.0 é Interno e não gera post |

## Números medidos
| Medida | Valor | Onde foi medido |
|---|---|---|
| Testes do `sim/` | 69 | `uv run pytest` em `sim/`, changelog da spec 0.1.0 |
| Testes do `web/` | 17 | `npx vitest run` em `web/`, changelog da spec 0.1.0 |
| Métricas do `smoke` com a semente 7 | Idênticas no Windows e no Linux | `docs/relatorio-sim.md` |

## Stack atual
- **Simulação:** Python 3.14, uv, Pydantic e pydantic-settings, structlog, Typer e MLflow 3.18 com SQLite local.
- **Qualidade em Python:** ruff, pyright em modo strict, pytest e import-linter para as regras de dependência entre contextos.
- **Web:** Node.js 26, Next.js 16 exportado como site estático, React 19, TypeScript 6 em modo strict e next-intl.
- **Qualidade em TypeScript:** ESLint 10, Prettier e Vitest.
- **Ambiente:** Docker Compose com imagens fixadas por digest e usuário não root.
- **CI:** GitHub Actions com CodeQL, gitleaks, Trivy, OpenSSF Scorecard e Renovate.
- **Comunidade:** `SECURITY.md` com relato privado de vulnerabilidade, `CONTRIBUTING.md`, Contributor Covenant 3.0 e formulários de issue.

**Removido ou substituído:** nada até aqui.

## Partes mais difíceis
- **Reprodutibilidade como regra de código.** O registro de experimento é um tipo imutável com os campos obrigatórios, e a execução é recusada antes de tocar no MLflow quando falta um deles. Arquivos: `sim/src/neural_delta/platform/experiments.py` e `sim/tests/platform/test_experiments.py`.
- **Versão dos dados por hash canônico.** O manifesto é serializado de um jeito só, com chaves e entradas ordenadas, e recusa caminho repetido ou fora do padrão, para que o mesmo conteúdo dê sempre o mesmo hash. Arquivos: `sim/src/neural_delta/platform/data_manifest.py` e `docs/contratos/data-manifest.schema.json`.
- **Arquitetura verificada por teste.** O import-linter impede que o domínio da física importe MLflow, rede, disco ou a linha de comando, e um teste monta um import proibido para provar que a regra pega. Arquivo: `sim/tests/architecture/test_import_contracts.py`.
- **Logs em JSON mesmo com bibliotecas barulhentas.** O MLflow escrevia texto puro com caminhos da pasta do usuário. A configuração de logs leva tudo para JSON, com o id da execução, e tira a pasta do usuário. Arquivo: `sim/src/neural_delta/platform/logs.py`.

## Para o currículo e o LinkedIn
- **Competências do LinkedIn,** com os nomes como existem lá, a mais forte primeiro: Python, MLOps, Integração contínua, Docker, Next.js, TypeScript, GitHub Actions
- **Frases de currículo,** verbo de ação mais tecnologia mais resultado comprovado:
  1. Estruturei um monorepo Python e Next.js com CI em GitHub Actions, CodeQL, gitleaks e Trivy, e teste de arquitetura com import-linter que impede o domínio de depender de infraestrutura.
  2. Implementei registro de experimentos no MLflow que recusa execuções sem semente, commit, hash dos dados e versão do modelo, coberto por 69 testes em pytest.
  3. Montei o ambiente local com um comando em Docker Compose, com imagens fixadas por digest e usuário não root.

## Divulgação
| Spec | Classificação | Post | Data | Link |
|---|---|---|---|---|
| v0.1.0 | Interno | Sem post | 2026-12-08 | |
| v0.1.1 | Interno | Sem post | 2026-12-08 | |
