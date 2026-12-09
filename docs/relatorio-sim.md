# Relatório, sim, spec 0.1.0

Handoff: `docs/handoff-sim.md`
Branch: `feature/alicerce-sim`, sem push e sem PR
Data: 2026-12-08
Código verificado: commit `3837e34`, já com as correções do code-review
Situação: escopo `sim` encerrado, menos um passo da verificação, bloqueado por permissão (pendência 1)

## Pendências para a orquestradora
1. **Verificação com o `.env` do exemplo não foi feita.** A regra de permissão `Read(./.env.*)` barra a leitura do `.env.example`, e o `cp .env.example .env` foi negado. Não criei o arquivo por outro caminho. Os valores do `.env.example` nunca foram lidos por esta sessão. Como foi uma negativa de permissão, o passo é do autor, para rodar ou autorizar, e não de outra sessão no lugar desta. Os comandos, na raiz:
   ```
   cp .env.example .env
   uv run --project sim neural-delta experiment smoke --seed 7
   docker compose up -d mlflow
   docker compose run --rm sim experiment smoke --seed 7
   ```
   Se sair com código 3, o log `config_invalid` diz a variável. Os dois motivos mais prováveis: `ND_LOG_LEVEL` só aceita os valores em maiúsculas (`info` é recusado), e uma variável obrigatória deixada em branco conta como ausente.
2. **`artifact_location` é um caminho absoluto de quem criou o experimento.** Criado no host, grava `file:///G:/...`. Criado no contêiner, `file:///workspace/...`. Um não enxerga os artefatos do outro. Na 0.1.0 não há artefato. A primeira spec que gravar um precisa decidir isso.
3. **`add_file` não recebe `season`, `event` nem `session`.** O manifesto lê e preserva esses campos, mas o handoff só pediu fonte, URL, data e licença. A ADR 0010 cita os três, então a spec que baixar dados precisa incluí-los.
4. **`.gitignore`:** rodar `lint-imports` à mão em `sim/` pode criar `.import_linter_cache/`. Os testes usam `--no-cache`. Vale acrescentar a linha.
5. **O contrato do manifesto ficou mais frouxo que o código.** O `data-manifest.schema.json` aceita `./a`, `a//b`, `a/` e fração de segundo em `downloaded_at`, e a unicidade de `path` só está na descrição. O `sim` agora recusa tudo isso. Não mexi no contrato. Decidido: a orquestradora aperta o schema para bater com o código e, depois da junção, roda os testes do `sim` contra ele.

## O que foi feito
| Caminho | Conteúdo |
|---|---|
| `sim/pyproject.toml`, `sim/uv.lock`, `sim/.python-version` | Projeto `uv` com backend `uv_build`, Python 3.14.10, ruff em 120 colunas, pyright strict, pytest com `--strict-markers` e os dois contratos do `import-linter` |
| `neural_delta/{track,vehicle,aero,driving,learning,telemetry}` | Só `__init__.py` vazio |
| `platform/config.py` | `ND_DATA_DIR`, `ND_MLFLOW_TRACKING_URI` e `ND_LOG_LEVEL`. Valor vazio conta como ausente, linha desconhecida no `.env` é ignorada e o erro carrega só nomes de variável |
| `platform/logs.py` | `structlog` em JSON na saída de erro. Log e aviso de biblioteca saem no mesmo formato, a partir de `WARNING`. A pasta do usuário vira `~` |
| `platform/data_manifest.py` | Leitura, serialização canônica, hash e `add_file` |
| `platform/provenance.py` | Commit, alteração não commitada e versões do ambiente |
| `platform/experiments.py` | `ExperimentRecord` imutável, recusa antes de tocar no MLflow, execução por `MlflowClient`, que não grava usuário nem origem |
| `cli/app.py`, `cli/smoke.py` | `neural-delta experiment smoke --seed <n>`, com estimativa de Monte Carlo de 10 000 amostras e as métricas `pi_estimate` e `mean_squared_radius` |
| `sim/tests/` | 69 testes, em `platform`, `cli`, `architecture` e `repository` |
| `sim/Dockerfile`, `sim/.dockerignore` | Multi-stage, imagens com digest, `/opt/venv`, `git` com `safe.directory`, usuário 1000 |
| `.github/workflows/ci-python.yml` | Job `lint-test` |

