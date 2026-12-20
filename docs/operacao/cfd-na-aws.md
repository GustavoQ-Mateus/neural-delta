# Runbook, CFD na AWS

Como subir, acompanhar, retomar, baixar e derrubar a CFD, conforme as ADRs 0009 e 0011. Só o autor executa os passos que usam a conta. Todos os comandos são de PowerShell, a partir da raiz do repositório, numa janela com a sessão da seção Acesso à conta.

## O que sobe
| Pilha | Vida | Recursos |
|---|---|---|
| `infra/bootstrap/` | Longa, aplicada uma vez | Bucket do estado do Terraform, o alerta de orçamento de US$ 20 por mês, com avisos em 50%, 80% e 100%, o papel `neural-delta-operator` e o limite de permissões do papel da instância |
| `infra/` | Só durante a execução | Uma c7a.16xlarge, com 64 núcleos e 128 GiB, em us-east-1, o bucket de entrada, checkpoint, resultado e log, o papel da instância e um grupo de segurança sem porta de entrada |

A instância constrói a imagem de `cfd/`, executa os pares de modo e malha em ordem, envia o estado ao bucket e se encerra sozinha. Ela também se encerra se algo falhar ou ao fim de 8 horas.

## Antes de começar
- AWS CLI 2, Terraform 1.17, uv e Git.
- Cota de pelo menos 64 vCPUs para instâncias padrão em us-east-1, sob demanda e spot, porque a c7a.16xlarge tem 64. Conta nova costuma ter menos, e `apply` com a cota baixa só falha depois do plano. Os códigos são `L-34B43A08` para spot e `L-1216C47A` para sob demanda.

  1. Conferir o valor atual, uma vez por código:
     ```powershell
     aws service-quotas get-service-quota --service-code ec2 --quota-code L-34B43A08 --region us-east-1
     aws service-quotas get-service-quota --service-code ec2 --quota-code L-1216C47A --region us-east-1
     ```
     O campo `Value` tem de ser 64 ou mais.
  2. Se faltar, pedir o aumento com o perfil do usuário do autor, também uma vez por código:
     ```powershell
     aws service-quotas request-service-quota-increase --service-code ec2 --quota-code L-34B43A08 --desired-value 64 --region us-east-1
     aws service-quotas request-service-quota-increase --service-code ec2 --quota-code L-1216C47A --desired-value 64 --region us-east-1
     ```
     No console o mesmo pedido fica em Service Quotas, AWS services, Amazon EC2, nas cotas "All Standard (A, C, D, H, I, M, R, T, Z) Spot Instance Requests" e "Running On-Demand Standard (A, C, D, H, I, M, R, T, Z) instances", com o botão Request increase at account level.
  3. Acompanhar o pedido até o estado `APPROVED`:
     ```powershell
     aws service-quotas list-requested-service-quota-change-history --service-code ec2 --region us-east-1
     ```
     Enquanto estiver `PENDING` ou `CASE_OPENED`, não rode o `up`.
- O alerta de orçamento precisa contar o gasto antes dos créditos. A API do AWS Budgets liga `IncludeCredit` por padrão, o que desconta o crédito do gasto e pode impedir que o alerta dispare em conta com crédito. O Terraform de `infra/bootstrap/` desliga a opção, com `include_credit = false`. Confira na conta depois do `bootstrap`:
  ```powershell
  aws budgets describe-budget --account-id <conta> --budget-name neural-delta-monthly --query Budget.CostTypes --region us-east-1
  ```
  O campo `IncludeCredit` tem de ser `false`. No console, em Billing and Cost Management, Budgets, `neural-delta-monthly`, Edit, Advanced options, a caixa Credits fica desmarcada. O alerta avisa e não para o gasto, e o Budgets atualiza os valores a cada 8 a 24 horas.

### Acesso à conta
Nunca use chave de longa duração, nem o root. A conta segue o `AWS_CONTA.md` do padrão de projetos do autor. Nenhum perfil pessoal, número de conta ou ARN entra no repositório, então os exemplos usam `<perfil-do-autor>` e `<conta>`.

| Quem | Como entra | Para quê |
|---|---|---|
| Usuário IAM do autor, com MFA e sem chave de acesso | `aws login --profile <perfil-do-autor>` | Aplicar o `infra/bootstrap/`, pedir aumento de cota e administrar a conta |
| Papel `neural-delta-operator`, criado pelo bootstrap | Perfil `neural-delta`, que assume o papel sozinho | Todo o resto, ou seja `nd_cloud`, `terraform` de `infra/` e os comandos `aws` deste runbook |

