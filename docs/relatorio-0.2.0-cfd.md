# Relatório da spec 0.2.0, `cfd/` e `infra/`

Sessão implementadora da CFD, branch `feature/simulacao-aerodinamica-cfd`. Nada foi executado na AWS.

## Estado no fechamento da retomada, 2026-12-09
**Último commit de código:** `10ce3d1`. Este relatório é o commit seguinte. Nada foi executado na AWS.

**Correção depois da primeira execução na AWS, 2026-12-09:** o `up` em spot falhou no `apply` porque a EC2 não aceita modificar `instance_initiated_shutdown_behavior` em instância spot. O `6c4b6a7` passa a enviar o atributo só no sob demanda (`null` no spot, `terminate` no sob demanda), com o teste `infra/tests/shutdown_behavior.tftest.hcl`, rodado por `terraform test` com provedor simulado, sem tocar na conta, e por `infra/tests/test_shutdown_behavior.py`. Com o código antigo o teste do spot falha. O runbook ganhou o login com perfil nomeado e o registro de que a primeira execução entrou como root. As frases "Nada foi executado na AWS" deste relatório valem só até essa execução. A documentação da AWS não traz uma frase que diga que uma instância spot one-time termina, e não para, quando o SO desliga. O que ela traz é indireto: o atributo `InstanceInitiatedShutdownBehavior` só vale para o desligamento feito dentro do SO (https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/Using_ChangingInstanceInitiatedShutdownBehavior.html), e parar uma instância spot na interrupção exige solicitação `persistent` ("The Spot Instance request type must be `persistent`", https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/interruption-behavior.html), que é sobre a interrupção e não sobre o desligamento pelo SO. A evidência de que o spot daqui termina é a leitura do atributo real da instância, `terminate`, feita pela orquestradora com `describe-instance-attribute`, e ela segue sem confirmação direta na documentação.

**Verificação da correção, `infra/`, no estado `c0ab6ea`:** `ruff check` e `ruff format` limpos, `pyright` com 0 erros, `pytest` com 32 aprovados (27 de unidade e 5 de integração, os 4 com Docker e o do Terraform, 161 s), `terraform test` com 2 aprovados e `fmt -check` e `validate` ok. `trivy` 0.70.0 por digest, `config` e `fs`, saída 0. `gitleaks git` no intervalo `2d76c97..feature/simulacao-aerodinamica-cfd` escaneou 3 commits, sem vazamento, e `gitleaks dir` nos arquivos de `docs/` sem vazamento. Em `infra/`, o `gitleaks dir` acusou 19 `generic-api-key`, todos dentro de `.venv`, que não é versionado. O CI só roda `sim/`, então nem os testes de `infra/` nem o teste novo rodam lá. Esse teste prova que o plano leva `null` no spot e `terminate` no sob demanda, não as chamadas que o provedor faz à EC2.

**CA-05 reprovado na `standard` real, 2026-12-09:** a oscilação dos coeficientes e o platô dos resíduos não têm correção numérica legítima. A investigação, as variantes, a proposta de critério para a spec 0.2.1 e o custo estão em CA-05, a standard real reprova, e a investigação da oscilação. O caso oficial não foi alterado.

**Commits desta retomada**
| Commit | O que fez |
|---|---|
| `bdbaa8b` | `maxBoundarySkewness 4` no `meshQualityDict`, o limite que o `checkMesh` cobra |
| `b6d91e6` | O executor falha se o `snappyHexMesh` parar no limite global de células |
| `f185ce7` | Margens das caixas de refinamento e deslocamento do `locationInMesh` com nome em `settings.py` |
| `6d2cf47` | Volume de 100 GB com fonte única, enviado do comando de custo ao Terraform |
| `beec9f9` | `status` e `leftovers` mostram a conta e o papel consultados |
| `4b1962b` | Saída de exemplo regenerada |
| `5c32351` | Instância c7a.16xlarge, núcleos lidos do tipo da instância, estimativa nova, cota e orçamento no runbook |
| `c9e8530` | Spot em um `up` só, sob demanda um `up` por modo e malha, com teto de horas calculado para a execução |
| `10ce3d1` | Host falso no repositório e testes de integração do script da instância, desligamento de reserva no `finish` e memória no log |

**Causa das faces assimétricas.** A imagem herda `maxBoundarySkewness 20` de `etc/caseDicts/meshQualityDict` e o `checkMesh` reprova acima de 4. Com o limite em 4 o `snappyHexMesh` passou a respeitá-lo na borda e as faces do assoalho em Z perto de 0,072 sumiram, nos dois modos e nas duas malhas. Na 1.0.0, `coarse`: CORNER_MODE 3,9993 e STRAIGHT_MODE 3,6713, ambos `Mesh OK.`. A assimetria do CORNER_MODE fica colada no limite de 4, porque é o `snappyHexMesh` que a segura ali. O limite do `checkMesh` não foi mudado.

**Não fecha ainda:** a malha `standard` na geometria 1.0.2. A orquestradora decidiu não repetir a `standard` localmente. Ela vai ser verificada pelo próprio runner na AWS, que para antes do solver se o `checkMesh` falhar, como descrito no runbook, seção 3.

**Sem passos de AWS.** Cota de vCPU e conferência do orçamento estão só documentadas no runbook. Segundo a orquestradora, o autor pediu o aumento para 64 vCPUs em spot e em sob demanda, com os pedidos em `PENDING` na hora da mensagem. Não conferi na conta.

**Execução interrompida por memória.** Ao rodar a `standard` na 1.0.2, o Claude Code encerrou o meu script de fundo porque a máquina estava com 1,1 GB livres de 15,9 GB. O script parou, o contêiner dele continuou. Encerrei esse contêiner (`5dfc344b4cda`) e apaguei o volume `ndcfd-ca03-CORNER_MODE-standard`. Os dois pares `coarse` da sequência já tinham terminado e foram colhidos. A `standard` na 1.0.2 não foi repetida. O contêiner `d9bf61ec2ad9` de outra sessão, citado no relatório anterior, não aparece mais em `docker ps`.

**Máquina local ao fim:** nenhum contêiner nem volume `ndcfd-*` meu ativo. As prévias e testes usaram a imagem `neural-delta-cfd` e arquivos no scratchpad da sessão, fora do repositório.

## Spec 0.2.1, tarefas da cfd, 2026-12-09
Itens 1, 2, 3, 4 e 5 da spec, sem nada na AWS e sem push. Os commits estão em `feature/simulacao-aerodinamica-cfd`.

| Commit | O que fez |
|---|---|
| `96472c0` | `standard` e `fine` com 7000 iterações em `MESH_LEVELS`, e o estimador recalibrado com a medição na instância |
| `7fefa03` | O executor ignora resultado e checkpoint de outra configuração do caso (`--case-configuration`) |
| `9c26bb7` | O Terraform calcula a chave e o script da instância a usa no resultado e no checkpoint |
| `e38f379` | Scripts do diagnóstico em `cfd/diagnostics/`, com README |
| `a648b80` | Runbook: estimativa medida, fluxo sob demanda por par e sequência completa de credenciais |

