# Spec v0.2.0, simulação aerodinâmica

Status: Entregue em 2026-12-13
Classificação: Post, idealização
Data: 2026-12-08
Branch: `feature/simulacao-aerodinamica`

## Objetivo
Mostrar no navegador um carro de fórmula próprio, dentro do regulamento de 2026, com o ar calculado passando por ele e as forças que o ar faz, apontando os conceitos de carga aerodinâmica, arrasto e esteira. Ainda não há rede neural. É o vídeo do post de idealização.

A spec separa três coisas, conforme a ADR 0006:
- **CFD.** Calcula o escoamento, é pesada, roda fora do tempo real na AWS, uma vez por geometria e por modo.
- **Modelo de forças.** Transforma os coeficientes da CFD em força pela velocidade, é leve e é o que a corrida vai usar.
- **Visualização.** Mostra o resultado da CFD e do modelo de forças, sem calcular nada.

## Escopo
1. **Geometria**, conforme a ADR 0007. Gerador em Python que monta o carro dentro dos limites da Section C Issue 21, nos modos de curva e de reta, exportando STL para a CFD e glTF para a web, com versão e hash.
2. **Teste de conformidade da geometria.** Cada limite da tabela da ADR 0007 vira uma verificação automática.
3. **Caso de CFD** em `cfd/`, conforme a ADR 0006:
   - `simpleFoam` com k-ômega SST, malha por `snappyHexMesh`, chão móvel e rodas girando, velocidade de referência de 70 m/s;
   - os dois modos, com `forceCoeffs`;
   - contêiner Docker com a versão do OpenFOAM fixada;
   - checkpoint gravado no S3 a cada no máximo 15 minutos de cálculo.
4. **Infraestrutura** em `infra/`, conforme a ADR 0009:
   - instância spot de CPU, com sob demanda como reserva conforme a ADR 0011, bucket de resultado, papel de IAM com privilégio mínimo e alerta de orçamento de US$ 20 por mês com avisos em 50%, 80% e 100%;
   - estado remoto num bucket próprio;
   - comando que estima o custo pelo preço spot do momento antes do `apply`, e pelo preço sob demanda quando o spot não tiver capacidade;
   - runbook de subir, retomar e derrubar em `docs/operacao/cfd-na-aws.md`.
5. **Pós-processamento** na linha de comando: baixa o resultado com hash no manifesto, verifica convergência, calcula os coeficientes, extrai as linhas de corrente, o mapa de pressão e a esteira, e gera os arquivos da cena no formato de `docs/contratos/aero-scene.schema.json`.
6. **Modelo de forças** no contexto `aero`, feito por TDD. Carga aerodinâmica e arrasto pela pressão dinâmica, área de referência e coeficiente do modo ativo. A troca de modo leva no máximo 400 ms, conforme os artigos C3.10.10 e C3.11.6.
7. **Cena 3D** na web, com three.js por `@react-three/fiber`:
   - o carro sem pintura de equipe;
   - linhas de corrente animadas e mapa de pressão vindos da CFD;
   - setas de carga aerodinâmica e de arrasto com os valores na velocidade escolhida;
   - controle de velocidade e de modo, curva ou reta;
   - rótulos apontando carga aerodinâmica, arrasto e esteira, em português e em inglês;
   - temas claro e escuro, movimento reduzido respeitado;
   - qualquer elemento que não venha de cálculo é marcado como ilustração.
8. **Divulgação.**
   - Vídeo e prints em `docs/midia/`.
   - README em inglês e em português com a explicação do que o regulamento fixa e do que é interpretação do projeto, conforme a ADR 0007.
   - Vitrine atualizada.

## Fora do escopo
- Altura do carro variando, ar sujo, vácuo e CFD de dois carros.
- Física do carro em movimento numa pista, que é a 0.4.0.
- Simulação rodando no navegador.

