# Spec v0.2.0, simulação aerodinâmica

Status: Aprovada em 2026-12-08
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
Preenchido na entrega.