**Item 1, iterações e estimador.** `standard` e `fine` passam de 2000 para 7000. A `coarse` continua em 300: a spec diz "todas as malhas", mas ela nunca teve 2000, é a malha dos testes. O estimador (`infra/nd_cloud/pricing.py`) deixou de supor eficiência paralela e passou a escalar a medição da instância: 0,446 s por iteração e 216 s de `snappyHexMesh` para 3.757.970 células e 64 núcleos. Com o preço de US$ 3,2845 por hora (mais IPv4 e disco): `standard` 1,18 h, US$ 3,89, teto de 2 h. `fine` 2,06 h, US$ 6,80, teto de 3 h, então ela cabe no teto sem aviso. Os três pares, um `up` cada, dão 4,42 h e US$ 14,58. A tabela da spec dá 1,1 h e US$ 3,6 para a `standard` porque não conta os 216 s de malha nem os 0,25 h de preparação. A `fine` cai na faixa de 2,0 a 2,3 h da spec. O tempo da `fine` supõe tempo por iteração proporcional às células e ainda não foi medido. Testes novos: `test_estimates_stay_coherent_with_the_cost_table_of_the_spec` e `test_iterations_of_the_estimator_follow_the_mesh_levels_of_the_case`, que lê `settings.py` e falha se o estimador e o caso divergirem.

**Item 2, mecanismo escolhido: chave da configuração do caso.** A chave é `sha256` dos arquivos-fonte que o Terraform já envia ao bucket (nome e `md5` de cada arquivo de `cfd/case` e do executor, a lista `local.source_files`), calculada em `infra/compute.tf` e exposta como saída `case_configuration`. Qualquer mudança no caso, em `MESH_LEVELS` ou no executor muda a chave. O layout `results/<geometria>/<modo>/<malha>/result.tar.gz` **não mudou**, e o pós-processamento da simulação continua lendo o mesmo caminho.
- Resultado: o script da instância grava a chave como metadado do objeto S3 (`case-configuration`) no `aws s3 cp` do resultado, e antes de pular o par compara o metadado de `head-object` com a chave atual. Metadado ausente (resultado antigo) ou diferente conta como resultado de outra configuração: o par roda de novo, o log diz `has a result of another case configuration, ignoring it` e o objeto é sobrescrito. Dentro do executor, o `case-meta.json` ganhou o campo `case_configuration`, e o `execute` só devolve um `result.tar.gz` local se o campo bater.
- Checkpoint: um arquivo `case-configuration.txt` fica junto de `mesh.tar` na pasta de checkpoint e vai ao bucket pelo mesmo `sync`. O `execute` só retoma se o marcador existir e for igual à chave. Caso contrário apaga a pasta de checkpoint inteira (inclusive `state-*.tar`), registra `ignoring the checkpoint of another case configuration` e refaz a malha. Sem marcador, não retoma.
- Efeito nos arquivos que já estão no bucket (`results/1.0.2/{CORNER,STRAIGHT}_MODE/standard/` e os checkpoints da `standard` da curva): nenhum tem a chave, então nenhum é reaproveitado. Eles são sobrescritos pela execução nova, e o `sync --delete` de checkpoint tira os arquivos velhos.
- `cfd/OUTPUT.md` ganhou o campo `case_configuration` do `case-meta.json` e a opção `--case-configuration`. Fora da AWS a opção é opcional, com valor vazio. O formato do `case_configuration` é o hexadecimal de 64 caracteres do `sha256`, sem prefixo. O `case-meta.json` de execuções anteriores não tem o campo.
- Testes: `cfd/tests/test_configuration.py` (8) e cinco casos novos em `cfd/tests/test_run.py` (mesma chave retoma, outra chave ignora e descarta antes de refazer a malha, sem marcador ignora, resultado com a mesma chave não roda nada, resultado com outra chave roda de novo). Mutação: com a verificação do checkpoint removida, dois testes falham, e com a do resultado removida, um falha. No script da instância, três cenários de integração novos com o `aws` falso estendido (metadado de objeto e cópia de arquivo mais novo): resultado da mesma chave não roda de novo, resultado de outra chave é ignorado e substituído, e checkpoint de outra chave é ignorado enquanto o da mesma retoma (`resuming from iteration`).
- O `bin/` está no `.gitignore` da raiz, então `infra/tests/host/bin/` (os falsos de `aws`, `docker`, `curl`, `dnf`, `shutdown` e `systemctl`) nunca tinha sido versionado, e os testes de integração do script não rodariam num clone novo. Adicionei os seis arquivos com `git add -f` no `9c26bb7`. A correção definitiva é uma exceção no `.gitignore`, que não alterei.
- Limite: o que o teste não prova é o `aws s3api head-object --query` real devolvendo `None` para metadado ausente. O script trata `None` como diferente da chave, e o `aws` falso devolve o mesmo texto, mas isso vem da documentação da CLI e não de execução. Fica para a primeira execução real.

**Item 3.** `cfd/diagnostics/` com `prepare_mesh.py`, `run_variant.py`, `export_fields.sh`, `fetch_series.sh` (contêiner e volume) e `series.py`, `summary.py`, `criterion.py`, `cp.py`, `fields.py` (análise com numpy no computador), mais o `README.md`. São versões enxutas dos scripts da sessão de diagnóstico: reproduzem `Cd 0,7127`, `u 0,0010`, `tau 27,0` da janela de 1000 e a tabela de iterações do `criterion.py` nos dados reais do CORNER_MODE. A `fields.py` não foi rodada de novo contra campos exportados, porque o volume só serve para isso e já foi removido. Ficam fora da imagem (o `.dockerignore` só copia `case/` e `nd_cfd/`) e do `pyright`, e o `ruff` os verifica. O volume `ndcfd-diag` foi removido, e só ele.

**Item 4.** `docs/operacao/cfd-na-aws.md`: sequência de credenciais com a limpeza das quatro variáveis `AWS_*` antes do `export-credentials` e o motivo, fluxo da 0.2.1 (um `up --on-demand` por par, CORNER `standard` com o CA-07, STRAIGHT `standard`, CORNER `fine`, sem `destroy` entre eles), estimativa medida e nota sobre a diferença para a tabela da spec.

**Item 5, verificação no estado `a648b80`, sem o commit deste relatório.**
```text
cfd:   ruff check: All checks passed!  ruff format --check: 33 files already formatted
       pyright: 0 errors  pytest: 43 passed
infra: ruff check: All checks passed!  ruff format --check: 13 files already formatted
       pyright: 0 errors  pytest sem integração: 30 passed
       pytest -m integration: 8 passed em 582 s (imagem reconstruída no estado final)
terraform fmt -check -recursive: ok
terraform validate, infra e infra/bootstrap: Success! The configuration is valid.
terraform test: 2 passed, 0 failed
trivy 0.70.0 por digest, config e fs em cfd e infra, HIGH e CRITICAL, ignore-unfixed: exit 0 nos quatro
gitleaks git, intervalo 182a2ae..feature/simulacao-aerodinamica-cfd: 5 commits escaneados, no leaks found
```
O `gitleaks` rodou no repositório principal pelo mesmo motivo de antes (na worktree o `.git` é um arquivo). O CI não roda `cfd/` nem `infra/`, então nada disso foi exercitado lá. Não rodei o executor completo numa malha real depois das mudanças: a cobertura é a dos testes de unidade e a dos testes de integração do script da instância, que rodam a `coarse` do corpo de teste.