## Decisões da aprovação
Os quatro pontos abertos do rascunho, decididos pelo autor em 2026-12-08, com a documentação consultada na data.
- **Biblioteca de CAD por script: build123d 0.14.0**, licença Apache-2.0, sobre o OpenCascade pelo `cadquery-ocp-novtk` 8.0, que tem pacote para Python 3.11 a 3.14. Exporta STL por `export_stl` e glTF por `export_gltf`, sem conversor. Não exige licença de CAD.
- **Cena 3D: `@react-three/fiber` 9 sobre o three.js**, porque a versão 9 acompanha o React 19 do projeto e velocidade, modo e tema já são estado React. O `three` entra em `transpilePackages` do Next.js, como pede a documentação. O `@react-three/drei` fica de fora até uma necessidade concreta.
- **Fonte para comparar os coeficientes: estudos acadêmicos citados, com as metas públicas da FIA como direção.** As equipes não publicam coeficientes de 2026. A faixa de referência vem da revisão de Katz, "Aerodynamics of Race Cars", Annual Review of Fluid Mechanics 38, 2006, e do estudo de CFD de Joslin e Brinklow, 2025, sobre asa traseira e assoalho de monoposto. A direção vem da meta divulgada pela FIA em 2024 de cerca de 30% menos carga aerodinâmica e 55% menos arrasto em relação ao carro anterior. A comparação usa a mesma convenção de área de referência de cada fonte, e o README diz que não há número oficial de 2026.
- **Instância: c7a.16xlarge em us-east-1, com 64 núcleos físicos**, trocada pelo autor em 2026-12-09 no lugar da c7a.8xlarge, para reduzir o tempo de espera com custo total parecido. A malha padrão local, com 3,7 milhões de células, mediu 14,7 s por iteração com 6 núcleos e não coube na memória da máquina local. O texto original segue abaixo, com os preços da c7a.8xlarge consultados na aprovação.
- **Instância original da aprovação: c7a.8xlarge em us-east-1, com 32 núcleos físicos.** A família c7a não tem hyperthreading, então cada vCPU é um núcleo para o MPI do OpenFOAM. Preço consultado em 2026-12-08: cerca de US$ 0,51 a US$ 0,66 por hora no spot e US$ 1,64 por hora sob demanda. Se não houver capacidade spot, a mesma instância sob demanda, conforme a ADR 0011. Família e região não mudam.
- **Arquivos da cena commitados em `web/public/aero/`**, decisão do autor em 2026-12-08. A ADR 0006 vale para o resultado bruto da CFD, que continua fora do git em `data/` com hash no manifesto. Os arquivos derivados da cena, limitados a 10 MB pelo CA-14, entram no repositório, porque o site estático e o teste do CI precisam deles no build e a CFD não roda no CI.
- **Forças calculadas em Python, não na web.** O pós-processamento usa o modelo de forças para gravar no arquivo da cena a carga aerodinâmica e o arrasto de cada modo numa faixa de velocidades. A web só lê e interpola, conforme a separação da ADR 0006.

## Critérios de aceite
| Id | Critério | Como verificar |
|---|---|---|
| CA-01 | A geometria gerada respeita todos os limites da tabela da ADR 0007, nos dois modos | Teste do pytest por limite |
| CA-02 | A mesma versão do gerador produz arquivos com o mesmo hash | Teste do pytest |
| CA-03 | O STL é fechado e sem auto-interseção | Teste do pytest e `checkMesh` do OpenFOAM sem erro |
| CA-04 | O custo estimado aparece antes do `apply` e o `apply` só segue com confirmação | Execução registrada no changelog |
| CA-05 | Cada modo converge com resíduos abaixo de 1e-4 e coeficientes variando menos de 1% nas últimas 500 iterações | Relatório do pós-processamento |
| CA-06 | Os coeficientes diferem no máximo 5% entre a malha usada e uma malha mais fina | Duas execuções registradas |
| CA-07 | Interrompendo a instância no meio do cálculo, a execução retoma do último checkpoint e perde no máximo 15 minutos | Teste descrito no runbook, resultado no changelog |
| CA-08 | Depois do `destroy`, nenhum recurso do projeto fica ativo, exceto o bucket de estado do Terraform | Comando do runbook |
| CA-09 | Custo estimado e custo real de cada execução registrados no changelog, e o alerta de orçamento existe na conta | Console de custos da AWS |
| CA-10 | O modo de reta tem menos arrasto e menos carga aerodinâmica que o modo de curva | Relatório do pós-processamento |
| CA-11 | O modelo de forças dá força proporcional ao quadrado da velocidade e troca de modo em no máximo 400 ms | Testes do pytest |
| CA-12 | Cada execução de CFD fica registrada no MLflow com a versão da geometria, a edição do regulamento, o modo, a malha e a semente da geração de malha quando houver | Teste de integração |
| CA-13 | A cena roda a 60 quadros por segundo numa Intel UHD 630 em 1920x1080 e fica interativa em até 3 segundos | Medição no navegador registrada no changelog |
| CA-14 | Os arquivos da cena somam no máximo 10 MB e validam contra o contrato | Teste do Vitest |
| CA-15 | Cena vista nos temas claro e escuro e nos dois idiomas, com navegação por teclado nos controles | Prints em `docs/midia/` e revisão |
| CA-16 | Coeficientes comparados com a fonte pública escolhida, e o README mostra o resultado e a diferença entre a geometria própria e um carro real | Revisão no PR |

