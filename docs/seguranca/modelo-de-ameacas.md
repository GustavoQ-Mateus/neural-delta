# Modelo de ameaças

Status: Atualizado na spec 0.1.1
Data: 2026-12-08

Cobre o que existe na 0.1.0: o repositório público, o CI no GitHub Actions, as dependências de Python, Node, imagens Docker e ações, e o ambiente local que sobe com `docker compose up`. A conta da AWS entra na 0.2.0, conforme a ADR 0009, e o site publicado entra na spec que o publicar.

## Ativos
| Ativo | Por que importa |
|---|---|
| Código e histórico na `main` | É o que qualquer pessoa clona e roda. Alteração maliciosa chega a quem confia no projeto |
| Workflows do CI | Rodam código com o token do repositório e decidem se um PR pode entrar |
| Registro de experimentos em `data/mlflow/` | Sustenta toda métrica divulgada. Adulterado, o projeto passa a afirmar o que não mediu |
| Manifesto de dados em `data/manifest.json` | Define a versão dos dados de cada execução |
| Máquina do autor | Roda as dependências instaladas e guarda a sessão do `gh` e, a partir da 0.2.0, a sessão da AWS |

## Fronteiras de confiança
1. Contribuição externa entrando por PR.
2. Pacotes baixados do PyPI e do npm, imagens do Docker Hub e do GitHub Container Registry e ações do GitHub Actions.
3. Portas abertas pelo `docker compose` na máquina do autor.
4. Dados públicos baixados por script, a partir da 0.3.0.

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
| A-08 | Divulgação | Dado de terceiro, como telemetria ou PDF do regulamento, publicado no repositório | `data/` no `.gitignore` e teste que falha se houver arquivo rastreado em `data/` | CA-12 da spec 0.1.0 |
| A-09 | Divulgação | Interface do MLflow ou servidor de desenvolvimento da web acessíveis pela rede local, sem autenticação | Portas publicadas só em `127.0.0.1` no `compose.yaml` | `compose.yaml` |
| A-10 | Divulgação | Log com segredo ou dado pessoal | Logs estruturados só com os campos definidos pela aplicação, sem variável de ambiente inteira nem autor do commit | CA-07 da spec 0.1.0 e revisão do PR |
| A-11 | Negação de serviço | CI travado ou caro por dependência ou job sem limite | Jobs em `ubuntu-latest` hospedado pelo GitHub, sem runner próprio | `.github/workflows/` |
| A-12 | Elevação de privilégio | Processo do contêiner com root escrevendo no repositório montado | Imagens com usuário não root | `sim/Dockerfile`, `web/Dockerfile` |
| A-13 | Elevação de privilégio | Vulnerabilidade no código do projeto ou nos workflows | CodeQL para Python, JavaScript e TypeScript e GitHub Actions em todo PR e toda semana | `seguranca.yml` |
| A-14 | Divulgação | Falha relatada em issue pública antes de existir correção | `SECURITY.md` com relato privado de vulnerabilidade do GitHub, ligado no repositório, e template de issue que aponta segurança para ele | `SECURITY.md`, `.github/ISSUE_TEMPLATE/config.yml` |
| A-15 | Adulteração | Práticas da cadeia de suprimentos se degradando sem ninguém ver, como ação sem fixação ou proteção da `main` desligada | OpenSSF Scorecard no push para a `main` e toda semana, com resultado no code scanning. O job dele é o único com `id-token: write`, usado só para publicar o resultado | `.github/workflows/scorecard.yml` |

## Riscos aceitos
- O registro do MLflow é um arquivo local sem assinatura. Quem tem acesso à máquina do autor pode alterá-lo. Aceito porque o projeto roda numa máquina só e todo resultado divulgado pode ser refeito pela semente e pelo commit.
- O gitleaks roda pela imagem `zricethezav/gitleaks:latest`, sem versão fixada. Fica registrado para a próxima spec que tocar o `seguranca.yml`.

## Quando revisar
A cada spec que mudar a superfície de ataque, conforme a seção 7 do `AGENTS.md`. A próxima revisão é a 0.2.0, que traz a conta da AWS, o Terraform e o bucket.