**CI de `cfd/` e `infra/`, por decisão do autor.** `.github/workflows/ci-infra.yml` traz os checks `cfd-lint-test`, `infra-lint-test` e `infra-terraform`, e o `.gitignore` ganhou a exceção `!infra/tests/host/bin/`, o que encerra as ressalvas acima sobre o CI e os falsos de teste. Os testes de integração continuam fora do CI. Verificado com `actionlint` e, num clone novo, com os mesmos comandos em Windows e sem credencial da AWS: `cfd` e `infra` limpos, `infra` com 30 testes e 8 desmarcados, `fmt`, `validate` nos dois diretórios e `terraform test` com 2 aprovados. Não rodei em Linux, porque o Docker Desktop estava parado, e o workflow ainda não rodou no GitHub.

## Correções do code review, 2026-12-13

- O trap de saída do script e o laço principal toleram o laço de sync já encerrado. Antes, o `kill` falho interrompia o trap e a instância só desligava pelo prazo agendado.
- `up --on-demand --zone` exige apenas que a zona seja da região.
- `leftovers` filtra os pedidos spot pela tag do projeto. Como o provider AWS 6.75.0 não marca o pedido spot, `compute.tf` passou a marcá-lo com `aws_ec2_tag`.
- Marcador `e2e` declarado em `infra/pyproject.toml`, usado pelo hook de verificação rápida.
- Verificação: `cfd` com 43 testes, `infra` com 35 sem integração e 10 de integração, `ruff`, `pyright`, `terraform fmt`, `validate` e `test` limpos. Nada executado na AWS.

## O que foi feito
| Caminho | Conteúdo |
|---|---|
| `cfd/Dockerfile` e `.dockerignore` | Imagem oficial por digest, `python3` fixado, usuário não root `cfd` |
| `cfd/case/` | Caso `simpleFoam` com k-ômega SST, solo móvel, rodas girando, 70 m/s, forças, linhas de corrente, Cp na superfície e plano de esteira. GPL-3.0-or-later, com `LICENSE` na pasta |
| `cfd/nd_cfd/` | Executor: valida a geometria e o SHA-256, gera `system/caseParameters`, malha, barra em erro de `surfaceCheck` e `checkMesh`, resolve em MPI, grava checkpoint por tempo de relógio, retoma e empacota o resultado |
| `cfd/test_body/generate.py` | Corpo de teste sintético nos dois modos |
| `cfd/tests/` | 30 testes de unidade |
| `cfd/OUTPUT.md` | Formato de entrada e de saída |
| `cfd/sample-output/` | Um `result.tar.gz` por modo, malha `coarse`, corpo de teste, regenerado no commit `4b1962b`: 123.090 células no `CORNER_MODE` e 116.717 no `STRAIGHT_MODE`, `Mesh OK.`, `case_git_commit` `f185ce7`. A sessão `sim` deve atualizar o que testa contra os números antigos |
| `infra/bootstrap/` | Bucket de estado e orçamento de US$ 20 com avisos em 50%, 80% e 100% |
| `infra/*.tf` | Bucket privado, versionado e criptografado, papel de privilégio mínimo, grupo sem entrada, c7a.16xlarge spot ou sob demanda, com os núcleos lidos do tipo |
| `infra/templates/run-jobs.sh.tftpl` | Script da instância: constrói a imagem, roda os pares, sincroniza checkpoint e log a cada 60 s e se encerra |
| `infra/nd_cloud/` | `up` com estimativa e confirmação, `status`, `fetch` com hash e `leftovers`. 27 testes de unidade e 4 de integração em `infra/tests/`. O host falso do script da instância está em `infra/tests/host/` |
| `docs/operacao/cfd-na-aws.md` | Runbook completo |
| `docs/seguranca/modelo-de-ameacas.md` | Conta AWS, ameaças A-16 a A-24 e as duas exceções do Trivy |

A linguagem do comando de custo é Python só com a biblioteca padrão, chamando o AWS CLI: roda no Windows do autor, não traz dependência de execução e segue as regras de `ruff`, `pyright` e `pytest` do `AGENTS.md`.

## Versões e documentação
| Item | Versão |
|---|---|
| Imagem base | `opencfd/openfoam-run:2606@sha256:4229997e74defb81548222d511b8e3b95b98305e5df41b8e88b031813fe47eeb`, Ubuntu 26.04 |
| OpenFOAM | Pacote `openfoam2606 2606.0~rc2-1`, uma release candidate, a única no repositório oficial |
| `python3` na imagem | `3.14.3-0ubuntu2`, do repositório `resolute/main` |
| Terraform e provedor | 1.17.2 e AWS 6.75.0, com lock para Windows e Linux |
| AMI | Amazon Linux 2023, `2023.12.20261204` |
| Python local, ruff, pyright, pytest | 3.14, 0.17.6, 1.1.414, 9.2.0 |
| Trivy | `aquasec/trivy:0.70.0@sha256:be1190afcb28352bfddc4ddeb71470835d16462af68d310f9f4bca710961a41e` |

Consultados: documentação do OpenFOAM 2606 (controlDict e forceCoeffs), Context7 para o provedor AWS, o backend S3 e o AWS CLI, notas de versão e guia do Amazon Linux 2023, páginas de preço da AWS. A página do controlDict não lista as opções de `writeControl`, então `clockTime`, `latestTime` e `purgeWrite` foram confirmados por teste.

## Critérios de aceite
### CA-03, fecha na geometria 1.0.2 com a malha `coarse`
Geometria oficial 1.0.2, gerada no contêiner da `sim`. Hashes conferidos com `sha256sum`: `geometry.json` `0d0946bfbc2d7a6ff02be2d36aa57d09fa43ae6b3decb4c236a052f0a19a135b`, e os STL abaixo, que batem com os gravados no `geometry.json` e no `case-meta.json` de cada execução. Executor normal, `python -m nd_cfd`, sem script de prévia, `surfaceCheck` obrigatório, malha `coarse`, 6 núcleos, 2 iterações do solver. O `case-meta.json` dessas execuções tem `case_git_commit` nulo, porque o script de colheita não passou `ND_GIT_COMMIT`. O código era o do commit `f185ce7`, e `cfd/case`, `cfd/nd_cfd` e `cfd/Dockerfile` não mudaram desde então.

| Modo | sha256 do STL | `surfaceCheck -checkSelfIntersection` | `checkMesh` | `snappyHexMesh` |
|---|---|---|---|---|
| `CORNER_MODE` | `6e9c7fbe780f830e38fc4c05ee4fc66903399014a2b09b2b5ed937e939b79911` | Sem triângulo ilegal, 0 pontos próximos, fechado, 5 zonas, `Surface is not self-intersecting` | 190.046 células, não ortogonalidade máxima 64,92, assimetria máxima 3,9993, `Mesh OK.` | 35 s |
| `STRAIGHT_MODE` | `fd1c3df3e0dc2eccb35f9a65ae978b4d6dca110c71fe189cdc21058cfb8194f3` | Sem triângulo ilegal, 0 pontos próximos, fechado, 5 zonas, `Surface is not self-intersecting` | 190.015 células, não ortogonalidade máxima 64,58, assimetria máxima 3,9545, `Mesh OK.` | 69 s |

Antes da 1.0.2, a 1.0.1 (`CORNER_MODE` `06e67d41f43a127dea31d040c88e85d92ea660dbff49fa2e7d6f06c2c61a088b`, `STRAIGHT_MODE` `fdf07515c63ad46d9445efed57c9f9fd980a56e6c99792c5df8fbe1c210554c1`) ainda tinha 1 ponto de auto-interseção nos dois modos, em (3,53; -0,213571; 0,144715), e o `STRAIGHT_MODE` 16 pontos próximos. O runner recusava essa geometria, como deve.

