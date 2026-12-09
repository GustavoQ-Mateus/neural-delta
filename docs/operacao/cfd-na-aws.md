# Runbook, CFD na AWS

Como subir, acompanhar, retomar, baixar e derrubar a CFD, conforme as ADRs 0009 e 0011. Só o autor executa os passos que usam a conta. Todos os comandos são de PowerShell, a partir da raiz do repositório.

## O que sobe
| Pilha | Vida | Recursos |
|---|---|---|
| `infra/bootstrap/` | Longa, aplicada uma vez | Bucket do estado do Terraform e o alerta de orçamento de US$ 20 por mês, com avisos em 50%, 80% e 100% |
| `infra/` | Só durante a execução | Uma c7a.8xlarge em us-east-1, o bucket de entrada, checkpoint, resultado e log, o papel da instância e um grupo de segurança sem porta de entrada |

A instância constrói a imagem de `cfd/`, executa os pares de modo e malha em ordem, envia o estado ao bucket e se encerra sozinha. Ela também se encerra se algo falhar ou ao fim de 8 horas.

## Antes de começar
- AWS CLI 2, Terraform 1.17, uv e Git.
- Cota de pelo menos 32 vCPUs para instâncias padrão em us-east-1, sob demanda e spot. Conta nova costuma ter menos. Confira no console, em Service Quotas, ou pelo comando, e peça aumento se faltar:
  ```powershell
  aws service-quotas get-service-quota --service-code ec2 --quota-code L-34B43A08 --region us-east-1
  aws service-quotas get-service-quota --service-code ec2 --quota-code L-1216C47A --region us-east-1
  ```
  A primeira é a de spot e a segunda a de sob demanda.

### Sessão temporária
Nunca use chave de longa duração. Abra a sessão com `aws login`, ou `aws sso login` se a conta usar o IAM Identity Center, e entregue as credenciais temporárias ao Terraform só nesta janela:

```powershell
aws login
aws configure export-credentials --format powershell | Invoke-Expression
aws sts get-caller-identity
```

Confira que a conta mostrada é a sua conta pessoal antes de qualquer passo. Feche a janela ao terminar.

## 1. Pilha de vida longa, uma vez
O e-mail dos alertas é informado agora e nunca é commitado.

```powershell
terraform -chdir=infra/bootstrap init
$env:TF_VAR_alert_email = Read-Host "E-mail dos alertas"
terraform -chdir=infra/bootstrap apply
Remove-Item Env:TF_VAR_alert_email
```

O estado desta pilha fica em `infra/bootstrap/terraform.tfstate`, fora do git. Guarde o arquivo. Se perder, recupere com `terraform import` do bucket `neural-delta-tfstate-<conta>` e do orçamento `<conta>:neural-delta-monthly`.

O orçamento ignora créditos, para o uso pago por crédito também disparar os avisos.

Ative uma vez a tag de alocação de custo `project`, no console de Billing, em Cost allocation tags. Ela só aparece para ativar depois do primeiro recurso criado e leva até 24 horas.

## 2. Geometria
Gere com o comando da `sim`, que grava `geometry.json` e um STL por modo em `ND_DATA_DIR\geometry\<versão>\`. Use o caminho completo da pasta nos próximos passos.

## 3. Estimar, confirmar e subir
O comando recusa rodar com alteração não commitada em `cfd/`, porque o commit vai para o `case-meta.json`.

```powershell
uv run --directory infra python -m nd_cloud up --geometry-dir C:\caminho\completo\data\geometry\<versão>
```

Ele mostra a conta e pede confirmação, consulta o preço spot do momento em cada zona, mostra a duração e o custo estimados e o teto pelo tempo máximo, pede confirmação e só então chama o `terraform apply`, que mostra o plano e pede `yes` de novo. **Copie a saída com a estimativa para o changelog da spec**, CA-04 e CA-09.

Por padrão roda `CORNER_MODE` e `STRAIGHT_MODE` na malha `standard`. Outras opções:

| Opção | Efeito |
|---|---|
| `--job CORNER_MODE:fine` | Escolhe os pares de modo e malha. Pode repetir |
| `--on-demand` | Compra sob demanda direto, a reserva da ADR 0011 |
| `--zone us-east-1c` | Fixa a zona. O padrão é a zona spot mais barata |
| `--hours 3` | Troca a duração estimada |
| `--max-hours 10` | Troca o tempo máximo ligado, até 12 |

Se não houver capacidade spot, o comando oferece a mesma instância sob demanda, com nova estimativa e nova confirmação.

A duração estimada ainda não foi medida na nuvem. Depois da primeira execução, compare com `started_at` e `finished_at` do `case-meta.json`.

## 4. Acompanhar
```powershell
uv run --directory infra python -m nd_cloud status
```

Mostra a conta e o papel consultados na primeira linha, o estado da instância, os resultados e checkpoints no bucket e as últimas linhas do log do solver e do log da instância. A instância leva alguns minutos instalando o Docker e construindo a imagem, e a malha é gerada antes do primeiro checkpoint. O primeiro checkpoint aparece cerca de 10 minutos depois do início do solver.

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
terraform -chdir=infra destroy
```

As variáveis da última execução estão em `infra\run.auto.tfvars.json`, fora do git, e a pasta de geometria precisa continuar existindo.

## 8. Conferir que nada ficou ativo, CA-08
```powershell
uv run --directory infra python -m nd_cloud leftovers
```

Aceita só o bucket de estado e o orçamento `neural-delta-monthly`. Qualquer outro recurso do projeto aparece na lista e o comando sai com código 1. A primeira linha da saída traz a conta e o papel consultados, e a conta tem de ser a mesma da subida. Copie a saída inteira para o changelog.

## 9. Custo, CA-09
Depois de 24 horas, no console da AWS, em Cost Explorer, filtre pela tag `project = neural-delta` no dia da execução. Confira também em Budgets que o `neural-delta-monthly` existe.

| Data | Pares de modo e malha | Compra e zona | Duração estimada | Custo estimado | Duração real | Custo real |
|---|---|---|---|---|---|---|
| | | | | | | |

Copie as linhas preenchidas para o changelog da spec.

## Quando algo der errado
| Sintoma | O que fazer |
|---|---|
| `VcpuLimitExceeded` ou `MaxSpotInstanceCountExceeded` | Cota insuficiente. Peça aumento em Service Quotas |
| `Your query returned no results` no `data.aws_ami` | O nome da imagem fixada não existe. Liste com `aws ec2 describe-images --owners amazon --filters "Name=name,Values=al2023-ami-2023.12.*-kernel-6.12-x86_64" --query "Images[].Name" --region us-east-1` e ajuste `ami_release` |
| Instância encerrada sem resultado | `status` mostra o log da instância, com o erro. Erro de `surfaceCheck` ou `checkMesh` é da geometria ou da malha, e o log completo está em `logs/<versão>/<modo>/<malha>/` |
| Instância encerrada pelo tempo máximo | Rode o `up` de novo. Ele retoma do último checkpoint |
| `the checkpoint belongs to ...` | A geometria ou o par mudou com a mesma versão. Apague `checkpoints/<versão>/` no bucket ou gere uma versão nova |
| `Error acquiring the state lock` | Outro `apply` está rodando, ou um anterior foi interrompido. Confirme que não há outro antes de usar `terraform force-unlock` |