O `nd_cloud` recusa o root, conta diferente de `ND_AWS_ACCOUNT_ID` e qualquer identidade que não seja o papel `neural-delta-operator`. O Terraform de `infra/` recusa o root e qualquer identidade fora desse papel no `plan` e no `apply`. O bootstrap recusa tudo que não seja um usuário IAM, porque quem o aplica vira o único que pode assumir o papel.

#### Perfis, uma vez
Depois do passo 1, monte no `~/.aws/config` os três perfis abaixo. A credencial temporária nunca aparece no terminal, e nada é gravado no `~/.aws/credentials`. O `aws login` pede a AWS CLI 2.32.0 ou mais nova.

```ini
[profile <perfil-do-autor>]
login_session = <preenchido pelo aws login>
region = us-east-1

[profile <perfil-do-autor>-processo]
credential_process = aws configure export-credentials --profile <perfil-do-autor> --format process

[profile neural-delta]
role_arn = <saída operator_role_arn do bootstrap>
source_profile = <perfil-do-autor>-processo
region = us-east-1
```

Se o perfil `neural-delta` já existe como sessão de `aws login`, apague esse perfil antes, porque nas execuções de 2026-12-09 e 2026-12-10 ele era o login do root. Não deixe nenhum perfil `default`.

#### Cada sessão
```powershell
aws login --profile <perfil-do-autor>
Remove-Item Env:AWS_ACCESS_KEY_ID, Env:AWS_SECRET_ACCESS_KEY, Env:AWS_SESSION_TOKEN, Env:AWS_CREDENTIAL_EXPIRATION -ErrorAction SilentlyContinue
$env:AWS_PROFILE = "neural-delta"
$env:ND_AWS_ACCOUNT_ID = "<conta>"
aws sts get-caller-identity --query Arn --output text
```

A última linha tem de mostrar `assumed-role/neural-delta-operator/`. A limpeza das quatro variáveis tira credencial exportada antes, que teria precedência sobre o perfil. Quando a sessão do `aws login` vence no meio de uma execução, os comandos passam a falhar por credencial expirada. Repita só o `aws login` e rode o comando de novo. A instância não depende da janela, porque roda com o próprio papel, e perder a sessão não interrompe a simulação. O `nd_cloud` mostra a conta mascarada, só com os quatro últimos dígitos, e essa é a forma que vai para o changelog. A URL que o `fetch` mostra e o plano do `terraform apply` trazem a conta inteira no nome do bucket e nos ARNs, então não vão para changelog, print nem vídeo. Feche a janela ao terminar.

#### Transição até o papel existir
Enquanto o usuário IAM do autor e o papel `neural-delta-operator` não existem na conta, e enquanto a cadeia de perfis acima não foi testada como manda a seção 4 do `AWS_CONTA.md`, o fluxo antigo continua valendo só para o autor, para aplicar o bootstrap com o usuário IAM novo:

```powershell
aws login --profile <perfil-do-autor>
Remove-Item Env:AWS_ACCESS_KEY_ID, Env:AWS_SECRET_ACCESS_KEY, Env:AWS_SESSION_TOKEN, Env:AWS_CREDENTIAL_EXPIRATION -ErrorAction SilentlyContinue
aws configure export-credentials --profile <perfil-do-autor> --format powershell | Invoke-Expression
aws sts get-caller-identity --query Arn --output text
```

O `Arn` tem de ser `:user/` do usuário IAM do autor, nunca `:root`. As variáveis exportadas valem só nesta janela e têm precedência sobre qualquer perfil. Feche a janela logo depois do bootstrap. Nesse período o `nd_cloud` recusa rodar, de propósito, porque nenhuma identidade é o papel do projeto. Quando o teste da cadeia de perfis passar, apague esta subseção.

A primeira execução na AWS, em 2026-12-09, e o `destroy` de 2026-12-10 entraram como o usuário root da conta. A documentação da AWS diz que o root não precisa de permissão extra no `aws login`, e por isso funcionou, mas o root não faz o trabalho do dia a dia. O usuário IAM do autor recebe a política gerenciada `SignInLocalDevelopmentAccess` (`arn:aws:iam::aws:policy/SignInLocalDevelopmentAccess`), que só libera as ações `signin:AuthorizeOAuth2Access` e `signin:CreateOAuth2Token`, e a permissão de assumir o papel do projeto. A origem está em `docs/referencias.md`.