O `surfaceCheck` sai com código 0 mesmo com erro, por isso o executor exige as três frases no log.

**Corpo de teste, saída de exemplo:** `cells: 123090` e `Mesh OK.` no `CORNER_MODE`, `cells: 116717` e `Mesh OK.` no `STRAIGHT_MODE`, assimetria máxima 3,4647 e 3,4646.

**Malha `standard`, referência de tempo e memória, não fecha critério.** Prévia com o atalho do `surfaceCheck` só fora do repositório, na geometria 1.0.0 (CORNER_MODE `bcd6c7844a77975dcbe6ae6be4b168ab92f64e22f3697e105d125b5770645509`, STRAIGHT_MODE `96cdeaae89a21077048f0762780b284056159aa0ee65a0b9b68a8c6431e7a7f8`), que ainda tem auto-interseção. 6 núcleos, 60 iterações do solver, Docker com 8 GiB:

| Modo | `snappyHexMesh` | Células | Assimetria máxima | `checkMesh` | 60 iterações do solver |
|---|---|---|---|---|---|
| `CORNER_MODE` | 1021 s | 3.756.404 | 3,7913 | `Mesh OK.` | 884 s |
| `STRAIGHT_MODE` | 1040 s | 3.759.734 | 3,9000 | `Mesh OK.` | 725 s |

Nenhuma face passou de 4. O STL mudou da 1.0.0 para a 1.0.2, então a `standard` ainda precisa ser verificada na 1.0.2, o que acontece no runner da AWS.

### CA-04, preparado, execução é do autor
`uv run --directory infra python -m nd_cloud up --geometry-dir <pasta>` mostra a conta, consulta o preço, mostra duração, custo e teto, pede confirmação e só então chama o `terraform apply`, que pede de novo. Testado com chamadas falsas da AWS, `infra/tests/test_up.py`. Com a c7a.16xlarge, o comando lê os núcleos da instância (`describe-instance-types`), mostra o tipo e os 64 núcleos, e imprime a duração estimada com a eficiência paralela suposta, avisando que é uma hipótese. O tipo e o volume saem do comando para o Terraform como variáveis, e o Terraform lê os núcleos do `aws_ec2_instance_type`, sem repetir o número.

### CA-06, preparado, com a guarda do limite de células
O par `CORNER_MODE:fine` é suportado. O `snappyHexMesh` para de refinar em `maxGlobalCells 30000000` sem falhar e escreve `No cells marked for refinement since reached limit N.` no log. O executor agora levanta `CheckError` com essa linha, antes do `checkMesh` (`checks.require_complete_refinement`, commit `b6d91e6`). Testado na imagem com o corpo de teste e a malha `coarse`: limites de 40000, 80000 e 120000 interrompem o preparo com `snappyHexMesh stopped refining at the cell limit`, e o limite de 30000000 não escreve a frase nem interrompe. O limite local `maxLocalCells` só rebalanceia e não escreveu nada nem com 1500. A frase `since reaching my cell limit of`, que existe na biblioteca, não apareceu em nenhum dos casos.

### CA-07, provado localmente, falta na nuvem
- Executor: checkpoints nas iterações 54 e 101, `docker kill` na 139, nova execução com `resuming from iteration 101`. Forças e resíduos com 300 linhas, sem falha nem repetição.
- Script da instância, com `aws`, `docker` e `shutdown` falsos e sem rede: instância 1 morta depois de enviar `state-000061.tar`, instância 2 com `resuming from iteration 61`, `force rows 300 gaps 0` e `resumed_from_iterations [61]`, instância 3 com `CORNER_MODE/coarse already has a result`.
- Caminho de falha: com um STL de hash errado, o log subiu para o bucket e a máquina chamou `shutdown -h now`. Esse teste falha antes da malha. Os caminhos de falha que faltavam agora rodam em `infra/tests/test_instance_script.py`, marcados `integration`, com o host falso de `infra/tests/host/` (AWS, Docker, `shutdown`, `curl`, `dnf` e `systemctl` falsos, S3 numa pasta, e o script renderizado do template, igual ao `templatefile` do Terraform) dentro da imagem `neural-delta-cfd`. Quatro cenários, todos passando em 362 s:
- Execução normal, controle: código 0, `result.tar.gz` no bucket, `log.simpleFoam` e `log.checkMesh` com `Mesh OK.`, linha `memory used MiB` no `nd-run.log`, último `shutdown` com `-h now`.
- Falha do `checkMesh`, com o hash certo: o `checkMesh` real roda sobre a malha real e o veredito `Failed 1 mesh checks.` é injetado por um invólucro do binário dentro do contêiner de teste. Código diferente de zero, `log.checkMesh` no bucket com a falha, nenhum `log.simpleFoam`, nenhum checkpoint, nenhum resultado, `nd-run.log` com `finished with status 1`, chamadas de `shutdown` na ordem `-h +480`, `-h +15` e `-h now`.
- Queda do solver no meio da execução: o `simpleFoam` é morto por `timeout -s KILL` depois de 20 s. Código diferente de zero, `log.simpleFoam` e o checkpoint `mesh.tar` no bucket, nenhum resultado, mesmo desligamento.
- Entrada com hash errado: para antes da malha, sem `log.blockMesh`, mesmo desligamento.
Mutação feita para provar que o teste enxerga o defeito: sem a linha `shutdown -h now` do `finish`, o cenário do `checkMesh` falha. O que esses testes não provam: o `shutdown` e o `aws` reais no Amazon Linux 2023, e se um segundo `shutdown` agendado substitui o primeiro. O `finish` agora agenda `shutdown -h +15` antes de subir os logs, com `|| true`, para uma rede travada não manter a máquina ligada. O `shutdown -h +480` do início continua como último recurso.

Durante o segundo teste, o `aws` falso falhou uma vez porque um checkpoint antigo foi apagado no meio da cópia. O laço real registra a falha e tenta de novo.

### CA-08, preparado
`uv run --directory infra python -m nd_cloud leftovers` aceita só o bucket de estado e o orçamento. Testado com respostas falsas.

### CA-09, preparado
Tabela de custo estimado e real no runbook, seção 9.

### CA-05, a standard real reprova, e a investigação da oscilação
Investigação de 2026-12-09, pedida pela orquestradora, sem usar a AWS e sem alterar o caso oficial nem os resultados baixados (trabalhei em cópia). Dados reais: CORNER_MODE e STRAIGHT_MODE, `standard`, geometria 1.0.2, 3.757.970 células, 2000 iterações, 877 s e 893 s de relógio (0,44 s por iteração). O resultado, em uma frase: **não achei correção numérica legítima, e o comportamento é o de uma esteira que o RANS permanente com esquema de segunda ordem não consegue assentar. Isso foi concluído por exclusão, não provado por uma simulação transiente.**

**O que os dados reais mostram.** Os resíduos iniciais entram em platô por volta da iteração 500 e não decaem. Queda desde a primeira iteração, em ordens de grandeza, no CORNER_MODE: Ux 2,7, Uy 1,4, Uz 2,1, k 3,4, omega 4,1, p 2,4 (STRAIGHT_MODE: 2,5, 1,3, 2,2, 3,3, 4,1, 2,3). Médias por blocos de 250 iterações estáveis desde a iteração 250. O Cs, força lateral, tem média perto de zero e desvio de 0,009 num carro simétrico.

