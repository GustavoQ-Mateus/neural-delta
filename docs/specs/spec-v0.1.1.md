# Spec v0.1.1, governança do repositório

Status: Aprovada
Classificação: Interno
Data: 2026-12-08
Branch: `feature/governanca`

## Objetivo
Corrigir o escopo do alicerce com o que o planejamento deixou de fora: os arquivos de comunidade e segurança que todo repositório público precisa, a medição contínua da cadeia de suprimentos pelo OpenSSF Scorecard e o registro de em que marco entra cada tecnologia prevista. Sem código de produto e sem sessão implementadora: tudo é da raiz e fica com a sessão orquestradora.

## Escopo
1. **`SECURITY.md`**, em inglês, na raiz:
   - versões suportadas: só a última versão publicada na `main`;
   - como relatar: pelo relato privado de vulnerabilidade do GitHub, na aba Security, nunca por issue pública;
   - o que esperar: primeira resposta em até 14 dias e, confirmada a falha, correção ou mitigação combinada com quem relatou antes de qualquer divulgação;
   - o que está fora: dependências de terceiros, que se relatam no projeto de origem, e os dados públicos baixados por script.
   O relato privado de vulnerabilidade é ligado no repositório com `gh api -X PUT repos/GustavoQ-Mateus/neural-delta/private-vulnerability-reporting`.
2. **`CONTRIBUTING.md`**, em inglês, resumindo para quem vem de fora as regras do `AGENTS.md`: spec antes de código, branch a partir da `main`, Conventional Commits, PR pelo template, CI verde, como rodar a verificação de `sim/` e `web/` e o aviso de projeto não oficial. Aponta o `AGENTS.md` como a regra completa, sem copiá-lo.
3. **`CODE_OF_CONDUCT.md`**, em inglês: Contributor Covenant na versão mais nova publicada, conferida no site na implementação, com o contato `gustavoq.mateusgithub@gmail.com`, decisão do autor em 2026-12-08.
4. **Templates de issue** em `.github/ISSUE_TEMPLATE/`, como formulários do GitHub em inglês:
   - `bug-report.yml`: o que aconteceu, o que era esperado, como reproduzir, versão ou commit e ambiente;
   - `feature-request.yml`: problema, proposta e alternativas, lembrando que escopo novo entra por spec;
   - `config.yml`: desliga a issue em branco e aponta falha de segurança para o `SECURITY.md`.
5. **OpenSSF Scorecard** em `.github/workflows/scorecard.yml`, a partir do workflow oficial:
   - dispara em `push` na `main`, semanal por `schedule` e em `branch_protection_rule`;
   - `permissions: read-all` no workflow e, no job, só `security-events: write` e `id-token: write`;
   - ações fixadas por SHA com a versão em comentário e `persist-credentials: false`;
   - resultado enviado ao code scanning do GitHub em SARIF e publicado na API pública do Scorecard, com `publish_results: true`.
   O Scorecard não vira check obrigatório: o gatilho em `pull_request` é experimental segundo a documentação da ação, e o resultado é uma nota, não aprovação ou reprovação. A proteção da `main` é aplicada de novo com a mesma lista de checks da 0.1.0.
6. **Cobertura prevista** em `docs/roadmap.md`, uma seção nova com o marco previsto de cada item:

   | Item | Entra em | Condição |
   |---|---|---|
   | Camadas bronze, prata e ouro com DuckDB e Polars | Spec 0.3.0, com os primeiros dados reais | Spec própria |
   | ONNX para rodar o piloto virtual no navegador | Marco 1, spec 0.6.0 | Spec própria, conforme a ADR 0004 |
   | Ray | Marco 3 | Medição que mostre a máquina local insuficiente, conforme a ADR 0009 |
   | Comentarista com LangGraph | Depois do Marco 3 | Spec própria |
   | ClickHouse com as temporadas históricas | Marco 5 | Spec própria com ADR |
   | dbt e Airflow para o histórico | Marco 5 | Spec própria com ADR |
   | Serverless na AWS para a previsão | Marco 5 | ADR que substitui a parte da ADR 0001 sobre não haver servidor |

   A seção diz que a tabela é previsão, que cada item só entra pela spec que o usar e que a lista de fora do escopo da visão continua valendo até lá.
