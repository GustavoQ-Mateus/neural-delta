# Modelo de ameaças

Status: Atualizado na spec 0.3.0
Data: 2026-12-23

Cobre o que existe na 0.1.0: o repositório público, o CI no GitHub Actions, as dependências de Python, Node, imagens Docker e ações, e o ambiente local que sobe com `docker compose up`. A 0.2.0 acrescenta a conta da AWS que roda a CFD, conforme as ADRs 0009 e 0011. A 0.3.0 acrescenta o download de dados públicos de terceiros por script, conforme a ADR 0012. O site publicado entra na spec que o publicar.

## Ativos
| Ativo | Por que importa |
|---|---|
| Código e histórico na `main` | É o que qualquer pessoa clona e roda. Alteração maliciosa chega a quem confia no projeto |
| Workflows do CI | Rodam código com o token do repositório e decidem se um PR pode entrar |
| Registro de experimentos em `data/mlflow/` | Sustenta toda métrica divulgada. Adulterado, o projeto passa a afirmar o que não mediu |
| Manifesto de dados em `data/manifest.json` | Define a versão dos dados de cada execução |
| Dados baixados em `data/raw/`, `web/public/track/lap.json` e `web/public/track/session.json` | Sustentam a volta de referência, a comparação entre carros e o diagnóstico da aerodinâmica. São de terceiros e não podem ser publicados com o repositório |
| Máquina do autor | Roda as dependências instaladas e guarda a sessão do `gh` e a sessão temporária da AWS |
| Conta da AWS | Qualquer recurso criado nela gera cobrança em nome do autor |
| Bucket `neural-delta-cfd-<conta>` | Entrada, checkpoint, resultado e log da CFD. Adulterado, o projeto publica forças que não calculou |
| Bucket `neural-delta-tfstate-<conta>` | Estado da pilha de execução, com identificadores da conta. O e-mail dos alertas fica só no estado local da pilha de vida longa |
| Papel `neural-delta-cfd-runner` | Credencial que a instância usa enquanto está ligada |
| Papel `neural-delta-operator` | Credencial temporária que o autor assume para rodar o Terraform de `infra/` e o `nd_cloud` |

## Fronteiras de confiança
1. Contribuição externa entrando por PR.
2. Pacotes baixados do PyPI e do npm, imagens do Docker Hub e do GitHub Container Registry e ações do GitHub Actions.
3. Portas abertas pelo `docker compose` na máquina do autor.
4. Dados públicos baixados por script, a partir da 0.3.0.
5. Sessão do autor falando com a API da AWS.
6. A instância da CFD, que fica na internet durante a execução e baixa imagem e pacotes.
7. O contêiner da CFD dentro da instância, sem rede.

## Ameaças, por STRIDE
| Id | Categoria | Ameaça | Mitigação na 0.1.0 | Onde verificar |
|---|---|---|---|---|
| A-01 | Falsificação | Commit ou push direto na `main` por quem não é o autor | Proteção da `main` com PR obrigatório, checks obrigatórios e sem force push, aplicada por `scripts/configurar-repo.sh` | `gh api repos/GustavoQ-Mateus/neural-delta/branches/main/protection` |
| A-02 | Adulteração | Dependência maliciosa ou sequestrada no PyPI ou no npm | Versões fixadas com `uv.lock` e `package-lock.json` commitados, instalação com `uv sync --locked` e `npm ci`, Trivy no CI e Renovate com alerta de vulnerabilidade na hora | `seguranca.yml`, `renovate.json` |
| A-03 | Adulteração | Imagem base trocada sob a mesma tag | Imagens com tag de versão e digest nos Dockerfiles | `sim/Dockerfile`, `web/Dockerfile` |
| A-04 | Adulteração | Ação de terceiro alterada sob a mesma tag | Ações de `ci-python.yml`, `ci-typescript.yml` e do job `codeql` fixadas por SHA, com a versão em comentário e `persist-credentials: false`. Os jobs `segredos` e `vulnerabilidades` ainda usam tag e ficam para a próxima spec que tocar o `seguranca.yml`. Atualização pelo Renovate | `.github/workflows/` |
| A-05 | Adulteração | PR externo que altera um workflow para rodar código com permissão de escrita | Workflows só com `pull_request`, nunca `pull_request_target`, permissões mínimas declaradas por workflow e job | `.github/workflows/` |
| A-06 | Repúdio | Resultado divulgado sem como saber de onde veio | Toda execução registra semente, commit, alteração não commitada, hash do manifesto, edição do regulamento e versão do modelo físico, e a linha de comando recusa rodar sem eles | CA-04 e CA-06 da spec 0.1.0 |
| A-07 | Divulgação | Segredo commitado por engano | `.env` no `.gitignore`, `.env.example` sem segredo, gitleaks no CI, hooks que bloqueiam `git add` de `.env`, chave e certificado | `seguranca.yml`, `.claude/hooks/guard_bash.py` |
| A-08 | Divulgação | Dado de terceiro, como telemetria ou PDF do regulamento, publicado no repositório | `data/` e `web/public/track/` no `.gitignore` e teste que falha se houver arquivo rastreado em um dos dois ou se um arquivo novo neles não for ignorado | CA-12 das specs 0.1.0 e 0.3.0 |
| A-09 | Divulgação | Interface do MLflow ou servidor de desenvolvimento da web acessíveis pela rede local, sem autenticação | Portas publicadas só em `127.0.0.1` no `compose.yaml` | `compose.yaml` |
| A-10 | Divulgação | Log com segredo ou dado pessoal | Logs estruturados só com os campos definidos pela aplicação, sem variável de ambiente inteira nem autor do commit | CA-07 da spec 0.1.0 e revisão do PR |
| A-11 | Negação de serviço | CI travado ou caro por dependência ou job sem limite | Jobs em `ubuntu-latest` hospedado pelo GitHub, sem runner próprio | `.github/workflows/` |
| A-12 | Elevação de privilégio | Processo do contêiner com root escrevendo no repositório montado | Imagens com usuário não root | `sim/Dockerfile`, `web/Dockerfile` |
| A-13 | Elevação de privilégio | Vulnerabilidade no código do projeto ou nos workflows | CodeQL para Python, JavaScript e TypeScript e GitHub Actions em todo PR e toda semana | `seguranca.yml` |
| A-14 | Divulgação | Falha relatada em issue pública antes de existir correção | `SECURITY.md` com relato privado de vulnerabilidade do GitHub, ligado no repositório, e template de issue que aponta segurança para ele | `SECURITY.md`, `.github/ISSUE_TEMPLATE/config.yml` |
| A-15 | Adulteração | Práticas da cadeia de suprimentos se degradando sem ninguém ver, como ação sem fixação ou proteção da `main` desligada | OpenSSF Scorecard no push para a `main` e toda semana, com resultado no code scanning. O job dele é o único com `id-token: write`, usado só para publicar o resultado | `.github/workflows/scorecard.yml` |