**Cd e Cl por janela, dados reais.** Incerteza da média `u` pelo tempo de autocorrelação (`u² = variância · τ / N`, τ com truncamento em 5τ). Para o CORNER_MODE contra o STRAIGHT_MODE:

| Janela | Cd CORNER | Cd STRAIGHT | Diferença de Cd | Diferença / `u` | Diferença de Cl, razão |
|---|---|---|---|---|---|
| 500 | 0,7128 (u 0,0011) | 0,7079 (u 0,0024) | -0,68% | 1,9 | +0,184, 27 a 30 |
| 1000 | 0,7127 (u 0,0010) | 0,7053 (u 0,0022) | -1,04% | 3,1 a 3,6 | +0,182, 24 a 32 |
| 1500 | 0,7125 (u 0,0011) | 0,7055 (u 0,0016) | -0,99% | 3,5 a 3,6 | +0,181, 24 a 28 |

**Variantes na malha `medium` (1.038.766 células, `Mesh OK`), só CORNER_MODE.** Malha criada só para este teste, com a mesma tubulação do executor (`_prepare`), `base_cell 0,8`, níveis de superfície 5 e 6, `feature_level` 6, `underbody_level` 4, `near_level` 3, `wake_level` 2 e 3 camadas. 800 iterações, janela das últimas 400. A comparação é só entre linhas da mesma malha, e a janela curta com um Cl de τ longo faz as médias de Cl dessa tabela valerem pouco: use o desvio e o platô dos resíduos, não a média do Cl.

| Variante | Edição exata no caso | Platô Uy | Cd médio | Desvio do Cd | Variação do Cd | Cl médio | Desvio do Cl | u(Cd) / u(Cl) |
|---|---|---|---|---|---|---|---|---|
| base | nenhuma | 1,3e-2 | 0,7341 | 0,63% | 2,9% | -0,090 | 0,017 | 0,0004 / 0,0040 |
| upwind | `div(phi,U) bounded Gauss upwind` | 1,2e-4 | 0,7770 | 0,00% | 0,02% | -0,070 | 0,0001 | 0,0000 / 0,0000 |
| nolimiter | `grad(U) Gauss linear`, sem `cellLimited` | 1,4e-2 | 0,7516 | 0,59% | 2,8% | -0,170 | 0,017 | 0,0004 / 0,0014 |
| tight | `relTol` de U, k e omega 0,01, de p 0,001 | 1,5e-2 | 0,7315 | 0,64% | 3,2% | -0,094 | 0,022 | 0,0004 / 0,0044 |
| simple | `consistent no`, `p 0,3`, `U 0,7` (SIMPLE clássico) | 1,0e-2 | 0,7493 | 1,04% | 4,9% | -0,036 | 0,022 | 0,0012 / 0,0068 |
| wheelsstatic | rodas `noSlip` em vez de `rotatingWallVelocity`, `potentialFoam` refeito | 1,1e-2 | 0,7642 | 0,50% | 2,4% | +0,138 | 0,009 | 0,0006 / 0,0013 |
| relax07 | `U 0,7`, `k` e `omega 0,5` mantendo `consistent yes` | divergiu perto da iteração 470, k chegou a 1e17 | | | | | | |

A `relax07` foi erro de desenho meu: o SIMPLEC (`consistent yes`) não tolera relaxação baixa. A `simple` a substitui. Todas as variantes são do CORNER_MODE. Na `wheelsstatic` e na `simple` o `variant.py` teve de ser consertado depois de falhar (regex em campo binário reescrito pelo `potentialFoam`, e uma aspa mal escapada), e as rodadas que valem são as finais.

**Tendência com o refinamento, CORNER_MODE, janela das últimas 400.**

| Malha | Células | Platô Uy | Cd médio | Desvio e variação do Cd | Desvio do Cl |
|---|---|---|---|---|---|
| coarse (2000 iterações) | 189.805 | 5,0e-3 | 0,789 | 0,38% e 1,6% | 0,003 |
| medium (800 iterações) | 1.038.766 | 1,3e-2 | 0,734 | 0,63% e 2,9% | 0,017 |
| standard real (2000 iterações) | 3.757.970 | 1,9e-2 | 0,713 | 0,86% e 4,3% | 0,021 |

**Diagnóstico por exclusão.**
- **Tolerância do solver linear:** descartada. A `tight` não mudou nada (Uy 1,5e-2, desvio do Cd 0,64% contra 0,63%).
- **Limitador de gradiente:** descartado. A `nolimiter` mantém a oscilação (0,59%), embora desloque a média.
- **Passo pseudo-temporal e relaxação:** descartados. Na `simple` a oscilação persiste e até aumenta (1,04%), e o período dominante dobra (de 25 a 33 para 57 a 80 iterações), como se espera de um passo menor. Esse período é pseudo-tempo, e não uso a sua frequência como prova de física. O que ele mostra é que o mesmo modo sobrevive a mudanças de solver e de limitador (25 a 33 iterações na base, na `tight`, na `nolimiter` e no Cl da standard real).
- **Qualidade da malha:** descartada como causa. Na `medium`, as células com `nonOrthoAngle` de 40 graus ou mais são 2,12% das células e carregam 3,6% da soma de |ΔU| entre as duas últimas iterações, e a correlação entre |ΔU| e não ortogonalidade é -0,06. Nas 190 células de maior |ΔU| da `medium` a não ortogonalidade mediana é 0,6 graus. As células com |ΔU| acima de 5 m/s ficam 99,7% a menos de 0,3 m do carro, em especial no lado de dentro das rodas traseiras (x 3,07, |y| 0,51, z 0,28 a 0,33, com Uy trocando de sinal por 30 a 50 m/s por iteração), e pelo volume o ΔU se concentra na esteira longa: 60% na esteira a mais de 10 m, 26% na caixa da esteira, 6,5% perto do carro.
- **Artefato local da `coarse`:** na `coarse` há velocidades de 255 a 316 m/s e Cp de -46 em faces do flanco da roda traseira (x 3,68, |y| 0,94), e |ΔU| de 235 m/s entre iterações. Isso é artefato daquela malha. Na `standard` real o Cp mínimo é -6,4 e só 7 faces têm Cp acima de 1,05, então a `coarse` não reproduz as fontes de resíduo da `standard`, e foi por isso que usei a `medium`.
- **Rodas como única fonte:** descartada. Com as rodas paradas o desvio do Cd cai de 0,63% para 0,50% e o do Cl de 0,017 para 0,009, mas a oscilação continua, e a média do Cl muda de sinal (-0,090 para +0,138), o que mostra a influência física das rodas e não um conserto.

**Evidência positiva.** A oscilação só desaparece com dissipação de primeira ordem em `div(phi,U)`: na `upwind` os resíduos caem para 1e-4 a 1e-6 e o Cd fica estacionário, mas o Cd médio sobe 5,9%, de 0,734 para 0,777. O mesmo modo (período de 36 a 40 iterações) existe na `upwind`, só que amortecido a amplitude zero. A amplitude cresce com o refinamento (0,38%, 0,63%, 0,86%), que é o que se espera de uma instabilidade da esteira que a dissipação numérica de malhas grossas esconde. A primeira ordem não é correção legítima: o documento da ASME lido exige método de pelo menos segunda ordem em espaço e que a viscosidade numérica seja avaliada e minimizada. **Não há correção numérica legítima para propor, e por isso não alterei o caso.** Uma atribuição física definitiva exigiria uma rodada transiente (URANS) numa malha `medium`, que posso fazer como opção, não como requisito. Não encontrei referência pública verificada para a atribuição às esteiras das rodas, então ela fica como hipótese deste relatório.