## Impacto em contrato e schema
- Novo: `docs/contratos/aero-scene.schema.json`, com geometria, linhas de corrente, mapa de pressão, coeficientes por modo, área de referência e metadados de origem.
- Novo: campos de geometria, modo e malha no registro de experimentos.

## Impacto em segurança
- Superfície nova: conta AWS. Sessão temporária local, IAM com privilégio mínimo, bucket privado com bloqueio de acesso público e criptografia, nada de chave no repositório ou no CI.
- Imagem Docker do OpenFOAM com versão fixada e usuário não root.
- Modelo de ameaças atualizado com a conta AWS e o bucket.

## O que observar
- Custo da conta pelo alerta de orçamento.
- Interrupção do spot e retomada.
- Recurso esquecido ligado, conferido pelo comando do runbook depois de cada execução.

## Verificação
A verificação da 0.1.0, mais:
```
terraform -chdir=infra fmt -check
terraform -chdir=infra validate
```
O fluxo completo do runbook, uma vez por modo, com o resultado de cada critério no changelog.

## Changelog
### Entrega
Entregue junto com a spec 0.2.1, que trocou os critérios CA-05, CA-06 e CA-10 depois da primeira execução real. As linhas desses três critérios abaixo registram o resultado com os critérios da 0.2.1.

**Exceção autorizada pelo autor em 2026-12-13.** A seção 15 do `AGENTS.md` diz que critério reprovado impede o PR. O autor autorizou abrir o PR desta entrega com o CA-05, o CA-06, o CA-07 e o CA-10 sem passar, registrados como estão, sem mudar o `AGENTS.md`. A correção de cada um está em `docs/roadmap.md`, em "Correção da CFD".