## Ameaças da conta AWS, 0.2.0
| Id | Categoria | Ameaça | Mitigação | Onde verificar |
|---|---|---|---|---|
| A-16 | Falsificação | Credencial da conta vazada ou commitada | Nenhuma chave de longa duração. O autor entra por `aws login` com usuário IAM e o projeto assume o papel `neural-delta-operator` por perfil com `role_arn`, sem credencial no terminal. Nenhuma chave no repositório, no CI ou na instância. Hooks do agente, `pre-commit` e `pre-push` com gitleaks, gitleaks no CI e tfstate, tfvars, tfplan e `backend.hcl` fora do git | `docs/operacao/cfd-na-aws.md`, `.githooks/`, `.gitignore` |
| A-17 | Falsificação | Execução paga na conta errada ou como root | O `nd_cloud` recusa root, conta diferente de `ND_AWS_ACCOUNT_ID` e identidade fora do papel do projeto, e o Terraform de `infra/` recusa root e identidade fora do papel no `plan` e no `apply`. O `destroy` passa pelo `nd_cloud destroy`, que confere antes. O comando mostra a conta mascarada e pede confirmação antes de estimar e de aplicar | `infra/nd_cloud/shell.py`, `infra/storage.tf`, testes |
| A-18 | Elevação de privilégio | Papel da instância usado para mexer em outra coisa da conta | O papel só lista o bucket do projeto, lê `source/`, `inputs/`, `checkpoints/` e `results/`, grava `checkpoints/`, `results/` e `logs/` e apaga só `checkpoints/` | `infra/iam.tf` |
| A-19 | Elevação de privilégio | Código no contêiner lendo a credencial da instância | IMDSv2 obrigatório com limite de um salto e contêiner com `--network none` e usuário não root | `infra/compute.tf`, `infra/templates/run-jobs.sh.tftpl` |
| A-20 | Adulteração | Acesso à instância pela internet | Grupo de segurança sem nenhuma regra de entrada, sem par de chaves SSH e sem SSM | `infra/compute.tf` |
| A-21 | Adulteração | Imagem ou pacote trocado entre o teste local e a execução | Imagem base por digest, `python3` com versão fixada, AMI de uma versão fixada do Amazon Linux 2023, cujos repositórios acompanham a versão, e pacotes assinados | `cfd/Dockerfile`, `infra/variables.tf` |
| A-22 | Divulgação | Bucket exposto ou tráfego em claro | Bloqueio de acesso público, política que nega HTTP, criptografia SSE-S3 e versionamento nos dois buckets | `infra/storage.tf`, `infra/bootstrap/main.tf` |
| A-23 | Repúdio | Resultado da nuvem sem origem conhecida | `case-meta.json` com commit do caso, hash do STL, versão do pacote e imagem base. O `up` recusa `cfd/` com alteração não commitada. O hash do resultado vai para o manifesto | `cfd/OUTPUT.md` |
| A-24 | Negação de serviço, no bolso | Instância esquecida ligada ou repetindo erro | A instância se encerra ao terminar, ao falhar e no tempo máximo de 8 horas, nada religa sozinho, alerta de orçamento que ignora créditos e comando que confere sobras | `infra/templates/run-jobs.sh.tftpl`, `infra/bootstrap/main.tf`, `infra/nd_cloud/leftovers.py` |
| A-25 | Elevação de privilégio | Papel do operador criando um papel de instância com mais poder e se promovendo por ele | O operador só cria e altera o papel `neural-delta-cfd-runner` com o limite `neural-delta-cfd-runner-boundary`, só passa esse papel para a EC2 e só lança c7a com a tag do projeto. A confiança do papel aceita só o usuário IAM do autor | `infra/bootstrap/operator.tf`, `infra/iam.tf` |
| A-26 | Divulgação | ID da conta em print, changelog ou README | A linha de identidade do `nd_cloud` mascara a conta e não mostra ARN. A URL do `fetch` e o plano do Terraform trazem a conta e ficam fora de changelog e print, como avisa o runbook. A documentação usa `<conta>` | `infra/nd_cloud/shell.py`, `docs/operacao/cfd-na-aws.md` |

