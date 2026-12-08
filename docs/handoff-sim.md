# Handoff, sim, spec 0.1.0

Status: Pronto para implementar
Spec: `docs/specs/spec-v0.1.0.md`, aprovada
Sessão: implementadora do projeto Python em `sim/`
Relatório de fechamento: `docs/relatorio-sim.md`

## Antes de começar
Leia, nesta ordem: `AGENTS.md`, a spec 0.1.0, as ADRs 0001, 0002, 0008 e 0010, `docs/produto/glossario.md` e `docs/contratos/data-manifest.schema.json`. Este handoff não substitui a spec. Se os dois divergirem, vale a spec, e você para e avisa a orquestradora.

## Onde trabalhar
- Worktree próprio, na branch `feature/alicerce-sim`, criada a partir de `feature/alicerce`.
- Você só cria e altera arquivos dentro de `sim/` e o arquivo `.github/workflows/ci-python.yml`, mais o relatório.
- Não toque em `web/`, `compose.yaml`, `.env.example`, `.gitignore`, `docs/referencias.md`, README, vitrine, specs nem ADRs. Precisou mudar algum deles, escreva no relatório o que e por quê.
- `git add` só com os caminhos do seu escopo, nunca `git add -A` nem `git add .` na raiz.
- Não faça push nem PR. A orquestradora junta as branches.

## Escopo
1. Projeto `sim/` gerenciado por `uv`, com `sim/.python-version`, `sim/pyproject.toml` e `sim/uv.lock` commitado. O pacote fica em `sim/src/neural_delta/`. Prefira o backend de build do próprio `uv` para não somar dependência.
2. Pacotes `track`, `vehicle`, `aero`, `driving`, `learning` e `telemetry`, cada um só com `__init__.py` vazio.
3. Pacote `platform` com:
   - **Configuração**, com `pydantic-settings`. Prefixo `ND_` e leitura do `.env` da pasta onde o comando roda. As variáveis são as do `.env.example` da raiz, e não entra nenhuma outra sem passar pela orquestradora:

     | Variável | Obrigatória | Tipo | Padrão |
     |---|---|---|---|
     | `ND_DATA_DIR` | Sim | Caminho | Nenhum |
     | `ND_MLFLOW_TRACKING_URI` | Sim | Texto não vazio | Nenhum |
     | `ND_LOG_LEVEL` | Não | `DEBUG`, `INFO`, `WARNING` ou `ERROR` | `INFO` |

   - **Logs** com `structlog`, em JSON, uma linha por evento na saída de erro, com `level`, `timestamp` em ISO 8601 UTC com sufixo `Z`, `event` e `run_id` quando houver execução ativa, ligado por contexto. Nada de variável de ambiente inteira, caminho da casa do usuário nem autor do commit no log.
   - **Registro de experimentos** com `mlflow`, conforme a ADR 0010. Um tipo imutável com os campos obrigatórios, e a função que abre a execução recusa o registro quando falta qualquer um, com erro que nomeia o campo. Nomes fixos, para o teste e para a revisão:

     | Campo | Onde vai no MLflow | Nome | Valor na 0.1.0 |
     |---|---|---|---|
     | Semente | Parâmetro | `seed` | O `--seed` recebido |
     | Hiperparâmetros | Parâmetros | o nome de cada um | Os do `smoke` |
     | Commit do git | Tag | `nd.git_commit` | `git rev-parse HEAD` |
     | Alteração não commitada | Tag | `nd.git_dirty` | `true` ou `false`, por `git status --porcelain` |
     | Hash do manifesto | Tag | `nd.data_manifest_sha256` | Ver o item do manifesto |
     | Edição do regulamento | Tag | `nd.regulation_edition` | `2026-C-Iss21`, constante com nome |
     | Versão do modelo físico | Tag | `nd.physics_model_version` | `none`, constante com nome |
     | Versão da geometria | Tag | `nd.geometry_version` | Só quando houver. Ausente na 0.1.0 |
     | Ambiente | Tags | `nd.env.python`, `nd.env.os` e `nd.env.<pacote>` | Versões de Python, do sistema e de `mlflow`, `structlog`, `pydantic-settings` e `typer`, por `importlib.metadata` |

     Sem git disponível, ou fora de um repositório, o commit falta e a execução é recusada, como qualquer outro campo obrigatório. O experimento do MLflow é criado com `artifact_location` dentro de `ND_DATA_DIR/mlflow/`, nunca em `mlruns/` na pasta corrente. O `smoke` não grava artefato, só parâmetros, tags e métricas.
   - **Manifesto de dados** em `ND_DATA_DIR/manifest.json`, no formato de `docs/contratos/data-manifest.schema.json`. Uma função adiciona um arquivo calculando o SHA-256 dos bytes e gravando fonte, URL, data do download em UTC e licença. Caminho repetido substitui a entrada. O hash do manifesto é o SHA-256 da serialização canônica descrita no schema: UTF-8, chaves ordenadas, sem espaço, entradas ordenadas por `path`. Manifesto ausente equivale ao manifesto vazio, calculado em memória, sem gravar arquivo. Não crie comando de linha para adicionar arquivo, porque nenhuma spec pede ainda.