7. **Registro.** Linhas novas em `docs/referencias.md` para o Contributor Covenant, o OpenSSF Scorecard e a `ossf/scorecard-action`, e linha no modelo de ameaças para o Scorecard e o relato privado de vulnerabilidade.

## Fora do escopo
- Go. O projeto segue só com Python e TypeScript, conforme a ADR 0002.
- SBOM, assinatura de imagem, OWASP ZAP e testes de mutação, que entram com a parte que os usa.
- Qualquer mudança em `sim/` e `web/`.

## Dependências novas
| Dependência | Onde | Por quê |
|---|---|---|
| `ossf/scorecard-action` | `scorecard.yml` | Medição contínua das práticas de segurança do repositório |
| `actions/upload-artifact` | `scorecard.yml` | Guardar o SARIF da execução, como o workflow oficial faz |
| `github/codeql-action/upload-sarif` | `scorecard.yml` | Enviar o resultado ao code scanning. Já usada na versão do job `codeql` |
| Contributor Covenant | `CODE_OF_CONDUCT.md` | Código de conduta público e conhecido, em vez de texto próprio |

## Critérios de aceite
| Id | Critério | Como verificar |
|---|---|---|
| CA-01 | `SECURITY.md` existe com versões suportadas, canal privado, prazo de primeira resposta e o que está fora, e o relato privado de vulnerabilidade está ligado | Revisão no PR e `gh api repos/GustavoQ-Mateus/neural-delta/private-vulnerability-reporting` com `enabled: true` |
| CA-02 | `CONTRIBUTING.md` e `CODE_OF_CONDUCT.md` existem, o código de conduta é o Contributor Covenant com o contato preenchido, e o GitHub os reconhece | Aba Community Standards, `gh api repos/GustavoQ-Mateus/neural-delta/community/profile` |
| CA-03 | Os formulários de issue aparecem em New issue, a issue em branco está desligada e o link de segurança aponta para o `SECURITY.md` | Página New issue do repositório depois do merge, e validação do YAML no PR |
| CA-04 | O workflow do Scorecard roda na `main` depois do merge e publica o resultado no code scanning e na API do Scorecard | Execução na aba Actions e `https://api.scorecard.dev/projects/github.com/GustavoQ-Mateus/neural-delta` |
| CA-05 | `docs/roadmap.md` tem a seção Cobertura prevista com os sete itens, o marco e a condição de cada um | Revisão no PR |
| CA-06 | O PR mostra verdes os oito checks da 0.1.0, que continuam obrigatórios na `main` depois de rodar `scripts/configurar-repo.sh` de novo | Página do PR e `gh api repos/GustavoQ-Mateus/neural-delta/branches/main/protection` |
| CA-07 | `docs/referencias.md` e o modelo de ameaças atualizados | Revisão no PR |

Os CA-03 e CA-04 só são verificáveis depois do merge, porque o GitHub lê templates e workflows agendados da `main`. O resultado deles entra no changelog num PR de registro, ou na abertura da 0.2.0, o que vier primeiro.

## Impacto em contrato e schema
Nenhum.

## Impacto em segurança
- Novo canal de entrada: relato privado de vulnerabilidade do GitHub.
- Novo workflow com `id-token: write`, só no job do Scorecard e só para publicar o resultado, com o restante do token em leitura.
- O resultado do Scorecard fica público na API do Scorecard, o que já é o caso de qualquer repositório público analisado pela varredura semanal deles.
- O e-mail de contato do código de conduta fica público no repositório, decisão do autor.

## O que observar
A nota do Scorecard depois do primeiro merge. Itens que caírem abaixo do esperado viram linha em "Para as próximas specs" do changelog, sem correção nesta spec.

## Verificação
```
gh api repos/GustavoQ-Mateus/neural-delta/private-vulnerability-reporting
gh api repos/GustavoQ-Mateus/neural-delta/community/profile
gh pr checks <número do PR>
gh api repos/GustavoQ-Mateus/neural-delta/branches/main/protection
```

## Changelog
Preenchido na entrega, com o resultado de cada critério.
