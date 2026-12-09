# Relatório da spec 0.2.0, `cfd/` e `infra/`

Sessão implementadora da CFD, branch `feature/simulacao-aerodinamica-cfd`. Nada foi executado na AWS.

## Estado na pausa, 2026-12-09
**Último commit de código:** `c60c86c`. Este relatório é o commit seguinte.

**Feito:** `cfd/` e `infra/` completos para o corpo de teste, runbook, modelo de ameaças e saída de exemplo. `ruff`, `pyright`, `pytest`, `terraform fmt` e `validate` passando.

**Não fecha ainda:** o CA-03 na geometria real. Prévia sobre a geometria 1.0.0 gerada no Windows, malha `coarse`:

| Modo | sha256 do STL | `surfaceCheck` | `checkMesh` |
|---|---|---|---|
| `CORNER_MODE` | `bcd6c7844a77975dcbe6ae6be4b168ab92f64e22f3697e105d125b5770645509` | Auto-interseção em 3 locais | Falha 1 checagem, 189.984 células, assimetria máxima 8,73 em 2 faces |
| `STRAIGHT_MODE` | `96cdeaae89a21077048f0762780b284056159aa0ee65a0b9b68a8c6431e7a7f8` | Auto-interseção em 4 locais e 16 pontos quase coincidentes | Falha 1 checagem, 190.019 células, assimetria máxima 7,91 em 4 faces |

- Auto-interseção, já repassada à `sim`: (-1.23368, 0.13, 0.101384), (-1.21987, 0.13, 0.106148), (3.53, -0.213571, 0.144715) e, só no `STRAIGHT_MODE`, (3.87722, 0.15, 0.842063).
- Faces assimétricas: `CORNER_MODE` em (0.761, ±0.844, 0.072). `STRAIGHT_MODE` em (0.761, ±0.845, 0.072), (0.919, 0.817, 0.072) e (2.474, -0.346, 0.074). Todas a Z=0,072, na borda do assoalho.
- No resto, os dois STL passam: sem triângulo ilegal, fechados, 5 partes com normais consistentes.
- A prévia usou um script no scratchpad que remove, em memória, só a exigência de auto-interseção de `checks.SURFACE_REQUIREMENTS` e chama `run.execute` com a malha `coarse`, 6 núcleos e 60 iterações. O runner não tem opção para pular o `surfaceCheck` e nada da prévia está no repositório.

**Próximo passo exato:** em `cfd/case/system/meshQualityDict`, acrescentar `maxBoundarySkewness 4;` depois do `#includeEtc`, para o `snappyHexMesh` usar na borda o mesmo limite que o `checkMesh` cobra. Conferir antes o valor herdado em `etc/caseDicts/meshQualityDict` da imagem, que acredito ser 20 e não verifiquei. Reconstruir a imagem, repetir a prévia nos dois STL e o corpo de teste. É uma hipótese ainda não testada. Se as faces continuarem, o problema vai para a `sim` com as coordenadas.

**Depois disso, em ordem:**
1. Proteger o CA-06: o `snappyHexMesh` para de refinar em `maxGlobalCells 30000000` sem falhar, e a malha fina do carro real pode ser cortada sem aviso. Rodar a malha `coarse` com um limite pequeno, ler a mensagem no log e fazer `checks.py` levantar `CheckError` quando ela aparecer.
2. Dar nome em `settings.py` às margens soltas de `_refinement_boxes` e aos deslocamentos de `locationInMesh` em `parameters.py`.
3. Unificar o volume de 100 GB, hoje repetido em `infra/compute.tf` e `infra/nd_cloud/pricing.py`.
4. Fazer `status` e `leftovers` mostrarem a conta consultada, para a evidência do CA-08 dizer qual conta foi conferida.
5. Rodar o `gitleaks detect` como o `seguranca.yml` faz, montando o repositório principal. Uma tentativa por pasta foi inconclusiva, porque entrou no `.venv`, que não é rastreado.
6. Rodar a prévia da malha `standard` na geometria real, antes de qualquer execução paga.
7. Quando a orquestradora repassar os hashes da geometria gerada no contêiner, rodar `surfaceCheck` e `checkMesh` citando o sha256.

