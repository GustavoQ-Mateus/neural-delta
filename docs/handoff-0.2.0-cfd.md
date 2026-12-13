# Handoff, cfd e infra, spec 0.2.0

Status: Pronto para implementar
Spec: `docs/specs/spec-v0.2.0.md`, aprovada
Sessão: implementadora do caso de CFD em `cfd/` e da infraestrutura em `infra/`
Relatório de fechamento: `docs/relatorio-0.2.0-cfd.md`

## Antes de começar
Leia, nesta ordem: `AGENTS.md`, a spec 0.2.0 com a seção "Decisões da aprovação", as ADRs 0006, 0007, 0009, 0010 e 0011, `docs/seguranca/modelo-de-ameacas.md` e `docs/handoff-0.2.0-sim.md`, que produz a geometria que você usa. Se este handoff e a spec divergirem, vale a spec, e você para e avisa a orquestradora.

## Onde trabalhar
- Worktree `G:\Dev\Projetos\neural-delta-cfd`, na branch `feature/simulacao-aerodinamica-cfd`, criada a partir de `feature/simulacao-aerodinamica`.
- Você cria e altera arquivos em `cfd/`, `infra/`, `docs/operacao/cfd-na-aws.md` e `docs/seguranca/modelo-de-ameacas.md`, mais o relatório.
- Não toque em `sim/`, `web/`, `.github/`, `docs/referencias.md`, contratos, README, vitrine, specs nem ADRs.
- `git add` só com os caminhos do seu escopo. Não faça push nem PR.
- O hook `Stop` não cobre Terraform nem OpenFOAM. Rode a verificação abaixo você mesmo.

## Só o autor executa
Credenciais da AWS, `terraform apply`, `terraform destroy` e qualquer execução paga são do autor, com confirmação dele, CA-04, CA-07, CA-08 e CA-09. Você prepara os comandos, os scripts e o runbook e nunca roda nada contra a conta. Não leia nem crie arquivo de credencial, `.env` ou chave.

## Escopo
1. **Caso de CFD** em `cfd/`, conforme a ADR 0006:
   - `simpleFoam` com k-ômega SST, partindo do tutorial motorBike da distribuição v2606, malha por `snappyHexMesh` em volta do STL, chão móvel na velocidade do ar e rodas com `rotatingWallVelocity`, velocidade de referência de 70 m/s;
   - o mesmo caso para os dois modos, parametrizado pelo STL e pelo `geometry.json` da interface abaixo, sem copiar o caso por modo;
   - `forceCoeffs` com a área de referência do `geometry.json`, linhas de corrente, pressão na superfície do carro e um plano de esteira atrás do carro;
   - malha padrão e uma malha mais fina, para o CA-06, escolhidas por parâmetro;
   - `surfaceCheck` no STL e `checkMesh` na malha, com falha em erro, CA-03.
2. **Contêiner** `cfd/Dockerfile` com OpenFOAM v2606 em imagem oficial com tag e digest, usuário não root e o caso dentro. O Trivy de configuração do CI passa a ver este arquivo, então rode antes, com HIGH e CRITICAL.
3. **Checkpoint e retomada**: o estado é gravado por tempo de relógio, no máximo a cada 15 minutos, e enviado ao bucket. Ao subir de novo, a execução baixa o último estado e continua, CA-07. Confirme na documentação da v2606 como fazer a gravação por tempo de relógio e a retomada de caso decomposto.
4. **Infraestrutura** em `infra/`, com Terraform, conforme as ADRs 0009 e 0011:
   - c7a.8xlarge em us-east-1, com a forma de compra como variável, `spot` por padrão e `on-demand` como reserva quando o spot não tiver capacidade. Família e região não mudam;
   - bucket de resultado e checkpoint privado, com bloqueio de acesso público, criptografia e versionamento;
   - papel de IAM da instância com acesso só ao bucket do projeto;
   - alerta de orçamento de US$ 20 por mês com avisos em 50%, 80% e 100%;
   - estado remoto num bucket próprio de vida longa, criado uma vez por um passo descrito no runbook;
   - tags de projeto em todos os recursos, conforme a seção 11 do `AGENTS.md`;
   - sem chave de longa duração. O autor usa sessão temporária local.