## Ameaças dos dados públicos baixados, 0.3.0
| Id | Categoria | Ameaça | Mitigação | Onde verificar |
|---|---|---|---|---|
| A-27 | Adulteração | Dado trocado na origem ou no caminho | Só HTTPS, pista presa a um commit do racetrack-database, validação de formato e faixa de valores antes de gravar, hash no manifesto, arquivo alterado recusado antes de qualquer requisição ou uso, e volta escolhida conferida contra a volta e o tempo fixados no código | `sim/src/neural_delta/telemetry/fetch.py`, `openf1.py`, `racetrack.py`, testes |
| A-28 | Negação de serviço | Resposta que trava ou esgota a máquina | Tempo limite de 30 s por operação de rede e de 60 s no total, teto de 5 MB por resposta e de 20 mil linhas, e no máximo três tentativas, com espera crescente | `telemetry/download.py`, `telemetry/openf1.py`, testes |
| A-29 | Falsificação | Desvio do download para outro endereço | Só os dois hosts previstos, e redirecionamento para fora deles é recusado | `telemetry/download.py`, testes |
| A-30 | Negação de serviço | Abuso do serviço de terceiro pelo projeto | Pelo menos 2 s entre requisições, contando as repetidas, arquivo já baixado não é pedido de novo, cliente com nome genérico, sem dado do autor e sem credencial | `telemetry/download.py`, CA-02 |
| A-31 | Divulgação | Identidade real do piloto ou posição do carro fora da máquina de quem roda | O número do carro fica no código de download e no manifesto local, fora do log, do MLflow, dos arquivos da web e do nome dos arquivos baixados, que usam a posição do carro na ordem dos tempos. A posição não sai do contexto `telemetry`, conforme a ADR 0012 | CA-11 e CA-20 da spec 0.3.0, testes |

### Exceções do scanner, aprovadas pelo autor em 2026-12-08
| Regra | Onde | Motivo |
|---|---|---|
| AWS-0104, saída para qualquer endereço | `infra/compute.tf`, portas 443 e 80 | A instância baixa a imagem do Docker Hub, pacotes e fala com o S3. O espelho do Ubuntu é HTTP, com pacotes assinados. Não há entrada |
| AWS-0132, bucket sem chave própria no KMS | `infra/storage.tf` e `infra/bootstrap/main.tf` | A chave própria custa por mês e fica pendente de exclusão depois do `destroy`. Os dados são geometria própria e resultado de cálculo. Usa SSE-S3 |

## Riscos aceitos
- O hash do manifesto protege o dado só depois do primeiro download. A primeira resposta de cada fonte é aceita com as conferências de formato, faixa de valores e volta fixada, sem assinatura da origem.
- O registro do MLflow é um arquivo local sem assinatura. Quem tem acesso à máquina do autor pode alterá-lo. Aceito porque o projeto roda numa máquina só e todo resultado divulgado pode ser refeito pela semente e pelo commit.
- A instância sai para qualquer endereço nas portas 80 e 443. Um pacote malicioso nela poderia enviar para fora o conteúdo do bucket, que é geometria própria e resultado de cálculo, sem dado pessoal.
- O Terraform roda com a sessão do autor, que tem permissão ampla na conta pessoal. Não há papel de implantação separado.
- O alerta de orçamento avisa depois do gasto e não bloqueia. O limite de verdade é o tempo máximo da instância.
- O gitleaks roda pela imagem `zricethezav/gitleaks:latest`, sem versão fixada. Fica registrado para a próxima spec que tocar o `seguranca.yml`.

## Quando revisar
A cada spec que mudar a superfície de ataque, conforme a seção 7 do `AGENTS.md`. A próxima revisão é a da spec que publicar o site ou acrescentar uma fonte de dados.