**O CA-05 como escrito não é atingível.** O Uy cai só 1,3 a 1,4 ordem, e o critério do documento da ASME citado abaixo pede três ordens para os resíduos normalizados, ressalvando que isso nem sempre basta.

**Proposta de critério para o CA-05 numa spec 0.2.1, para o autor decidir.**
1. Descartar as primeiras 1000 iterações como transiente e analisar as últimas `W` iterações, com `W` pelo menos 5000.
2. Para Cd e Cl, calcular a média da janela e a incerteza `u` por médias de lotes, com pelo menos 10 lotes de pelo menos 500 iterações cada (metade do período lento de ~1000 iterações que a STRAIGHT_MODE mostra no Cd, 24% da potência). A estimativa por autocorrelação com truncamento subestima o erro quando há conteúdo lento perto do tamanho da janela, por isso os números de iterações abaixo são limites inferiores.
3. Estacionariedade: a diferença entre as médias da primeira e da segunda metade da janela, em módulo, deve ser no máximo `2 · sqrt(u_a² + u_b²)`.
4. Limites: `2u` do Cd no máximo 0,5% do Cd médio, e `2u` do Cl no máximo 1% do Cd médio. O limite do Cd se ancora no documento da ASME (erro de iteração pelo menos uma ordem abaixo do erro de discretização: as mudanças medidas de Cd entre malhas são de 7% e 2,9%, o que dá cerca de 0,3 a 0,7%). **O limite de 1% do Cd para o Cl é uma escolha minha, não do documento, e fica para o autor decidir**, porque o Cl e o Cd usam a mesma normalização, então 1% do Cd são cerca de 29 N a 70 m/s.
5. Os resíduos deixam de ser critério de aprovação e passam a ser relatados: mediana do platô na janela e razão entre a mediana da última janela e a da anterior, que deve ficar entre 0,5 e 2 (sem crescimento). Isso é um desvio explícito da regra de três ordens, que o autor aprova ou não.
6. Reportar também os coeficientes como "média de iterações de um solver permanente", não como a média de um escoamento transiente.

**Quantas iterações o critério pede, com os dados reais da `standard` (janelas das últimas 1500).** `N = 4 · variância · τ / limite²` para `2u` no limite.

| Coeficiente | Limite | CORNER | STRAIGHT |
|---|---|---|---|
| Cd | 0,5% do Cd | 584 | 1229 |
| Cd | 1% do Cd | 146 | 307 |
| Cl | 1% do Cd | 1740 | 5238 |
| Cl | 0,5% do Cd | 6960 | 20.953 |

O Cl do STRAIGHT_MODE é o que manda: 5238 de janela, como limite inferior. Recomendo 7000 iterações no total (1000 de transiente e 6000 de janela, com 15% de folga). Teste de estacionariedade nos dados reais: as razões diferença sobre `u` ficaram entre 0,0 e 3,7 nas janelas de 500, 1000 e 1500, e as janelas de 1500 passaram em todos os casos (0,1 a 0,9), as de 1000 falharam no Cl dos dois modos (3,7 e 2,6) e a de 500 falhou no Cd do CORNER_MODE (2,9).

**Impacto em tempo e custo na c7a.16xlarge.**
- **Medido:** 0,444 s por iteração na `standard`, 64 núcleos. 7000 iterações são 3108 s, 0,86 h, mais a preparação de 0,25 h. Com o preço sob demanda de US$ 3,28 por hora (mais US$ 0,016 por hora de IPv4 e disco) são cerca de US$ 3,6, e em spot, a US$ 0,86 a 1,03 por hora, de US$ 1,0 a 1,2.
- **Suposto, não medido:** a `fine` tem `base_cell` 0,64, ou seja cerca de 1,95 vez as células da `standard` (a contagem real é desconhecida, a `fine` nunca terminou a malha). Com tempo por iteração proporcional às células e a mesma eficiência paralela, 0,87 s por iteração, 7000 iterações são 1,7 h mais a preparação, cerca de 2 a 2,3 h, perto de US$ 6,6 a 7,5 sob demanda, dentro do teto de 3 horas e US$ 10 do `up` sob demanda. Como a amplitude cresce com o refinamento, a `fine` pode pedir mais que 7000. Se não couber, o segundo `up` com retomada é a reserva, e a retomada nunca foi testada na AWS.
- Subir de 2000 para 7000 iterações exige mudar `MESH_LEVELS` em `cfd/nd_cfd/settings.py`, que o estimador de custo também lê. Isso é mudança do caso oficial e fica para a revisão da orquestradora.

**CA-10, o arrasto.** Com o critério proposto, e janela de 5000 iterações ou mais, a diferença de Cd entre os modos seria decidível (a `u` da diferença cairia para perto de 0,001, contra uma diferença da ordem de 0,007). Mas a diferença depende da janela: -0,68% nas últimas 500 iterações e -1,0% nas últimas 1000 a 1500. E é uma diferença de 1% quando a malha move o Cd de 3 a 7%, então a sua estabilidade entre malhas não foi verificada. O Cl, com diferença de 0,18 e razão de 24 a 32, é decidível em qualquer janela.

**Aviso para o CA-06.** O Cl do CORNER_MODE muda muito com a malha, -0,03 na `coarse`, -0,09 na `medium` e -0,33 na `standard`, e com escolhas numéricas, -0,17 sem limitador e +0,14 com rodas paradas. Um teste de 5% no Cl entre a `standard` e a `fine` tem grande chance de falhar. O Cd muda -7% e -2,9%.

**Limites desta investigação.** Só CORNER_MODE nas variantes. Malha `medium` com 800 iterações, janela de 400. A coarse e a medium foram rodadas no mesmo executor (`_prepare`), a variante muda só o que a tabela descreve. Os scripts de análise foram versionados depois, em `cfd/diagnostics/` (spec 0.2.1), e o volume Docker `ndcfd-diag` foi removido.

### Verificação local
Estado final da branch. O código está no commit `10ce3d1`, e os commits seguintes só mexem no relatório. O `trivy` e o `gitleaks` foram repetidos no estado de `ba62466`, com o mesmo resultado, descrito abaixo.
```text
cfd:   ruff check: All checks passed!  ruff format: 23 files already formatted
       pyright: 0 errors  pytest: 30 passed
infra: ruff check: All checks passed!  ruff format: 12 files already formatted
       pyright: 0 errors  pytest: 27 passed, 4 de integração a mais com Docker (31 no total, 362 s)
terraform fmt -check -recursive: ok
terraform validate, infra e infra/bootstrap: Success! The configuration is valid.
trivy 0.70.0 por digest, config e fs (vuln,secret,misconfig, HIGH e CRITICAL, ignore-unfixed) em cfd e infra: exit 0
docker build -t neural-delta-cfd cfd: ok
gitleaks detect --source <repositório principal> --redact -v, como o seguranca.yml: no leaks found
```
O `gitleaks` rodou na imagem local `zricethezav/gitleaks:latest`, montando o repositório principal, porque na worktree o `.git` é só um arquivo. Escaneou 109 dos 114 commits de `--all`, porque os commits de merge não têm diff. Um escaneamento do intervalo `a19106f..feature/simulacao-aerodinamica-cfd` cobriu os 5 commits de código desta retomada, sem vazamento. Reexecutado no estado de `ba62466`: o comando do CI escaneou 142 commits de 148 e não achou vazamento, e o intervalo `a19106f..feature/simulacao-aerodinamica-cfd` escaneou 12 dos 13 commits da retomada, sem vazamento. O trivy 0.70.0 por digest, `config` e `fs`, em `cfd` e `infra`, deu saída 0 nos quatro. O commit que não entra na contagem é o `4b1962b`, só de arquivos binários (`result.tar.gz`), que o gitleaks conta como 0 commits escaneados. Os arquivos binários não foram inspecionados em busca de segredo, são saídas do OpenFOAM sobre um corpo de teste sintético.