4. Pacote `cli` com `typer`, comando de console `neural-delta`. Na 0.1.0 só existe `neural-delta experiment smoke --seed <n>`, com `--seed` inteiro maior ou igual a zero e obrigatório. O `smoke` faz um cálculo pequeno e determinístico a partir de `random.Random(seed)`, como uma estimativa de Monte Carlo com quantidade fixa de amostras, registra a execução e imprime o id da execução na saída padrão. Sem NumPy, que não está na lista de dependências.
5. Códigos de saída com nome: um para configuração inválida e outro para execução recusada por campo faltando. Configuração inválida sai antes de tudo, com um evento de log JSON `config_invalid` que diz o nome da variável, como `ND_DATA_DIR`, sem o valor.
6. Teste de arquitetura com `import-linter`, configurado no `pyproject.toml`:
   - contrato que proíbe `track`, `vehicle`, `aero` e `driving` de importar `platform`, `cli`, `learning`, `telemetry`, `mlflow`, `torch` e bibliotecas de rede, disco e nuvem, como `requests`, `httpx`, `urllib3`, `aiohttp`, `boto3`, `botocore` e `fastf1`, além dos módulos da biblioteca padrão de rede e disco, se o `import-linter` permitir;
   - contrato que proíbe os seis contextos e o `platform` de importar `cli`.
   Confirme no Context7 como o `import-linter` trata pacote externo não instalado e módulo da biblioteca padrão. Se ele não cobrir algum desses casos, não invente contorno: registre no relatório e consulte a orquestradora.
7. `sim/Dockerfile` e `sim/.dockerignore`, usados pelo `compose.yaml` da raiz nos serviços `mlflow` e `sim`. O contrato com o compose:
   - multi-stage, imagem base de Python com tag de versão e digest, igual à de `.python-version`, e o binário do `uv` copiado de imagem com tag e digest;
   - dependências instaladas com `uv sync --locked --no-dev`, num ambiente fora de `/workspace`, como `/opt/venv`, com o `bin` dele no `PATH`, porque o compose monta o repositório em `/workspace` e esconderia um `.venv` lá dentro;
   - `mlflow` e `neural-delta` executáveis no `PATH`;
   - `git` instalado com `--no-install-recommends` e `safe.directory` liberado para `/workspace` na configuração de sistema do git, para o commit ser lido com o repositório montado;
   - usuário não root com UID e GID 1000;
   - sem `CMD` obrigatório, já que o compose define o comando.
8. `.github/workflows/ci-python.yml`, com um único job de id `lint-test`, sem `name` próprio, para o check aparecer com esse nome exato. Dispara em `pull_request` e em `push` na `main`, sem filtro de caminho, porque check obrigatório que não roda trava o PR. `permissions: contents: read`. Passos em `sim/`: `uv sync --locked`, `ruff check .`, `ruff format --check .`, `pyright` e `pytest` com todos os marcadores. Ações com versão fixada.