Códigos de saída, nomeados em `ExitCode`: `1` erro inesperado, `2` erro de uso da linha de comando, `3` configuração inválida, `4` execução recusada.

O marcador `e2e` também está registrado, sem teste ainda. O comando do hook `Stop` usa `-m "not integration and not e2e"`, e o `--strict-markers` recusava a expressão com código 4.

## Correções do code-review
Quatro ajustes pedidos pela orquestradora, um commit cada: três do `/code-review` e um da decisão sobre o resultado. Em todos, o teste foi escrito primeiro e visto falhar. Nenhum usa mock: o MLflow roda com SQLite de verdade.

### 1. Experimento apagado (`1d3df99`)
O `smoke` agora recusa a execução com o evento `experiment_deleted`, o nome do experimento e o código `4` (`RUN_REJECTED`). Não restaura nem cria execução.

Antes da correção:
```
E   assert 1 == <ExitCode.RUN_REJECTED: 4>
E    +  where 1 = <Result MlflowException("The experiment 1 must be in the 'active' state. Current state is deleted.")>.exit_code
```
Fluxo real na raiz, com `mlflow experiments delete` e `restore` no mesmo banco:
```
{"experiment": "smoke", "event": "experiment_deleted", "level": "error", "timestamp": "2026-12-08T23:39:55.726387Z"}
exit 4
Experiment with id 1 has been restored.
exit 0
```
Para recuperar, com `MLFLOW_TRACKING_URI` apontando para o mesmo banco: `mlflow experiments search --view deleted_only` mostra o id, e `mlflow experiments restore --experiment-id <id>` restaura.

### 2. Manifesto não canônico (`ddf73ba`)
`schema_version` e `files` são obrigatórios na leitura. O manifesto ausente continua igual ao vazio, criado no código. São recusados `path` repetido, `path` com segmento vazio ou `.` (`./a`, `a//b`, `a/`, `.`) e `downloaded_at` que não seja uma data real. O caso que de fato mudava o hash era o `path` repetido: a ordenação por `path` é estável, então a ordem do arquivo passava para o hash.

Antes da correção, os 14 casos de `test_manifest_that_is_not_canonical_is_refused` falharam, ou seja, todos eram aceitos (`14 failed, 7 passed`).

Escolhas além do pedido, aceitas pela orquestradora:
- Duas outras entradas que o schema recusa e o modelo aceitava: `"season": "2026"`, como texto, e campo opcional com `null`. Agora são recusadas.
- `downloaded_at` só vale no formato que o `add_file` grava, `AAAA-MM-DDTHH:MM:SSZ`, para haver uma única escrita de cada instante. Fração de segundo é recusada, embora o schema aceite (pendência 5).

### 3. Falha ao encerrar a execução (`4a6b962`)
Se o corpo falha e o `set_terminated` também, a falha do encerramento vira o evento `run_termination_failed`, com o `run_id`, e a exceção original segue. Se o corpo termina bem e o `set_terminated` falha, a exceção dele sobe, porque engolir isso daria saída `0` para uma execução presa em `RUNNING`.

Antes da correção, a `MlflowException` do encerramento encobria a `ZeroDivisionError` do corpo. O teste faz o encerramento falhar de verdade, apagando a execução durante o corpo.

### 4. Manifesto inválido recusa a execução (`3837e34`)
Um `manifest.json` que não passa na leitura agora faz o `smoke` sair com `4` (`RUN_REJECTED`) e o evento `manifest_invalid`, sem abrir execução. O campo `problems` diz onde e por quê, como `schema_version: Field required`. Vale para conteúdo recusado pelo modelo, texto que não é JSON e bytes que não são UTF-8.

Antes da correção, os três casos saíam com `1` (`3 failed`). Fluxo real na raiz, com `data/manifest.json` contendo `{}`:
```
{"problems": ["schema_version: Field required", "files: Field required"], "event": "manifest_invalid", "level": "error", "timestamp": "2026-12-08T23:59:26.742461Z"}
exit 4
```