5. **Estimativa de custo antes do `apply`**, CA-04: um comando que roda na máquina Windows do autor, consulta o preço spot do momento e, se pedido, o sob demanda, mostra o custo estimado da execução e só chama o `apply` com confirmação. Dependências com versão fixada. Escolha a linguagem e explique no relatório.
6. **Runbook** em `docs/operacao/cfd-na-aws.md`: criar o bucket de estado, subir, estimar e confirmar, acompanhar, testar a interrupção e a retomada do CA-07, baixar o resultado, derrubar e conferir que nada ficou ativo, CA-08, com o comando que confere.
7. **Modelo de ameaças** atualizado com a conta AWS, o bucket, o papel da instância e a sessão local.

## Interface entre cfd e sim
Entrada, gerada pela sessão `sim` em `ND_DATA_DIR/geometry/<versão>/`:
- `<modo>.stl` em metros no referencial da FIA do artigo C2.1, X para trás, Y para a direita, Z para cima, com os sólidos `body`, `wheel_front_left`, `wheel_front_right`, `wheel_rear_left` e `wheel_rear_right`. O ar escoa no sentido de +X;
- `geometry.json` com área de referência, centro, raio e eixo de cada roda e SHA-256 dos arquivos.

Saída, uma pasta por execução e por modo, enviada ao bucket:
- os arquivos de `postProcessing/` do `forceCoeffs`, das linhas de corrente, da pressão na superfície e do plano de esteira, em formato de texto que o Python leia sem VTK, como `raw` ou `csv`;
- os logs do `checkMesh` e do `simpleFoam`;
- um `case-meta.json` com versão do OpenFOAM, modo, malha usada, número de células, SHA-256 do STL de entrada e horários de início e fim.

Documente o formato exato em `cfd/OUTPUT.md`. Grave em `cfd/sample-output/` uma saída pequena de malha grossa rodada localmente no Docker, para a sessão `sim` testar o pós-processamento. Enquanto a geometria da `sim` não existir, rode o caso com um corpo simples criado só para isso dentro de `cfd/`, marcado como teste.

## Regras que valem aqui
- Seções 7 e 11 do `AGENTS.md`. Versões fixadas, imagem com digest, usuário não root, privilégio mínimo.
- Antes de escrever, consulte a documentação da versão em uso: OpenFOAM v2606, provedor AWS do Terraform e a API de preço spot.
- O CI não muda nesta sessão. Se achar que `terraform fmt` e `validate` deveriam virar check, escreva no relatório. A orquestradora leva ao autor.

## Critérios de aceite cobertos
| Id | O que você entrega |
|---|---|
| CA-03 | Parte: `surfaceCheck` e `checkMesh` sem erro no STL da `sim` |
| CA-04 | O comando de estimativa com confirmação. A execução registrada é do autor |
| CA-07 | Checkpoint, retomada e o teste descrito no runbook |
| CA-08 | O comando do runbook que confere os recursos ativos |
| CA-09 | O alerta de orçamento no Terraform e o lugar no runbook para registrar custo estimado e real |

## Verificação
```
terraform -chdir=infra fmt -check
terraform -chdir=infra init -backend=false
terraform -chdir=infra validate
docker build -t neural-delta-cfd cfd
docker run --rm aquasec/trivy:<versão fixada no CI> config cfd
docker run --rm aquasec/trivy:<versão fixada no CI> config infra
```
E o caso de malha grossa rodado localmente no contêiner, com o log no relatório.

## Relatório
Feche em `docs/relatorio-0.2.0-cfd.md` com: o que foi feito por arquivo; versões e digests fixados com a documentação consultada; cada critério com o comando e a saída; o tempo do caso local; desvios e motivo; linhas prontas para `docs/referencias.md`; o que ficou em aberto e o que depende do autor.