**Não rode `nd_cloud up` com a geometria real antes dos itens da prévia:** a auto-interseção para o caso logo no início, mas a assimetria só aparece depois da malha, já com a máquina paga.

**Máquina local:** nenhum contêiner ou volume desta sessão ativo. Havia um contêiner `d9bf61ec2ad9` da imagem `neural-delta-cfd`, com `sleep 3600`, montando o scratchpad de outra sessão. Não foi encerrado.

## O que foi feito
| Caminho | Conteúdo |
|---|---|
| `cfd/Dockerfile` e `.dockerignore` | Imagem oficial por digest, `python3` fixado, usuário não root `cfd` |
| `cfd/case/` | Caso `simpleFoam` com k-ômega SST, solo móvel, rodas girando, 70 m/s, forças, linhas de corrente, Cp na superfície e plano de esteira. GPL-3.0-or-later, com `LICENSE` na pasta |
| `cfd/nd_cfd/` | Executor: valida a geometria e o SHA-256, gera `system/caseParameters`, malha, barra em erro de `surfaceCheck` e `checkMesh`, resolve em MPI, grava checkpoint por tempo de relógio, retoma e empacota o resultado |
| `cfd/test_body/generate.py` | Corpo de teste sintético nos dois modos |
| `cfd/tests/` | 28 testes de unidade |
| `cfd/OUTPUT.md` | Formato de entrada e de saída |
| `cfd/sample-output/` | Um `result.tar.gz` por modo, malha `coarse`, corpo de teste |
| `infra/bootstrap/` | Bucket de estado e orçamento de US$ 20 com avisos em 50%, 80% e 100% |
| `infra/*.tf` | Bucket privado, versionado e criptografado, papel de privilégio mínimo, grupo sem entrada, c7a.8xlarge spot ou sob demanda |
| `infra/templates/run-jobs.sh.tftpl` | Script da instância: constrói a imagem, roda os pares, sincroniza checkpoint e log a cada 60 s e se encerra |
| `infra/nd_cloud/` | `up` com estimativa e confirmação, `status`, `fetch` com hash e `leftovers`. 12 testes em `infra/tests/` |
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
### CA-03, passa no corpo de teste, aberto na geometria real
`checkMesh` no corpo de teste, na saída de exemplo: `cells: 123000` e `Mesh OK.` no `CORNER_MODE`, `cells: 116696` e `Mesh OK.` no `STRAIGHT_MODE`. O `surfaceCheck` sai com código 0 mesmo com erro, por isso o executor exige as três frases no log. Geometria real na tabela do topo.

### CA-04, preparado, execução é do autor
`uv run --directory infra python -m nd_cloud up --geometry-dir <pasta>` mostra a conta, consulta o preço, mostra duração, custo e teto, pede confirmação e só então chama o `terraform apply`, que pede de novo. Testado com chamadas falsas da AWS, `infra/tests/test_up.py`.

### CA-06, preparado, com um risco aberto
O par `CORNER_MODE:fine` é suportado. O risco do `maxGlobalCells` está no item 1 do próximo passo.

### CA-07, provado localmente, falta na nuvem
- Executor: checkpoints nas iterações 54 e 101, `docker kill` na 139, nova execução com `resuming from iteration 101`. Forças e resíduos com 300 linhas, sem falha nem repetição.
- Script da instância, com `aws`, `docker` e `shutdown` falsos e sem rede: instância 1 morta depois de enviar `state-000061.tar`, instância 2 com `resuming from iteration 61`, `force rows 300 gaps 0` e `resumed_from_iterations [61]`, instância 3 com `CORNER_MODE/coarse already has a result`.
- Caminho de falha: com um STL de hash errado, o log subiu para o bucket e a máquina chamou `shutdown -h now`.

Durante o segundo teste, o `aws` falso falhou uma vez porque um checkpoint antigo foi apagado no meio da cópia. O laço real registra a falha e tenta de novo.

### CA-08, preparado
`uv run --directory infra python -m nd_cloud leftovers` aceita só o bucket de estado e o orçamento. Testado com respostas falsas.

### CA-09, preparado
Tabela de custo estimado e real no runbook, seção 9.