## Versões fixadas
| Dependência | Versão | Documentação consultada |
|---|---|---|
| Python | 3.14.10 | Ver abaixo |
| uv e uv_build | 0.13.13 | Context7 `/astral-sh/uv`, `build-backend.md` e `docker.md` |
| mlflow | 3.18.0 | Context7 `/websites/mlflow` (tracking API, variáveis de ambiente, telemetria) e `/websites/mlflow_self-hosting` (rede) |
| pydantic | 2.14.4 | Context7 `/pydantic/pydantic`, v2.14.1, a mais próxima indexada. Consultada na revisão, depois do código escrito |
| pydantic-settings | 2.16.4 | Context7 `/pydantic/pydantic-settings`, v2.16.2, a mais próxima indexada |
| structlog | 26.1.0 | Context7 `/websites/structlog_en_stable` |
| typer | 0.29.3 | Context7 `/websites/typer_tiangolo` |
| import-linter | 2.17 | Context7 `/import-linter/import-linter`, v2.17 |
| pytest | 9.2.0 | Context7 `/websites/pytest_en_stable` |
| pyright | 1.1.414 | Context7 `/microsoft/pyright`, 1.1.414 |
| ruff | 0.17.6 | Context7 `/websites/astral_sh_ruff` |
| jsonschema | 4.26.0 | Context7 `/python-jsonschema/jsonschema`, v4.26.0 |
| astral-sh/setup-uv | v10.4.2, por SHA | Context7 `/astral-sh/setup-uv` |
| actions/checkout | v7.0.1, por SHA | Release no GitHub |
| Trivy (verificação local) | 0.77.0 | Release no GitHub |

**Python 3.14.10:** decisão do autor na revisão, conforme a ADR 0002, porque o Gymnasium, que a ADR cita, declara suporte só até a 3.14. A 3.14.10 é a patch mais nova na imagem oficial (`python:3.14.10-slim-trixie`) e no `uv`. A troca acrescentou ao lock o `lazy-importer` 0.1.0, que o `importlib-metadata`, vindo do MLflow, só pede abaixo da 3.15. Nenhuma outra versão de pacote mudou.

O `ruff format` não alterou arquivo com o alvo novo. A forma `except A, B:`, sem parênteses (PEP 758), vale desde a 3.14.

**Perguntas do handoff sobre bibliotecas:**
- `import-linter` cobre pacote externo não instalado e módulo da biblioteca padrão. Testado antes de escrever o contrato: `torch`, `socket`, `urllib.request`, `pathlib`, `sqlite3` dentro de função e `mlflow` sob `TYPE_CHECKING` foram todos detectados.
- MLflow com SQLite local: `MlflowClient(tracking_uri=...)` e `create_experiment(artifact_location=...)`. Nenhum `mlruns/` na pasta corrente.
- `mlflow server --host 0.0.0.0` não precisa de `--allowed-hosts` para acesso por `localhost`. O padrão aceita `localhost` e IPs privados, e a resposta foi 200.

## Critérios de aceite

### Verificação completa em `sim/`
```
$ uv sync --locked
Resolved 114 packages in 1ms
Checked 113 packages in 12ms
$ uv run ruff check .
All checks passed!
$ uv run ruff format --check .
26 files already formatted
$ uv run pyright
0 errors, 0 warnings, 0 informations
$ uv run pytest
69 passed, 1 warning in 47.44s
$ uv run --frozen pytest -q -x -m "not integration and not e2e"     (comando do hook Stop)
55 passed, 14 deselected in 6.74s
```
O aviso é um `SADeprecationWarning` de dentro do próprio MLflow.

### Por critério
Linhas de `uv run pytest -v`, agrupadas por critério.

