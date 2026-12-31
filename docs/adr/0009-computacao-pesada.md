# ADR 0009, onde roda a computação pesada

Status: Aceita, com substituição parcial proposta na ADR 0014, na forma de compra e nos limites da CFD
Data: 2026-12-08

## Contexto
A máquina do autor tem um Intel Core i5-8500, com 6 núcleos, 16 GB de RAM e só GPU integrada. Uma CFD de alguns milhões de células levaria horas nela, e o autor decidiu não esperar. O OpenFOAM roda em CPU: os solvers nativos se paralelizam por MPI, com `decomposePar` e `mpirun`, e GPU só entra por solver externo, fora do caminho padrão. O autor tem crédito na AWS, com acesso a instâncias de CPU e de GPU. A seção 11 do `AGENTS.md` exige Terraform, `destroy` logo depois do uso e alerta de orçamento. A seção 19 exige checkpoint para retomar depois de interrupção.

## Decisão
### CFD
- Roda na AWS, numa instância EC2 spot de CPU da família otimizada para computação, com o caso do OpenFOAM num contêiner Docker de versão fixada.
- A instância, o bucket S3 de resultado e checkpoint, o papel de IAM com privilégio mínimo e o alerta de orçamento são criados por Terraform.
- O alerta de orçamento da conta é de US$ 20 por mês, com aviso em 50%, 80% e 100%, valor definido pelo autor em 08/12.
- Antes de cada `apply`, a linha de comando mostra o custo estimado pelo preço spot do momento, e o autor confirma.
- O OpenFOAM grava o estado no bucket em intervalo fixo. Se o spot for interrompido, a execução recomeça do último estado.
- No fim, o resultado é baixado para `data/` com hash no manifesto, e o `destroy` remove tudo. Um comando do runbook confirma que nada ficou ativo.
- O estado remoto do Terraform fica num bucket próprio de vida longa, com custo de centavos, criado uma vez e descrito no runbook.
- A autenticação local usa sessão temporária da AWS. Nenhuma chave de longa duração fica no repositório ou no CI.
- Tipo de instância, região e número de núcleos são escolhidos na spec 0.2.0, com o preço consultado na data e o tempo medido.

### Treino das redes
- Começa na máquina local, em CPU. As redes do Marco 1 são pequenas.
- Se uma medição mostrar que a máquina local não dá conta, a spec daquele momento escolhe entre a GPU gratuita do Google Colab e uma instância spot de GPU na AWS, comparando custo, limite de sessão confirmado no site do serviço e tempo medido.
- O treino salva checkpoint desde o começo, para retomar em qualquer um dos três lugares.

## Alternativas descartadas
- **CFD na máquina local.** Recusada pelo autor pelo tempo de espera.
- **CFD em GPU.** O OpenFOAM não tem solver nativo em GPU. A ponte por bibliotecas externas é experimental e não compensa para um caso permanente de alguns milhões de células.
- **Instância sob demanda em vez de spot.** Custa várias vezes mais para o mesmo cálculo, e o checkpoint já cobre a interrupção.
- **Nuvem que fica ligada.** Proibida pela seção 11.

## Consequências
- A 0.2.0 traz o Terraform, o runbook de subir e derrubar em `docs/operacao/` e o alerta de orçamento.
- Cada execução de CFD tem custo estimado e custo real registrados na spec.
- O modelo de ameaças ganha a superfície da conta AWS.

## Referências
- OpenFOAM, execução em paralelo, https://doc.openfoam.com/2606/tools/parallel/redistributePar
- Amazon EC2 Spot Instances, https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/using-spot-instances.html
- AWS Budgets, https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-managing-costs.html
- Terraform AWS Provider, https://registry.terraform.io/providers/hashicorp/aws/latest/docs