### Verificação local
```text
cfd:   ruff check: All checks passed!  ruff format: 23 files already formatted
       pyright: 0 errors  pytest: 28 passed
infra: ruff check: All checks passed!  ruff format: 10 files already formatted
       pyright: 0 errors  pytest: 12 passed
terraform fmt -check -recursive: ok
terraform validate, infra e infra/bootstrap: Success! The configuration is valid.
trivy config e trivy fs (vuln,secret,misconfig, HIGH e CRITICAL) em cfd e infra: exit 0
docker build -t neural-delta-cfd cfd: ok
```

## Tempos locais
Docker Desktop com 6 CPUs e 8 GB.

| Execução | Tempo |
|---|---|
| Corpo de teste, `coarse`, 4 núcleos, 300 iterações | De 185 a 385 s por modo, conforme a carga da máquina |
| Geometria real, `coarse`, 6 núcleos, `snappyHexMesh` | 238 s na primeira medição, e cerca de 1 min no total nas repetições |
| Corpo de teste, `standard`, só o `castellatedMesh`, 6 núcleos | 569 s, 1.272.301 células |

A malha `standard` completa não foi medida. A duração por par usada na estimativa (`coarse` 0,1 h, `standard` 1,5 h, `fine` 3,0 h) é palpite. A geração da malha precisa ficar abaixo de 15 minutos na instância para o CA-07 valer.

## Desvios e decisões
- Imagem `openfoam-run` em vez de `openfoam-default`, e o tutorial `motorBike` tirado do pacote oficial de tutoriais, porque a imagem não o traz.
- Linhas de corrente gravadas em VTK e convertidas para CSV com a coluna `track`, porque os formatos de texto não separam as linhas.
- A imagem da CFD é construída na própria instância, sem registro.
- `infra/bootstrap/`, pilha de vida longa, aprovada. O CA-08 aceita o bucket de estado e o orçamento.
- O orçamento ignora créditos (`include_credit = false`), para o aviso disparar mesmo com crédito.
- A instância tem tempo máximo de 8 horas.
- Exceções AWS-0104 e AWS-0132 aprovadas, registradas no modelo de ameaças.
- Carro inteiro, sem plano de simetria. Plano de esteira normal ao X da FIA.

### Rotação das rodas
A primeira versão usava ω = V/R. Com o eixo a 0,350 m do chão e raio 0,36 m, a parede no plano do solo andava a 68,06 m/s, 2,8% de escorregamento contra o solo a 70 m/s. O valor medido de 66,24 m/s somava a isso a altura do centro da face mais baixa, em Z = -0,0357. Corrigido em `4de2314` para ω = V / (center_z - ground_height), com teste e erro quando o pneu não toca o chão. Medido depois: Ux = 68,13 m/s em Z = -0,0357, igual a 200 × (0,305 + 0,0357), o que dá 70 m/s no plano do solo. Na geometria 1.0.0, ω é 204,4 rad/s na frente e 202,9 rad/s atrás. Conferir de novo com a malha `standard` na geometria final.

## Linhas para `docs/referencias.md`
OpenFOAM v2606, Menter, EC2 Spot, AWS Budgets, Terraform e provedor AWS já estão lá. Python, uv, ruff, pyright e pytest passam a valer também para `cfd/` e `infra/`.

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

## Frase para o README
> The CFD case in `cfd/case/` is derived from the OpenFOAM motorBike tutorial and is licensed under GPL-3.0-or-later. The rest of the repository is MIT. The CFD runs on an OpenFOAM v2606 release candidate package.

## Não verificado
- Nada contra a conta: nome da AMI, IAM, IMDS, `s3 sync`, instalação do Docker no Amazon Linux 2023, encerramento da instância spot, cotas e preços reais. Um nome de AMI errado falha no `plan`, sem custo.
- Tempo e tamanho da malha `standard` completa e da `fine`.
- Valores físicos dos coeficientes. A saída de exemplo é de um corpo de teste e não representa o carro.

## Depende do autor
Cota de 32 vCPUs, sessão temporária, `bootstrap`, `apply`, teste de interrupção, malha fina, `destroy`, conferência de sobras e custo real.

## Sugestões para o CI
Os projetos Python de `cfd/` e `infra/` não estão no CI. Sugestão: `ruff`, `pyright` e `pytest` nos dois, e `terraform fmt -check` e `validate` em `infra/` e `infra/bootstrap/`. A mudança no CI é decisão do autor.