**CA-03**, configuração faltando ou inválida:
```
cli/test_config_exit.py::test_missing_or_invalid_variable_exits_naming_it[ND_DATA_DIR-None] PASSED
cli/test_config_exit.py::test_missing_or_invalid_variable_exits_naming_it[ND_MLFLOW_TRACKING_URI-None] PASSED
cli/test_config_exit.py::test_missing_or_invalid_variable_exits_naming_it[ND_LOG_LEVEL-invalid-level-value] PASSED
cli/test_config_exit.py::test_absent_or_negative_seed_is_a_usage_error[arguments0] PASSED
cli/test_config_exit.py::test_absent_or_negative_seed_is_a_usage_error[arguments1] PASSED
platform/test_config.py::test_required_variables_present_loads_settings_with_info_level PASSED
platform/test_config.py::test_required_variable_missing_names_it[ND_DATA_DIR] PASSED
platform/test_config.py::test_required_variable_missing_names_it[ND_MLFLOW_TRACKING_URI] PASSED
platform/test_config.py::test_invalid_value_names_the_variable_without_the_value[ND_DATA_DIR-] PASSED
platform/test_config.py::test_invalid_value_names_the_variable_without_the_value[ND_MLFLOW_TRACKING_URI-   ] PASSED
platform/test_config.py::test_invalid_value_names_the_variable_without_the_value[ND_LOG_LEVEL-verbose] PASSED
platform/test_config.py::test_env_file_in_working_directory_is_read_and_unknown_entries_are_ignored PASSED
```
**CA-04**, campos da execução:
```
cli/test_smoke_command.py::test_smoke_records_every_required_field PASSED
cli/test_smoke_command.py::test_artifacts_are_kept_inside_the_data_directory PASSED
cli/test_smoke_command.py::test_uncommitted_change_is_recorded_as_dirty PASSED
platform/test_experiments.py::test_error_during_the_run_marks_it_as_failed PASSED
cli/test_smoke_command.py::test_deleted_experiment_refuses_the_run_without_restoring_it PASSED
platform/test_experiments.py::test_failure_to_terminate_is_logged_and_keeps_the_original_error PASSED
platform/test_experiments.py::test_failure_to_terminate_a_successful_run_is_raised PASSED
```
**CA-05**, reprodutibilidade:
```
cli/test_smoke_metrics.py::test_same_seed_gives_identical_metrics PASSED
cli/test_smoke_metrics.py::test_different_seeds_give_different_metrics PASSED
cli/test_smoke_command.py::test_recorded_metrics_depend_only_on_the_seed PASSED
```
**CA-06**, recusa por campo faltando:
```
platform/test_experiments.py::test_record_with_zero_seed_clean_tree_and_no_geometry_is_complete PASSED
platform/test_experiments.py::test_missing_required_field_refuses_the_run_and_names_it[seed] PASSED
platform/test_experiments.py::test_missing_required_field_refuses_the_run_and_names_it[hyperparameters] PASSED
platform/test_experiments.py::test_missing_required_field_refuses_the_run_and_names_it[git_commit] PASSED
platform/test_experiments.py::test_missing_required_field_refuses_the_run_and_names_it[git_dirty] PASSED
platform/test_experiments.py::test_missing_required_field_refuses_the_run_and_names_it[data_manifest_sha256] PASSED
platform/test_experiments.py::test_missing_required_field_refuses_the_run_and_names_it[environment] PASSED
platform/test_experiments.py::test_missing_required_field_refuses_the_run_and_names_it[regulation_edition] PASSED
platform/test_experiments.py::test_missing_required_field_refuses_the_run_and_names_it[physics_model_version] PASSED
cli/test_smoke_command.py::test_outside_a_git_repository_the_run_is_refused PASSED
```
**CA-07**, logs em JSON. O primeiro teste roda em subprocesso, sem variável `MLFLOW_*` herdada. Foi conferido pelo avesso: sem `MLFLOW_CONFIGURE_LOGGING=false`, falha com `JSONDecodeError`.
```
cli/test_smoke_command.py::test_every_log_line_is_json_and_carries_the_run_id_during_the_run PASSED
cli/test_smoke_command.py::test_unexpected_failure_is_still_logged_as_json PASSED
platform/test_logs.py::test_event_is_one_json_line_with_level_and_utc_timestamp PASSED
platform/test_logs.py::test_library_records_and_warnings_are_json_and_carry_the_run_id PASSED
platform/test_logs.py::test_library_information_records_are_dropped_as_noise PASSED
platform/test_logs.py::test_home_directory_never_appears_in_output PASSED
```
**CA-08**, manifesto de dados:
```
platform/test_data_manifest.py::test_added_file_is_recorded_with_origin_and_hash_and_matches_the_contract PASSED
platform/test_data_manifest.py::test_repeated_path_replaces_the_entry PASSED
platform/test_data_manifest.py::test_absent_manifest_hashes_as_the_empty_manifest_without_writing_it PASSED
platform/test_data_manifest.py::test_hash_does_not_depend_on_layout_or_entry_order PASSED
platform/test_data_manifest.py::test_file_outside_the_data_directory_is_refused PASSED
platform/test_data_manifest.py::test_download_time_without_time_zone_is_refused PASSED
platform/test_data_manifest.py::test_manifest_that_is_not_canonical_is_refused[empty object] PASSED
platform/test_data_manifest.py::test_manifest_that_is_not_canonical_is_refused[without files] PASSED
platform/test_data_manifest.py::test_manifest_that_is_not_canonical_is_refused[without schema version] PASSED
platform/test_data_manifest.py::test_manifest_that_is_not_canonical_is_refused[repeated path] PASSED
platform/test_data_manifest.py::test_manifest_that_is_not_canonical_is_refused[path starting with dot] PASSED
platform/test_data_manifest.py::test_manifest_that_is_not_canonical_is_refused[path with dot segment] PASSED
platform/test_data_manifest.py::test_manifest_that_is_not_canonical_is_refused[path with double slash] PASSED
platform/test_data_manifest.py::test_manifest_that_is_not_canonical_is_refused[path ending with slash] PASSED
platform/test_data_manifest.py::test_manifest_that_is_not_canonical_is_refused[path of the data directory] PASSED
platform/test_data_manifest.py::test_manifest_that_is_not_canonical_is_refused[time that is not a date] PASSED
platform/test_data_manifest.py::test_manifest_that_is_not_canonical_is_refused[time with impossible month] PASSED
platform/test_data_manifest.py::test_manifest_that_is_not_canonical_is_refused[time without zero padding] PASSED
platform/test_data_manifest.py::test_manifest_that_is_not_canonical_is_refused[season as text] PASSED
platform/test_data_manifest.py::test_manifest_that_is_not_canonical_is_refused[null optional field] PASSED
platform/test_data_manifest.py::test_two_manifests_with_the_same_entries_in_another_order_have_the_same_hash PASSED
cli/test_smoke_command.py::test_invalid_manifest_refuses_the_run_without_opening_it[empty object] PASSED
cli/test_smoke_command.py::test_invalid_manifest_refuses_the_run_without_opening_it[not json] PASSED
cli/test_smoke_command.py::test_invalid_manifest_refuses_the_run_without_opening_it[not utf-8] PASSED
```
**CA-09**, teste de arquitetura:
```
architecture/test_import_contracts.py::test_real_package_keeps_every_contract PASSED
architecture/test_import_contracts.py::test_forbidden_import_breaks_the_contract[vehicle-import mlflow-neural_delta.vehicle -> mlflow] PASSED
architecture/test_import_contracts.py::test_forbidden_import_breaks_the_contract[track-import torch-neural_delta.track -> torch] PASSED
architecture/test_import_contracts.py::test_forbidden_import_breaks_the_contract[aero-from urllib.request import urlopen-neural_delta.aero -> urllib] PASSED
architecture/test_import_contracts.py::test_forbidden_import_breaks_the_contract[driving-from neural_delta import platform-neural_delta.driving -> neural_delta.platform] PASSED
architecture/test_import_contracts.py::test_forbidden_import_breaks_the_contract[telemetry-from neural_delta import cli-neural_delta.telemetry -> neural_delta.cli] PASSED
```
**CA-12**, nada de `data/` no git:
```
repository/test_data_is_not_tracked.py::test_no_file_under_data_is_tracked_by_git PASSED
```