## Tempos locais
Docker Desktop com 6 CPUs e 8 GiB, em um notebook com outras cargas.

| Execução | Tempo |
|---|---|
| Corpo de teste, `coarse`, 4 núcleos, runner normal, 300 iterações | 119 s no `CORNER_MODE`, e de 185 a 385 s nas medições anteriores, conforme a carga |
| Geometria 1.0.2, `coarse`, 6 núcleos, runner normal, `snappyHexMesh` | 35 s no `CORNER_MODE` e 69 s no `STRAIGHT_MODE` |
| Geometria 1.0.0, `standard`, 6 núcleos, `snappyHexMesh` | 1021 s e 1040 s, 3,76 milhões de células |
| Geometria 1.0.0, `standard`, 6 núcleos, 60 iterações do solver | 884 s no `CORNER_MODE`, 14,7 s por iteração, e 725 s no `STRAIGHT_MODE`, 12,1 s por iteração |
| Geometria 1.0.0, `standard`, parede a parede de cada modo, malha, solver e prévia | 2043 s e 1843 s |
| Pico de memória do contêiner, geometria 1.0.2, `coarse`, 6 núcleos | 595 MiB, medido por amostras de `docker stats` |

A geração da malha `standard` com 6 núcleos passa de 15 minutos. Com 64 núcleos, a escala é hipótese, e o runbook, seção 9, mostra a conta. A geração precisa ficar abaixo de 15 minutos na instância para o CA-07 valer. A memória da `standard` não foi medida. Ela rodou dentro da VM do Docker de 8 GiB.

### Estimativa de custo para a c7a.16xlarge
Base: 14,7 s por iteração e 1021 s de malha na `standard` do `CORNER_MODE`, com 3.756.404 células e 6 núcleos. O modelo em `infra/nd_cloud/pricing.py` converte isso em núcleos-segundo por célula, escala para os núcleos da instância e divide por uma eficiência paralela. Essa escala é uma hipótese, e as duas contas abaixo mostram 100% e 60%. A `fine` tem 1,95 vez as células da `standard`, porque a base cai de 0,8 m para 0,64 m. Cada par `standard` ou `fine` usa 2000 iterações, o valor do `settings.py`, e não se sabe ainda se isso converge.

| Plano, 64 núcleos | Duração a 100% | Duração a 60% | Sob demanda a 60%, US$ 3,28 por hora | Spot a 60%, US$ 1,00 por hora |
|---|---|---|---|---|
| Uma `standard` | 1,0 h | 1,6 h | US$ 5,2 | US$ 1,6 |
| As duas `standard` | 1,8 h | 2,9 h | US$ 9,5 | US$ 2,9 |
| Uma `fine` | 1,8 h | 2,8 h | US$ 9,3 | US$ 2,9 |
| As duas `standard` e uma `fine` | 3,4 h | 5,5 h | US$ 18,1 | US$ 5,6 |

As durações incluem 0,25 h de preparação e os custos incluem US$ 0,016 por hora de IPv4 e disco. O preço sob demanda vem de fontes públicas de terceiros, e o spot varia, com US$ 0,86 a US$ 1,03 por hora nas fontes consultadas. O comando consulta o preço real na hora. **Risco e decisão:** com 40% de eficiência, as duas `standard` e a `fine` sob demanda somam cerca de US$ 26,7, e o teto de 8 horas sob demanda é de US$ 26,4, acima dos US$ 20 do orçamento. Em spot, o mesmo plano fica abaixo de US$ 9. A decisão da orquestradora, implementada em `c9e8530`: o plano completo roda em spot num `up` só, com o teto de 8 horas. Sob demanda, como reserva, roda um `up` por modo e malha, `--on-demand` com mais de um par é recusado, e o teto de horas é 1,5 vez a estimativa da execução arredondada para cima, limitado ao que cabe em cerca de US$ 10. Com o preço de US$ 3,28 por hora o teto é de 3 horas, ou US$ 9,9, para a `standard` e para a `fine`, e de 1 hora para a `coarse`. Para a `fine`, o teto de 3 horas cobre a estimativa de 2,8 horas a 60% de eficiência e não cobre a de 4,1 horas a 40%. Nesse caso o comando avisa, e um segundo `up` retoma do checkpoint, desde que não se rode `destroy` entre os dois. Essa retomada por um segundo `up` não foi testada na AWS. Os créditos do autor não entram no alerta, que usa `include_credit = false`.

### Memória na c7a.16xlarge
A memória da `standard` não foi medida: só o pico de 595 MiB do `coarse` foi. Dois limites, e os dois cabem nos 128 GiB:
- **Linear a partir do `coarse`:** cerca de 3,2 KiB por célula, já com o custo fixo de 6 processos. A `fine`, com 7,34 milhões de células, dá cerca de 23 GiB. Com reserva de 0,5 GiB por processo para os 64 processos e 3 GiB de sistema e Docker, o total fica perto de 58 GiB.
- **A partir da `standard`:** ela terminou com 6 processos dentro da VM do Docker de 8 GiB, o que dá no máximo cerca de 2,2 KiB por célula, ou cerca de 16 GiB para a `fine`, mais a reserva dos processos.

A conta está no runbook, seção 9. São estimativas por escala linear. O script da instância passou a registrar a memória usada a cada 60 segundos no `nd-run.log` (`memory used MiB`, por `free -m`). É uma amostra e não o pico, e a medição real só existe depois da primeira execução.

## Desvios e decisões
- Imagem `openfoam-run` em vez de `openfoam-default`, e o tutorial `motorBike` tirado do pacote oficial de tutoriais, porque a imagem não o traz.
- Linhas de corrente gravadas em VTK e convertidas para CSV com a coluna `track`, porque os formatos de texto não separam as linhas.
- A imagem da CFD é construída na própria instância, sem registro.
- `infra/bootstrap/`, pilha de vida longa, aprovada. O CA-08 aceita o bucket de estado e o orçamento.
- O orçamento ignora créditos (`include_credit = false`), para o aviso disparar mesmo com crédito.
- A instância tem tempo máximo de 8 horas em spot. Sob demanda o teto é calculado por execução, como descrito na estimativa de custo.
- A instância passou da c7a.8xlarge para a c7a.16xlarge, 64 núcleos e 128 GiB, por decisão do autor via orquestradora. Família, região e a regra de spot primeiro e sob demanda depois ficam. A ADR 0011, `docs/referencias.md`, o handoff e, nesta branch, a spec ainda citam a c7a.8xlarge. Não são do meu escopo, e a orquestradora atualiza.
- Os núcleos para o MPI vêm do tipo da instância (`aws_ec2_instance_type.default_cores`), e o tipo vem de `pricing.INSTANCE_TYPE`, enviado pelo `up` ao Terraform. Mudar o tipo é mudar uma constante.
- Exceções AWS-0104 e AWS-0132 aprovadas, registradas no modelo de ameaças.
- Carro inteiro, sem plano de simetria. Plano de esteira normal ao X da FIA.