### Resultado de cada critério
| Id | Resultado | Evidência |
|---|---|---|
| CA-01 | Passa, nos dois modos, para os limites geométricos da ADR 0007. Massa e distribuição de massa (C4.1 e C4.2) não se aplicam à geometria até a física do carro na 0.4.0 | `sim/tests/geometry/test_regulation_limits.py` |
| CA-02 | Passa no mesmo sistema operacional. Entre Windows e Linux os arquivos diferem, então a geometria oficial é a gerada no contêiner da `sim` | `sim/tests/geometry/test_exported_files.py` e `docs/relatorio-0.2.0-sim.md`, "CA-02 e o hash entre plataformas" |
| CA-03 | Passa na geometria 1.0.2. `surfaceCheck` sem auto-interseção e `checkMesh` com `Mesh OK.` nas três malhas oficiais, com assimetria máxima de 3,79 nas `standard` e 3,999 na `fine`, contra o limite de 4 | Logs da CFD em `data/cfd/logs/1.0.2/`, fora do git, e `docs/relatorio-0.2.0-sim.md` |
| CA-04 | Passa. O `up` mostra a conta, o preço do momento, a duração e o custo estimados e o teto, e só segue com confirmação, antes do plano do Terraform | Saídas abaixo, em "Execuções na AWS" |
| CA-05 | Reprovado na `standard` do modo de curva, aceito pelo autor. Critério da 0.2.1 | Spec 0.2.1, changelog |
| CA-06 | Reprovado no Cl, aceito pelo autor. Critério da 0.2.1 | Spec 0.2.1, changelog |
| CA-07 | Não verificado na AWS, por decisão do autor em 2026-12-09, para não gastar mais tempo. A retomada foi provada só localmente e com host falso em `infra/tests/test_instance_script.py` | Este changelog |
| CA-08 | Passa. `destroy` de 51 recursos e `leftovers` com "nothing left besides the state bucket and the budget neural-delta-monthly", em 2026-12-10 | Saída do `leftovers` |
| CA-09 | Passa. Estimado e real abaixo, e o orçamento `neural-delta-monthly` de US$ 20 existe com `IncludeCredit` falso | Cost Explorer e `aws budgets describe-budget` |
| CA-10 | Números passam, comando reprova porque a `standard` da curva não passou no CA-05, aceito pelo autor. Critério da 0.2.1 | Spec 0.2.1, changelog |
| CA-11 | Passa. Força proporcional ao quadrado da velocidade e troca de modo em no máximo 0,4 s | `sim/tests/aero/test_force_model.py` |
| CA-12 | Passa. As três execuções reais estão no MLflow com a versão da geometria, a edição do regulamento, o modo, a malha, o número de células, a versão do OpenFOAM, o commit do código e do caso e a semente `none` | `sim/tests/cfd_results/test_registration.py` e o MLflow local de `sim/data/container` |
| CA-13 | Passa, com o 1920x1080 emulado e a máquina só com o VS Code e processos parados. Primeiro quadro a 50 Mbit/s de 2,14 a 2,33 s em 20 execuções, mediana de 2,20 s, contra 3 s. 59,8 quadros por segundo parado e 59,7 a 59,8 trocando de modo, com p99 de 16,9 ms. Com Opera, Spotify e Discord abertos, 2 de 17 execuções passaram de 3 s | `docs/relatorio-0.2.0-web.md`, "CA-13" |
| CA-14 | Passa. A cena real soma 6.099.267 bytes, 61% do teto de 10 MB, e valida contra `docs/contratos/aero-scene.schema.json` | `web/src/aero/data/published-scene.test.ts` |
| CA-15 | Passa, com o celular emulado no Chrome. Prints nos temas claro e escuro, nos dois idiomas, no desktop e no celular, e a navegação por teclado | `docs/midia/aero-*.png` e `docs/midia/keyboard-focus-*.png` |
| CA-16 | Passa na revisão do PR. O README compara a carga com a fonte pública e diz por que a geometria própria fica longe de um carro real | `README.md` e `README.pt-BR.md`, seção da simulação aerodinâmica |

### Execuções na AWS
Todas na c7a.16xlarge em us-east-1, geometria 1.0.2.

| Execução | Compra | Estimativa mostrada pelo `up` | Resultado |
|---|---|---|---|
| `CORNER_MODE` `standard`, 2000 iterações, 2026-12-09 | Spot a US$ 0,9167 por hora | 1,57 h e US$ 1,46, teto de US$ 7,46 | Status 0 em cerca de 19 min. Serviu de diagnóstico do CA-05 |
| `STRAIGHT_MODE` `standard`, 2000 iterações, e `CORNER_MODE` `fine` | Spot a US$ 0,9198 por hora | 4,15 h e US$ 3,88, teto de US$ 7,49 | A `standard` terminou. A `fine` foi interrompida pelo spot na malha, sem checkpoint |
| `CORNER_MODE` `standard`, 7000 iterações, 2026-12-09 | Sob demanda a US$ 3,2845 por hora | 1,18 h e US$ 3,89, teto de 2 h e US$ 6,60 | Status 0, 3.757.353 células, 3152 s de solver |
| `STRAIGHT_MODE` `standard`, 7000 iterações, 2026-12-09 | Sob demanda | 1,18 h e US$ 3,89 | Status 0, 3.761.446 células |
| `CORNER_MODE` `fine`, 7000 iterações, 2026-12-10 | Sob demanda | 2,06 h e US$ 6,80, teto de 3 h | Status 0, 5.892.130 células, 5567 s de solver, pico de 13,5 GiB |

Custo real no Cost Explorer, de 2026-12-09 a 2026-12-12, consultado em 2026-12-12 e ainda marcado como estimado pela AWS: US$ 11,66 de c7a.16xlarge sob demanda em 3,55 h, US$ 0,30 de spot em 0,32 h e US$ 0,09 de S3, VPC e disco, num total de US$ 12,05 antes dos créditos, todo coberto por crédito. As três execuções sob demanda estavam estimadas em US$ 14,58. As horas de spot parecem baixas para as duas rodadas e ficam para conferir na fatura fechada.