### CA-01, parte do `sim/`
`docker build -t neural-delta-sim sim` conclui, repetido no `3837e34`. O `Dockerfile` não mudou desde o `30be8a5`, onde foram feitas as conferências abaixo. Dentro da imagem:
```
$ docker run --rm neural-delta-sim id
uid=1000(neural) gid=1000(neural) groups=1000(neural)
$ docker run --rm neural-delta-sim python --version
Python 3.14.10
$ docker run --rm neural-delta-sim mlflow --version
mlflow, version 3.18.0
$ docker run --rm neural-delta-sim neural-delta experiment smoke --seed 7     (sem configuração, saída 3)
{"variables": ["ND_DATA_DIR", "ND_MLFLOW_TRACKING_URI"], "event": "config_invalid", "level": "error", ...}
```
Os serviços do compose foram reproduzidos com `docker run`, não com `docker compose`, por causa da pendência 1, no commit `30be8a5`: mesmo comando, mesma montagem em `/workspace` sobre um clone de verdade, e as variáveis `ND_DATA_DIR=data` e `ND_MLFLOW_TRACKING_URI=sqlite:///data/mlflow/mlflow.db`, escolhidas por mim.
```
ui 200
health 200
{"experiment": "smoke", "seed": 7, "event": "run_started", "run_id": "81e934194c4949429a8410946013dcbd", ...}
{"metrics": {"pi_estimate": 3.1496, "mean_squared_radius": 0.6626008032946438}, "event": "run_finished", ...}
```
A execução lida pela API do servidor tem `nd.git_commit` igual ao commit do clone, `nd.git_dirty` igual a `false`, `nd.env.python` igual a `3.14.10` e `nd.env.os` Linux. O servidor não criou nada fora de `data/`.