### Rotação das rodas
A primeira versão usava ω = V/R. Com o eixo a 0,350 m do chão e raio 0,36 m, a parede no plano do solo andava a 68,06 m/s, 2,8% de escorregamento contra o solo a 70 m/s. O valor medido de 66,24 m/s somava a isso a altura do centro da face mais baixa, em Z = -0,0357. Corrigido em `4de2314` para ω = V / (center_z - ground_height), com teste e erro quando o pneu não toca o chão. Medido depois: Ux = 68,13 m/s em Z = -0,0357, igual a 200 × (0,305 + 0,0357), o que dá 70 m/s no plano do solo. Na geometria 1.0.0, ω é 204,4 rad/s na frente e 202,9 rad/s atrás. Conferir de novo com a malha `standard` na geometria 1.0.2, o que não foi feito, porque a `standard` local não foi repetida.

## Linhas para `docs/referencias.md`
OpenFOAM v2606, Menter, EC2 Spot, AWS Budgets, Terraform e provedor AWS já estão lá. Python, uv, ruff, pyright e pytest passam a valer também para `cfd/` e `infra/`. Na retomada entraram as quatro linhas marcadas com 2026-12-09 no fim da tabela.

| Item | Onde é usado | Referência pública | Licença | Consultado em |
|---|---|---|---|---|
| Imagem `opencfd/openfoam-run:2606` | `cfd/Dockerfile`, base da CFD | https://hub.docker.com/r/opencfd/openfoam-run | GPL-3.0-or-later | 2026-12-08 |
| Tutorial `simpleFoam/motorBike` do OpenFOAM v2606 | `cfd/case/`, ponto de partida do caso | Pacote oficial `openfoam2606-tutorials`, https://doc.openfoam.com/2606/ | GPL-3.0-or-later | 2026-12-08 |
| AWS CLI 2 | `infra/nd_cloud/` e script da instância | https://docs.aws.amazon.com/cli/latest/ | Apache-2.0 | 2026-12-08 |
| Amazon Linux 2023 | `infra/compute.tf`, AMI da instância | https://docs.aws.amazon.com/linux/al2023/ug/awscli2.html e https://docs.aws.amazon.com/linux/al2023/release-notes/relnotes.html | Termos da AWS | 2026-12-08 |
| Backend S3 do Terraform com `use_lockfile` | `infra/versions.tf` | https://developer.hashicorp.com/terraform/language/backend/s3 | BUSL-1.1 | 2026-12-08 |
| Histórico de preço spot e Price List API | `infra/nd_cloud/pricing.py` | https://docs.aws.amazon.com/cli/latest/reference/ec2/describe-spot-price-history.html e https://docs.aws.amazon.com/cli/latest/reference/pricing/get-products.html | Serviço da AWS | 2026-12-08 |
| Preço de IPv4 público e de volume gp3 | `infra/nd_cloud/pricing.py`, constantes | https://aws.amazon.com/blogs/aws/new-aws-public-ipv4-address-charge-public-ip-insights e https://aws.amazon.com/ebs/pricing | Serviço pago da AWS | 2026-12-08 |
| Trivy 0.70.0 | Verificação local de `cfd/` e `infra/` | https://github.com/aquasecurity/trivy | Apache-2.0 | 2026-12-08 |
| Campo `IncludeCredit` do AWS Budgets, padrão verdadeiro | `infra/bootstrap/`, `include_credit = false`, e runbook | https://docs.aws.amazon.com/aws-cost-management/latest/APIReference/API_budgets_CostTypes.html | Serviço da AWS | 2026-12-09 |
| Preço da c7a.16xlarge sob demanda e spot | Runbook seção 9 e relatório, estimativa de custo | https://instances.vantage.sh/aws/ec2/c7a.16xlarge e https://www.doit.com/compute/spot/us-east-1/c7a.16xlarge | Serviço pago da AWS | 2026-12-09 |
| Comandos `get-service-quota`, `request-service-quota-increase` e `list-requested-service-quota-change-history` do Service Quotas | Runbook, antes de começar | https://docs.aws.amazon.com/cli/latest/reference/service-quotas/ | Apache-2.0 | 2026-12-09 |
| Fonte de dados `aws_ec2_instance_type` e comando `describe-instance-types` | `infra/compute.tf` e `infra/nd_cloud/pricing.py`, núcleos da instância | https://registry.terraform.io/providers/hashicorp/aws/latest/docs/data-sources/ec2_instance_type e https://docs.aws.amazon.com/cli/latest/reference/ec2/describe-instance-types.html | MPL-2.0 e Apache-2.0 | 2026-12-09 |

## Frase para o README
> The CFD case in `cfd/case/` is derived from the OpenFOAM motorBike tutorial and is licensed under GPL-3.0-or-later. The rest of the repository is MIT. The CFD runs on an OpenFOAM v2606 release candidate package.

## Não verificado
- O `shutdown`, o `aws` e o `docker` reais no Amazon Linux 2023: o host falso só prova a lógica do script. Se um segundo `shutdown` agendado substitui o primeiro. Se um segundo `up` retoma uma execução parada no teto.
- Nada contra a conta: nome da AMI, IAM, IMDS, `s3 sync`, instalação do Docker no Amazon Linux 2023, encerramento da instância spot, cotas, o `aws_ec2_instance_type` para a c7a.16xlarge e preços reais. Um nome de AMI errado falha no `plan`, sem custo.
- A malha `standard` na geometria 1.0.2 e a `fine`, em qualquer geometria. A `standard` da 1.0.0 passou no `checkMesh` e não vale como critério.
- A escala de 6 para 64 núcleos e a memória real da `standard` e da `fine` na instância.
- Se 2000 iterações bastam para convergir na `standard`.
- A malha do `STRAIGHT_MODE` na AWS só é verificada depois do solver do `CORNER_MODE`, porque os pares rodam em ordem. Sugestão registrada, sem implementação: um modo `--stop-after-mesh` no executor, para a instância malhar e checar os pares antes de gastar horas no solver. A orquestradora decidiu não fazer, porque está fora da spec e o risco é pequeno: pela ordem do runbook se perde no máximo o solver de uma `standard` em spot, cerca de US$ 1,6.
- Valores físicos dos coeficientes. A saída de exemplo é de um corpo de teste e não representa o carro.
- A contagem de células varia entre execuções idênticas, mesmo código e mesmo corpo de teste: 123.021 e 123.090 no `CORNER_MODE`, 116.773 e 116.717 no `STRAIGHT_MODE`. A `sim` não deve fixar a contagem exata de células da saída de exemplo. Por isso a diferença para os 123.000 e 116.696 anteriores não mostra efeito do `maxBoundarySkewness` no corpo de teste.

## Depende do autor
Cota de 64 vCPUs em spot e em sob demanda, aprovada pela AWS e conferida pelo comando do runbook, sessão temporária, `bootstrap`, conferência de `IncludeCredit` falso no orçamento, `apply`, teste de interrupção, malha fina, `destroy`, conferência de sobras e custo real.

## Sugestões para o CI
Os projetos Python de `cfd/` e `infra/` não estão no CI. Sugestão: `ruff`, `pyright` e `pytest` nos dois, e `terraform fmt -check` e `validate` em `infra/` e `infra/bootstrap/`. A mudança no CI é decisão do autor.