## Regras que valem aqui
- Seções 4, 8, 14 e 19 do `AGENTS.md`. Sem comentário, sem docstring, sem número mágico, nomes em inglês, `snake_case`.
- `pyright` em modo strict no pacote e nos testes. Não desligue o strict. Supressão por linha só onde a biblioteca não tem tipo, com o motivo no relatório.
- `ruff` com linha de 120 colunas.
- Marcadores do pytest registrados com `--strict-markers`: `integration` para o que usa o MLflow com SQLite de verdade. O hook `Stop` roda só os testes sem `integration` e `e2e`, e o CI roda todos.
- Teste nunca escreve no `data/` real nem lê o `.env` real. Use `tmp_path` e `monkeypatch`.
- Testes organizados por funcionalidade, espelhando os pacotes.
- Dependências: só as da tabela da spec, mais `jsonschema` como dependência de desenvolvimento, para o teste do CA-08 validar o manifesto contra o schema. Qualquer outra, pare e consulte a orquestradora.
- Antes de escrever código que use uma biblioteca, consulte o Context7 na versão que você vai fixar: `uv`, `pydantic-settings`, `structlog`, `typer`, `mlflow`, `import-linter`, `pytest`, `pyright`, `ruff`, `jsonschema` e a ação `astral-sh/setup-uv`. Para o MLflow, confirme como abrir execução com SQLite local, como definir o `artifact_location` e se o `mlflow server` exige opção de host permitido quando roda em `0.0.0.0` dentro do contêiner.
- Versão do Python: a mais nova que todas as dependências acima suportam, conforme a ADR 0002. Registre no relatório de onde tirou isso.

## Critérios de aceite cobertos
| Id | O que você entrega |
|---|---|
| CA-01 | Parte: `sim/Dockerfile` que funciona nos serviços `mlflow` e `sim` do compose |
| CA-03 | Teste do pytest com `ND_` obrigatória faltando e com valor inválido, conferindo o código de saída e o nome da variável na mensagem |
| CA-04 | Teste de integração que roda o `smoke` contra um SQLite temporário e lê a execução, conferindo cada campo da tabela acima |
| CA-05 | Teste com a mesma semente duas vezes, métricas idênticas, e com sementes diferentes, métricas diferentes |
| CA-06 | Teste para cada campo obrigatório faltando, com a execução recusada e o campo nomeado no erro |
| CA-07 | Teste que captura a saída e confere que cada linha é JSON com `level`, `timestamp` UTC, `event` e `run_id` durante a execução |
| CA-08 | Teste que adiciona um arquivo, confere fonte, URL, data, licença e SHA-256, e valida o manifesto contra `docs/contratos/data-manifest.schema.json` com `jsonschema` |
| CA-09 | Teste que monta, em pasta temporária, um pacote com `vehicle` importando `mlflow`, roda o `import-linter` com os mesmos contratos e espera falha. E um teste que roda os contratos no pacote real e espera sucesso |
| CA-10 | Parte: os comandos de `sim/` abaixo passando |
| CA-11 | Parte: o job `lint-test` verde |
| CA-12 | Teste que roda `git ls-files data` na raiz do repositório e espera saída vazia |

## Verificação
Em `sim/`:
```
uv sync --locked
uv run ruff check .
uv run ruff format --check .
uv run pyright
uv run pytest
```
Na raiz, com o `.env` copiado do `.env.example`:
```
uv run --project sim neural-delta experiment smoke --seed 7
docker build -t neural-delta-sim sim
docker run --rm aquasec/trivy:<versão fixada> config sim
```
O Trivy de configuração é o mesmo que o `seguranca.yml` roda no PR, com severidade HIGH e CRITICAL. Rode antes para não descobrir no CI.

## Relatório
Feche em `docs/relatorio-sim.md` com:
- o que foi feito, por arquivo ou pacote;
- versão fixada de cada dependência, com a página do Context7 ou da documentação consultada;
- cada critério de aceite da tabela acima, com o comando rodado e a saída que comprova;
- desvios do handoff e o motivo;
- linhas prontas para `docs/referencias.md`, no formato da tabela de lá, uma por dependência nova, com data de consulta;
- o que ficou em aberto.