Um worktree não serve para esse teste: o `.git` dele aponta para um caminho que não existe no contêiner, e a execução é recusada.

### Comando na raiz
Com as mesmas duas variáveis passadas direto, no commit `3837e34`:
```
$ uv run --project sim neural-delta experiment smoke --seed 7
{"experiment": "smoke", "seed": 7, "event": "run_started", "run_id": "ed10d1025c3f443b828a88195342a0f0", "level": "info", "timestamp": "2026-12-08T23:59:36.726735Z"}
{"metrics": {"pi_estimate": 3.1496, "mean_squared_radius": 0.6626008032946438}, "event": "run_finished", "run_id": "ed10d1025c3f443b828a88195342a0f0", "level": "info", "timestamp": "2026-12-08T23:59:36.768204Z"}
ed10d1025c3f443b828a88195342a0f0
```
As métricas são idênticas no Windows e no Linux.

### CA-10 e CA-11, parte do `sim/`
O job não rodou no GitHub, porque não há push. Reproduzi os passos num contêiner Linux descartável (Python 3.14.10, uv 0.13.13, `CI=true`) sobre um clone do commit `3837e34`: ruff e pyright limpos e `69 passed`.

### Trivy
```
$ trivy config --severity HIGH,CRITICAL --exit-code 1 sim
Dockerfile   dockerfile   0 misconfigurations
$ trivy fs --scanners vuln,secret,misconfig --severity HIGH,CRITICAL --ignore-unfixed --exit-code 1 --skip-dirs sim/.venv sim
uv.lock      uv           0 vulnerabilities
Dockerfile   dockerfile   0 misconfigurations
```
Imagem `aquasec/trivy:0.77.0@sha256:6c905f47039ccead7e05e9c452b9a880e02d5a410d7eb6b70fa71fd9f7f54a36`. O `config` foi repetido no `3837e34`. O `fs` é do `ddf73ba`, e o lock não mudou desde então.

## Desvios e limites
**Desvios do handoff:**
- Compose reproduzido com `docker run` e comando da raiz sem `.env`, pelo motivo da pendência 1.

**Decidido na revisão da orquestradora:**
- Python 3.14, conforme a ADR 0002.
- `pydantic` declarado em `dependencies`, na versão que já estava no lock.
- Variáveis do MLflow fixadas no código, aceitas: `MLFLOW_DISABLE_TELEMETRY=true` (também no Dockerfile, para o servidor), `MLFLOW_CONFIGURE_LOGGING=false` e `MLFLOW_DISABLE_AGENT_HINT=1`. Não são configuração do projeto nem entram no `.env.example`. Sem as duas últimas o CA-07 falha, porque o MLflow escreve texto puro na saída de erro, com caminho da pasta do usuário. A primeira impede o envio de dados de uso para fora.

**Escolhas que o handoff não cobria:**
- Biblioteca só registra a partir de `WARNING`. Em `INFO`, as migrações do Alembic geravam dezenas de linhas a cada banco novo.
- Erro inesperado é registrado como `command_failed`, com a exceção no JSON, em vez de um traceback em texto.
- No workflow, `persist-credentials: false`.