### Decisões tomadas na implementação
- Geometria oficial gerada no contêiner da `sim`, versão 1.0.2, depois de a 1.0.0 reprovar no `surfaceCheck` por auto-interseção.
- Pneus de 280/705 mm na frente e 375/710 mm atrás, derivados das reduções públicas de 2026 e tratados como interpretação. Rodas com raio menos 0,010 m no contato com o chão.
- STL e glb escritos pelo próprio projeto, sem `export_stl` e `export_gltf` do build123d, para controlar o hash.
- CFD do carro inteiro, sem plano de simetria, com rotação das rodas por `omega = V / (center_z - ground_height)` e `maxBoundarySkewness 4` no `meshQualityDict`.
- OpenFOAM 2606.0~rc2, a única versão do pacote v2606 disponível. `cfd/case/` em GPL-3.0-or-later por derivar do tutorial motorBike, com aviso no README.
- A semente registrada nas execuções de CFD é `none`, porque a malha não usa semente.
- Instância c7a.16xlarge no lugar da c7a.8xlarge, decisão do autor em 2026-12-09.
- `infra/bootstrap/` de vida longa, com o bucket de estado e o orçamento, que o CA-08 aceita.
- Trivy AWS-0104 e AWS-0132 ignorados na linha, com SSE-S3 no lugar de chave própria.
- Sessão da AWS por `aws login --profile neural-delta`, porque o perfil `default` da máquina tem chave de longa duração. A primeira execução entrou como root da conta, e o runbook recomenda um usuário IAM com `SignInLocalDevelopmentAccess` nas próximas.
- Correção no meio da execução: em spot, o Terraform não envia mais `instance_initiated_shutdown_behavior`, que a EC2 recusa para spot.
- O autor trocou spot por sob demanda depois da interrupção da `fine`, quando a cota de 64 vCPUs sob demanda foi aprovada.
- Cena com a curva da malha `fine` e a reta da `standard`, decisão do autor, porque a `standard` da curva não passou no CA-05 e o `aero scene` recusa execução não convergida. Os coeficientes dos dois modos vêm, portanto, de malhas diferentes.
- Enquadramento da câmera com os ângulos escolhidos pelo autor: azimute -1 e elevação 13 graus em tela larga e azimute 91 e elevação -4 graus em tela estreita, onde a seta de arrasto aparece como um disco.
- `cfd/` e `infra/` entraram no CI, com os checks `cfd-lint-test`, `infra-lint-test` e `infra-terraform`, e a pasta `infra/tests/host/bin/` ganhou exceção no `.gitignore`.
- Correções do `/code-review`: coluna ausente na saída da CFD vira erro de resultado inválido, a cena acha a execução do MLflow pelo hash do resultado, tags extras não sobrescrevem as tags de origem, o script da instância desliga mesmo com o laço de sync já encerrado, `--zone` sob demanda não exige preço spot, o `leftovers` só lista pedidos spot do projeto e a web confere o hash de cada glb. O plano da esteira apontado pelo review foi conferido no navegador e não tinha defeito.

### Não verificado
- A medição do CA-13 numa tela 1080p de verdade e a cena num celular de verdade.
- A tag no pedido spot e a validação de zona sob demanda contra a AWS real, porque nenhuma execução rodou depois dessas correções.
- A retomada por um segundo `up` na AWS, do CA-07.
- O vídeo do escopo 8 não foi gravado. A entrega tem os prints.

### Commits
Integração em `b9c9de9` (sim), `180ef13` (cfd), `d4d068c` (web), `646e863` e `5ea242f` (correções do review), `89952ea` e `2710812` (web depois do review e série final do CA-13).

### Verificação no estado final, depois de `git merge origin/main`
- `sim/`: ruff, ruff format, pyright strict e 311 testes passando.
- `cfd/`: ruff, ruff format, pyright strict e 43 testes passando.
- `infra/`: ruff, ruff format, pyright strict, 36 testes passando e 9 de integração pulados, `terraform fmt -check` e `terraform test` com 2 passando.
- `web/`: ESLint, Prettier, tsc, 115 testes no Vitest e `next build`, em Node.js 24.14.0 local. O detalhe por commit está nos relatórios `docs/relatorio-0.2.0-sim.md`, `docs/relatorio-0.2.0-cfd.md` e `docs/relatorio-0.2.0-web.md`.