### O que o papel pode fazer
O papel `neural-delta-operator` fica em `infra/bootstrap/operator.tf`. Ele lê preços, cotas, a EC2 e as listas que o `leftovers` confere, usa o estado em `cfd/` no bucket de estado, cria e apaga só o bucket da execução, o papel e o perfil de instância `neural-delta-cfd-runner` e o grupo de segurança e a instância com a tag `project`, só da família c7a. O papel da instância só pode ser criado com o limite de permissões `neural-delta-cfd-runner-boundary`, também do bootstrap, que não deixa a instância fazer mais do que usar o bucket da execução. Assim o papel do operador não consegue criar um papel de instância com mais poder e se promover por ele. Pedir aumento de cota fica com o usuário do autor.

## 1. Pilha de vida longa, uma vez
Aplicada pelo usuário IAM do autor, nunca pelo root. Ela cria o bucket do estado, o alerta de orçamento, o papel `neural-delta-operator` com confiança só no usuário que aplicou e o limite de permissões do papel da instância. O e-mail dos alertas é informado agora e nunca é commitado.

```powershell
$env:AWS_PROFILE = "<perfil-do-autor>"
terraform -chdir=infra/bootstrap init
$env:TF_VAR_alert_email = Read-Host "E-mail dos alertas"
terraform -chdir=infra/bootstrap apply
Remove-Item Env:TF_VAR_alert_email
aws configure set role_arn (terraform -chdir=infra/bootstrap output -raw operator_role_arn) --profile neural-delta
aws configure set source_profile <perfil-do-autor>-processo --profile neural-delta
aws configure set region us-east-1 --profile neural-delta
```

As três últimas linhas montam o perfil `neural-delta` da seção Acesso à conta. Na transição, troque a primeira linha pelo fluxo de transição acima.

A pilha já existe desde 2026-12-09, aplicada pelo root. Reaplicar com o usuário IAM só acrescenta o papel e o limite, sem recriar o bucket nem o orçamento, porque o estado local é o mesmo. O `infra/` passa a exigir o limite `neural-delta-cfd-runner-boundary`, então o `up` só funciona depois dessa reaplicação.

O estado desta pilha fica em `infra/bootstrap/terraform.tfstate`, fora do git. Guarde o arquivo. Se perder, recupere com `terraform import` do bucket `neural-delta-tfstate-<conta>` e do orçamento `<conta>:neural-delta-monthly`.

O orçamento ignora créditos, para o uso pago por crédito também disparar os avisos. A conferência está em Antes de começar.

Ative uma vez a tag de alocação de custo `project`, no console de Billing, em Cost allocation tags. Ela só aparece para ativar depois do primeiro recurso criado e leva até 24 horas.