**Supressão do pyright:** uma, `reportUnknownMemberType` na chamada `Draft202012Validator.validate` em `test_data_manifest.py`, porque o tipo publicado do `jsonschema` é incompleto nesse método.

**Limites conhecidos:**
- O `import-linter` só vê `import`. Não pega `open()` embutido nem import dinâmico. `logging` não está na lista proibida, que cobre rede, disco e nuvem. Proibir `urllib` proíbe também o `urllib.parse`, porque o contrato trabalha com o pacote raiz externo.
- O `jsonschema` sem extras não valida `format`, então `uri` e `date-time` passam por ele. Os `pattern` do schema (`^https?://` e `Z$`) são validados. Não acrescentei o extra, que traria dependência nova.
- Os logs do `mlflow server` seguem o formato do próprio MLflow. O CA-07 vale para a linha de comando.
- A imagem tem cerca de 1,5 GB, por causa das dependências do pacote `mlflow` completo.
- As tags de ambiente seguem a lista do handoff, que não inclui o `pydantic`, agora dependência direta.
## Linhas para `docs/referencias.md`
| Item | Onde é usado | Referência pública | Licença | Consultado em |
|---|---|---|---|---|
| Python 3.14 | `sim/`, linguagem e imagem base | https://docs.python.org/3.14/ e https://hub.docker.com/_/python | PSF-2.0 | 2026-12-08 |
| uv e uv_build 0.13.13 | `sim/`, dependências, lockfile, build e imagem Docker | https://docs.astral.sh/uv/ | MIT ou Apache-2.0 | 2026-12-08 |
| ruff 0.17.6 | `sim/`, lint e formatação | https://docs.astral.sh/ruff/ | MIT | 2026-12-08 |
| pyright 1.1.414 | `sim/`, tipos em modo strict | https://github.com/microsoft/pyright/blob/1.1.414/docs/configuration.md | MIT | 2026-12-08 |
| pytest 9.2.0 | `sim/`, testes | https://docs.pytest.org/en/stable/ | MIT | 2026-12-08 |
| import-linter 2.17 | `sim/`, teste de arquitetura | https://github.com/import-linter/import-linter/tree/v2.17/docs | BSD-2-Clause | 2026-12-08 |
| Pydantic 2.14.4 | `platform`, validação da configuração e do manifesto | https://github.com/pydantic/pydantic/tree/v2.14.1/docs | MIT | 2026-12-08 |
| pydantic-settings 2.16.4 | `platform`, configuração por variável de ambiente | https://github.com/pydantic/pydantic-settings/blob/v2.16.2/docs/index.md | MIT | 2026-12-08 |
| structlog 26.1.0 | `platform`, logs em JSON | https://www.structlog.org/en/stable/ | MIT ou Apache-2.0 | 2026-12-08 |
| Typer 0.29.3 | `cli`, linha de comando | https://typer.tiangolo.com/ | MIT | 2026-12-08 |
| MLflow 3.18.0 | `platform`, experimentos, e serviço `mlflow` do compose | https://mlflow.org/docs/latest/ | Apache-2.0 | 2026-12-08 |
| jsonschema 4.26.0 | `sim/`, teste do manifesto contra o contrato | https://github.com/python-jsonschema/jsonschema/tree/v4.26.0/docs | MIT | 2026-12-08 |
| Git | Imagem do `sim`, leitura do commit | https://git-scm.com/docs | GPL-2.0 | 2026-12-08 |
| astral-sh/setup-uv v10.4.2 | `ci-python.yml` | https://github.com/astral-sh/setup-uv | MIT | 2026-12-08 |
| actions/checkout v7.0.1 | `ci-python.yml` | https://github.com/actions/checkout | MIT | 2026-12-08 |
| Método de Monte Carlo para estimar pi | `cli`, cálculo do `smoke` | Metropolis e Ulam, The Monte Carlo Method, JASA 44(247), 1949, https://doi.org/10.1080/01621459.1949.10483310 | Artigo publicado | 2026-12-08 |

## Em aberto
As cinco pendências do topo. Além delas: o job `lint-test` verde no PR (CA-11) e o `docker compose up` completo num clone limpo (CA-01), que dependem da junção com o escopo web.
