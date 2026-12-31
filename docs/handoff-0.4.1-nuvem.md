# Handoff 0.4.1, nuvem

Spec: `docs/specs/spec-v0.4.1.md`, aprovada e já na `main`
Branch: `feature/cfd-sob-demanda`
Worktree: `.worktrees/cfd-sob-demanda`
Relatório de fechamento: `docs/relatorio-0.4.1-nuvem.md`

## Antes de começar
Leia, nesta ordem: `AGENTS.md`, a spec, as ADRs 0009, 0014 e 0015, `cfd/OUTPUT.md` e `docs/operacao/cfd-na-aws.md`.

Este handoff completa a spec e não a substitui. Se os dois divergirem, ou se algo estiver ambíguo, pare e pergunte ao autor.

## Onde trabalhar
- Só dentro da worktree acima. Confira com `git rev-parse --show-toplevel` e `git branch --show-current` antes de editar.
- Pastas deste escopo: `infra/`, `cfd/`, um workflow novo em `.github/workflows/`, `docs/operacao/cfd-na-aws.md`, `docs/arquitetura/c4.md` e `docs/seguranca/modelo-de-ameacas.md`. Não altere `sim/`, `web/`, specs, ADRs, os workflows existentes nem `.claude/`.
- `COMPOSE_PROJECT_NAME` desta worktree: `nd-cfd-sob-demanda`.
- Commits locais pequenos. Sem push, PR, merge ou tag até a orquestradora revisar.
- **Nada roda na AWS nesta entrega:** nem `up`, nem `terraform plan` ou `apply`. Os testes usam os falsos que já existem em `infra/tests/`. Reaplicar o bootstrap é ação do autor.

## Ordem sugerida
1. Iterações como opção, do `up` ao `case-meta.json`, com a chave de configuração e os caminhos separados. CA-02.
2. Remoção da forma de compra antiga em `nd_cloud`, `infra/` e `infra/bootstrap/`. CA-01.
3. Registro de gasto, saldo e tempo máximo. CA-03.
4. Workflow manual com a geometria oficial e o `surfaceCheck`, e a recusa do `up`. CA-04.
5. Ensaio de malha no mesmo workflow. CA-05.
6. Runbook, C4 e modelo de ameaças.

## Detalhes que a spec deixa em aberto
- A chave de configuração é o hash dos arquivos-fonte, calculado em `infra/storage.tf`. Uma opção de linha de comando não a muda sozinha.
- Hoje o resultado fica em `results/<versão>/<modo>/<malha>/`, e o `fetch` procura com `*/*/*/result.tar.gz`. O caminho novo é o da spec, com `<malha>-<iterações>`, e entra em `cfd/OUTPUT.md`. A sessão da entrega 2 usa o mesmo em `cfd_results/registration.py`.
- As iterações estão repetidas em `cfd/nd_cfd/settings.py` e em `infra/nd_cloud/pricing.py`.
- O tempo máximo da instância está em horas inteiras. O saldo pede precisão de minutos.
- O estado do Terraform já usa `cfd/terraform.tfstate`. O registro fica ao lado, em `cfd/spend.json`, e nunca toca nele.
- O registro não leva número de conta nem ARN.
- O ensaio de malha precisa de uma forma de parar o `nd_cfd` depois do `checkMesh`, sem calcular o escoamento. O executor padrão tem 4 núcleos, 16 GB de memória e 14 GB de disco.
- Workflow manual só pode ser disparado depois de estar na `main`. O CA-04 e o CA-05 são verificados depois do merge, num PR de registro. Até lá, o relatório diz que não foram verificados.
- Actions fixadas por SHA, checkout com `persist-credentials: false`, permissão só de leitura e tempo limite no job, como nos workflows existentes.

## TDD
Cada item da lista `Em TDD` da spec que toca este escopo começa pelo teste. O relatório mostra a saída falhando antes e passando depois.

Na revisão, a orquestradora pede a quebra proposital: com a soma do gasto acumulado desligada, o teste do CA-03 tem de reprovar.

## Verificação
- Em `cfd/` e em `infra/`: `uv sync --locked`, `uv run ruff check .`, `uv run ruff format --check .`, `uv run pyright` e `uv run pytest`.
- Em `infra/`: `terraform fmt -check -recursive`, `terraform validate` e `terraform test`, sem credencial.
- Critérios desta entrega: CA-01 a CA-05.
- O relatório traz as linhas novas para `docs/referencias.md`, que a orquestradora consolida.