## 2. Geometria
Gere com o comando da `sim`, que grava `geometry.json` e um STL por modo em `ND_DATA_DIR\geometry\<versão>\`. Use o caminho completo da pasta nos próximos passos.

## 3. Estimar, confirmar e subir
O comando recusa rodar com alteração não commitada em `cfd/`, porque o commit vai para o `case-meta.json`.

```powershell
uv run --directory infra python -m nd_cloud up --geometry-dir C:\caminho\completo\data\geometry\<versão>
```

Ele confere a identidade, mostra a conta mascarada e pede confirmação, consulta o preço spot do momento em cada zona, mostra a duração e o custo estimados e o teto pelo tempo máximo, pede confirmação e só então chama o `terraform apply`, que mostra o plano e pede `yes` de novo. **Copie a saída com a estimativa para o changelog da spec**, CA-04 e CA-09.

Por padrão roda `CORNER_MODE` e `STRAIGHT_MODE` na malha `standard`. O comando mostra também os núcleos da instância, lidos da AWS, e a escala que a estimativa de duração usa: segundos por iteração medidos na instância de 64 núcleos, proporcionais ao número de células.

**Fluxo da spec 0.2.1.** Tudo roda sob demanda, com um `up` por par, nesta ordem. Depois de cada par, baixe o resultado e só então rode o par seguinte. Não rode `destroy` entre os `up`, porque ele apaga o bucket com os resultados e checkpoints. Um resultado ou checkpoint de outra configuração do caso é ignorado pela instância, então os arquivos que já estão no bucket de uma execução antiga não são reaproveitados.

1. `up --on-demand --job CORNER_MODE:standard`, com o teste de interrupção da seção 5 (CA-07).
2. `up --on-demand --job STRAIGHT_MODE:standard`.
3. `up --on-demand --job CORNER_MODE:fine`.

**Primeira execução paga.** Ela começa pela malha `standard`, que é a padrão. A instância malha e roda o `checkMesh` de um par antes do solver. Se o `surfaceCheck`, o `checkMesh` ou a verificação do limite de células falhar, o executor sai com erro antes do `simpleFoam`, a instância envia os logs ao bucket e se encerra sozinha, e o custo fica nos minutos da malha. O autor confere o log do `checkMesh` no S3:

```powershell
$bucket = terraform -chdir=infra output -raw bucket
aws s3 cp "s3://$bucket/logs/<versão>/CORNER_MODE/standard/log.checkMesh" -
aws s3 cp "s3://$bucket/logs/<versão>/STRAIGHT_MODE/standard/log.checkMesh" -
```

O texto tem de terminar em `Mesh OK.`, com a assimetria máxima de até 4. Limite: a malha do `STRAIGHT_MODE` só é verificada depois que o solver do `CORNER_MODE` termina, porque os pares rodam em ordem. Para ver a malha de um modo sem pagar o solver do outro, suba um modo por vez com `--job`.

Outras opções:

| Opção | Efeito |
|---|---|
| `--job CORNER_MODE:fine` | Escolhe os pares de modo e malha. Pode repetir |
| `--on-demand` | Compra sob demanda direto, a reserva da ADR 0011. Aceita um par de modo e malha por `up` |
| `--zone us-east-1c` | Fixa a zona. O padrão é a zona spot mais barata |
| `--hours 3` | Troca a duração estimada |
| `--max-hours 10` | Troca o tempo máximo ligado, até 12. Em spot o padrão é 8. Sob demanda o padrão é calculado para a execução, e a opção só baixa esse teto |

**Spot e sob demanda.** Em spot o plano completo roda num `up` só, com o teto de 8 horas, e a estimativa dos três pares, a US$ 1,00 por hora de referência, fica perto de US$ 4. Sob demanda é a reserva, e roda um `up` por modo e por malha:

- `--on-demand` com mais de um par é recusado, e o comando imprime uma linha `up ... --on-demand --job <modo>:<malha>` para cada par.
- Se não houver capacidade spot e o plano tiver um par só, o comando oferece a mesma instância sob demanda, com nova estimativa e nova confirmação. Se o plano tiver vários pares, ele imprime as linhas por par e termina sem comprar nada.
- O teto de horas sob demanda é calculado para aquela execução: 1,5 vez a duração estimada, arredondado para cima, e no máximo o que cabe em cerca de US$ 10 (hoje 3 horas, a US$ 3,3 por hora). Nenhuma confirmação mostra mais de cerca de US$ 10.
- Se a estimativa passar do teto, o comando avisa. Quando a instância se desliga no teto, rode o mesmo `up` de novo, e a execução retoma do último checkpoint no bucket. **Não rode `destroy` entre as duas**, porque ele apaga o bucket com os checkpoints. A retomada por um segundo `up` não foi testada na AWS.

A estimativa usa a medição da `standard` na c7a.16xlarge de 64 núcleos: 0,446 s por iteração do solver e 216 s de `snappyHexMesh`, para 3.757.970 células. Compare com `started_at` e `finished_at` do `case-meta.json` de cada par e registre a diferença no changelog.

## 4. Acompanhar
```powershell
uv run --directory infra python -m nd_cloud status
```

Mostra a conta mascarada e o papel consultados na primeira linha, o estado da instância, os resultados e checkpoints no bucket e as últimas linhas do log do solver e do log da instância. A instância leva alguns minutos instalando o Docker e construindo a imagem, e a malha é gerada antes do primeiro checkpoint. O primeiro checkpoint aparece cerca de 10 minutos depois do início do solver.

## 5. Testar a interrupção e a retomada, CA-07
1. Suba com um modo só: `... nd_cloud up --geometry-dir <pasta> --job CORNER_MODE:standard`.
2. Espere o `status` mostrar um arquivo `state-*.tar`, e depois mais alguns minutos.
3. Anote a última linha `Time = N` do log do solver e a hora.
4. Interrompa a instância:
   ```powershell
   aws ec2 terminate-instances --instance-ids (terraform -chdir=infra output -raw instance_id) --region us-east-1
   ```
5. Rode o mesmo comando `up` do passo 1. Ele estima, pede confirmação e cria outra instância.
6. No `status`, o log da instância mostra `resuming from iteration M`.
7. O trabalho perdido é o das iterações entre `M` e `N`. Com o tempo por iteração do log, confira que são no máximo 15 minutos.
8. Registre `N`, `M`, o tempo perdido e o `resumed_from_iterations` do `case-meta.json` no changelog.

Se a interrupção acontecer durante a geração da malha, antes do primeiro `mesh.tar`, a malha é refeita. Anote no changelog quanto a malha levou, porque ela precisa ficar abaixo de 15 minutos.

Uma interrupção real do spot segue o mesmo caminho: rode o `up` de novo.

## 6. Baixar o resultado
Antes de derrubar, porque o `destroy` apaga o bucket.

```powershell
uv run --directory infra python -m nd_cloud fetch --data-dir C:\caminho\completo\data
```

Os arquivos vão para `data\cfd\<versão>\<modo>\<malha>\result.tar.gz`, com os logs em `data\cfd\logs\`. O comando mostra o SHA-256 e a URL de cada resultado, que o pós-processamento registra no manifesto. A URL identifica o objeto e deixa de responder depois do `destroy`.

Para o CA-06, rode também a malha fina antes de derrubar:

```powershell
uv run --directory infra python -m nd_cloud up --geometry-dir <pasta> --job CORNER_MODE:fine
```

Um par que já tem resultado no bucket não é recalculado.

## 7. Derrubar
```powershell
uv run --directory infra python -m nd_cloud destroy
```

O comando confere a identidade antes e então chama o `terraform destroy`, que mostra o plano e pede `yes`. Não rode o `terraform destroy` direto, porque a conferência do Terraform não roda no `destroy`.

As variáveis da última execução estão em `infra\run.auto.tfvars.json`, fora do git, e a pasta de geometria precisa continuar existindo.

## 8. Conferir que nada ficou ativo, CA-08
```powershell
uv run --directory infra python -m nd_cloud leftovers
```

Aceita só o bucket de estado, o orçamento `neural-delta-monthly`, o papel `neural-delta-operator` e a política `neural-delta-cfd-runner-boundary`. Qualquer outro recurso do projeto aparece na lista e o comando sai com código 1. A primeira linha da saída traz a conta mascarada e o papel consultados, e a conta tem de ser a mesma da subida. Copie a saída inteira para o changelog.

## 9. Custo, CA-09
### Estimativa para a c7a.16xlarge
Base medida na instância: malha `standard` do `CORNER_MODE`, 3.757.970 células, 64 núcleos, 0,446 s por iteração do solver (877 s e 893 s para 2000 iterações em duas execuções) e 216 s no `snappyHexMesh`. A estimativa escala esses tempos pelo número de células e pelas 7000 iterações da spec 0.2.1. A malha `fine` tem base de 0,64 m em vez de 0,8 m, o que dá cerca de 7,34 milhões de células, 1,95 vez a `standard`. Mais núcleos ou outra instância exigem nova medição, porque a escala paralela não é modelada. O preço do `up` é o consultado na hora. Os valores abaixo usam sob demanda de US$ 3,28 por hora, mais US$ 0,016 por hora de IPv4 e disco, de referência pública de terceiros que o comando confirma na AWS.

| Par, um `up` cada | Duração | Custo sob demanda | Teto de horas |
|---|---|---|---|
| `CORNER_MODE` `standard` | 1,18 h | US$ 3,89 | 2 h |
| `STRAIGHT_MODE` `standard` | 1,18 h | US$ 3,89 | 2 h |
| `CORNER_MODE` `fine` | 2,06 h | US$ 6,80 | 3 h |
| Total dos três | 4,42 h | US$ 14,58 | |

A tabela da spec 0.2.1 dá 1,1 h e US$ 3,6 para a `standard`. A diferença é a malha: os 216 s do `snappyHexMesh` e os 0,25 h de preparação da instância entram na estimativa do comando e não na tabela da spec. A `fine` cai na faixa de 2,0 a 2,3 h da spec. O teto sob demanda é 1,5 vez a duração, arredondado para cima, e no máximo o que cabe em cerca de US$ 10, então a `fine` cabe nas 3 horas sem aviso. A soma estimada dos três `up` fica abaixo do orçamento de US$ 20, mas o teto de cada um somado (2 h, 2 h e 3 h) passaria disso. Por isso o fluxo é um par por vez, conferindo o resultado e o custo real entre eles.

### Memória
O pico medido do contêiner no `coarse` da 1.0.2, 190 mil células e 6 processos, é de 595 MiB, somando malha e solver. Por célula são cerca de 3,2 KiB, já com o custo fixo dos processos. Na `fine`, com 7,34 milhões de células, a conta linear dá cerca de 23 GiB. Somando 0,5 GiB por processo de reserva para os 64 processos e 3 GiB de sistema e Docker, o total fica perto de 58 GiB, contra 128 GiB da instância. As `standard` de 3,76 milhões de células rodaram dentro da VM do Docker de 8 GiB, o que também limita o pico delas a menos de 8 GiB. É uma estimativa por escala linear. A instância não tem acesso de entrada e o script dela não registra o pico de memória, então o valor real da `standard` na c7a.16xlarge fica sem medida até o script passar a registrá-lo.

### Registro
Depois de 24 horas, no console da AWS, em Cost Explorer, filtre pela tag `project = neural-delta` no dia da execução. Confira também em Budgets que o `neural-delta-monthly` existe.

| Data | Pares de modo e malha | Compra e zona | Duração estimada | Custo estimado | Duração real | Custo real |
|---|---|---|---|---|---|---|
| | | | | | | |

Copie as linhas preenchidas para o changelog da spec.

## Teste local do script da instância
Antes de qualquer execução paga, rode os testes de integração do script, que usam a imagem `neural-delta-cfd` e AWS, Docker e `shutdown` falsos, em `infra/tests/host/`:

```powershell
docker build -t neural-delta-cfd cfd
uv run --directory infra pytest -m integration
```

Eles levam cerca de 3 minutos e cobrem: execução normal com resultado e desligamento, falha do `checkMesh` (o `checkMesh` real roda e o veredito de falha é injetado), queda do solver no meio da execução (o `simpleFoam` é morto por `timeout` depois de 20 s) e entrada com hash errado. Em cada falha conferem que o log do caso e o `nd-run.log` sobem ao bucket falso, que nenhum resultado é publicado e que o `shutdown -h now` é chamado. O `finish` do script agenda um `shutdown -h +15` antes de subir os logs, para que uma rede travada não mantenha a máquina ligada. O `shutdown` agendado de 8 horas continua como último recurso. O que os testes não provam: o `shutdown` e o `aws` reais no Amazon Linux 2023, e se um segundo `shutdown` agendado substitui o primeiro.

## Quando algo der errado
| Sintoma | O que fazer |
|---|---|
| `the root user is refused`, `use the project profile` ou `the session belongs to account` | A janela não está com o perfil `neural-delta` ou a conta não é a de `ND_AWS_ACCOUNT_ID`. Refaça a seção Cada sessão |
| `set ND_AWS_ACCOUNT_ID` | Defina `$env:ND_AWS_ACCOUNT_ID` com a conta do projeto, como na seção Cada sessão |
| `AccessDenied` com o papel `neural-delta-operator` | Falta permissão no papel. Anote a ação negada e acrescente em `infra/bootstrap/operator.tf`, sem trocar pelo root |
| `VcpuLimitExceeded` ou `MaxSpotInstanceCountExceeded` | Cota insuficiente. Peça aumento em Service Quotas |
| `Your query returned no results` no `data.aws_ami` | O nome da imagem fixada não existe. Liste com `aws ec2 describe-images --owners amazon --filters "Name=name,Values=al2023-ami-2023.12.*-kernel-6.12-x86_64" --query "Images[].Name" --region us-east-1` e ajuste `ami_release` |
| Instância encerrada sem resultado | `status` mostra o log da instância, com o erro. Erro de `surfaceCheck` ou `checkMesh` é da geometria ou da malha, e o log completo está em `logs/<versão>/<modo>/<malha>/` |
| Instância encerrada pelo tempo máximo | Rode o `up` de novo. Ele retoma do último checkpoint |
| `the checkpoint belongs to ...` | A geometria ou o par mudou com a mesma versão. Apague `checkpoints/<versão>/` no bucket ou gere uma versão nova |
| `Error acquiring the state lock` | Outro `apply` está rodando, ou um anterior foi interrompido. Confirme que não há outro antes de usar `terraform force-unlock` |
