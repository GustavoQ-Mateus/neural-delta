[English](README.md) | [**Português**](README.pt-BR.md)

# Neural Delta

Simulador de corrida em que redes neurais pilotam carros com física real, aprendem o próprio traçado e simulam a próxima corrida para prever o resultado.

## Status
Alicerce entregue na spec 0.1.0. O repositório tem a estrutura, um ambiente local que sobe com um comando, configuração validada, logs estruturados, registro de experimentos, manifesto de dados, testes de arquitetura e CI. Ainda não há física, pista nem carro. A próxima spec, a 0.2.0, traz a simulação aerodinâmica. O plano está em [`docs/roadmap.md`](docs/roadmap.md).

## Por que existe
Previsão de corrida costuma vir de estatística sobre quem larga na frente. O Neural Delta tenta o contrário: simular o fim de semana inteiro com física calibrada pela telemetria real e pilotos virtuais que aprenderam o estilo de cada piloto real, e depois conferir a previsão com a corrida de verdade.

## Estrutura do repositório
| Pasta | Conteúdo |
|---|---|
| `sim/` | Pacote Python `neural_delta`, dividido por contexto delimitado: `track`, `vehicle`, `aero`, `driving`, `learning` e `telemetry`, mais `platform` e a linha de comando `neural-delta` |
| `web/` | Site em Next.js com TypeScript, exportado como arquivos estáticos, em inglês e português do Brasil, com temas claro e escuro |
| `data/` | Dados baixados, manifesto e registro de experimentos. Nunca rastreado pelo git |
| `docs/` | Produto, arquitetura, ADRs, specs, contratos e segurança |

## Como rodar
Precisa do Docker com o Compose.

```
cp .env.example .env
docker compose up
```

- Site: http://localhost:3000
- MLflow, o registro de experimentos: http://localhost:5000

Para registrar uma primeira execução pelo contêiner:

```
docker compose run --rm sim experiment smoke --seed 7
```

A execução aparece no MLflow com a semente, o commit do git, a indicação de alteração não commitada, o hash do manifesto de dados, a edição do regulamento, a versão do modelo físico, os parâmetros e as versões do ambiente. O comando se recusa a rodar quando falta qualquer um deles.

Os contêineres rodam com o usuário 1000. Num host Linux em que o usuário tem outro id, os serviços `mlflow` e `sim` não conseguem escrever em `data/`.

## Desenvolvimento sem Docker
| Pasta | Ferramentas | Verificação |
|---|---|---|
| `sim/` | Python 3.14 e uv | `uv sync --locked`, `uv run ruff check .`, `uv run ruff format --check .`, `uv run pyright`, `uv run pytest` |
| `web/` | Node.js 26.14.0 | `npm ci`, `npx eslint .`, `npx prettier --check .`, `npx tsc --noEmit`, `npx vitest run`, `npx next build` |

Na raiz do repositório, com o `.env` no lugar, a linha de comando roda como `uv run --project sim neural-delta experiment smoke --seed 7`.

## Como contribuir
Veja o [CONTRIBUTING.md](CONTRIBUTING.md) e o [Código de Conduta](CODE_OF_CONDUCT.md), ambos em inglês. Vulnerabilidades são relatadas em privado, como descreve o [SECURITY.md](SECURITY.md).

## Aviso
Projeto não oficial e sem fins comerciais. Pilotos, equipes e campeonato usam nomes fictícios. Sem vínculo com a Fórmula 1, a FIA ou qualquer equipe. A telemetria pública é baixada por script na máquina de quem roda e nunca fica guardada neste repositório.

## Licença
MIT. Feito por Gustavo Queiroz Mateus, [LinkedIn](https://www.linkedin.com/in/gustavo-queiroz-mateus-935255283/).
