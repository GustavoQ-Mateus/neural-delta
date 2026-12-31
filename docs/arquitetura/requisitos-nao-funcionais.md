# Requisitos não funcionais

Status: Aprovada

Cada número aqui é uma meta. Ele só vira afirmação no README depois de medido no teste ou no benchmark indicado. Meta que a medição mostrar irreal é revista em spec nova, nunca em silêncio.

## Reprodutibilidade
| Requisito | Meta | Como verificar |
|---|---|---|
| Mesma semente, mesma versão de código e de dados | Resultado idêntico bit a bit na física e no treino em CPU | Teste que roda duas vezes e compara |
| Registro de cada execução | 100% das execuções de treino, simulação e CFD com semente, commit, hash do manifesto de dados, edição do regulamento, versão do modelo físico e hiperparâmetros | Teste da linha de comando que falha sem esses campos |
| Ambiente de desenvolvimento | Sobe com um comando, com versões fixadas | Comando documentado no README, rodado no CI |

## Física e validação
| Requisito | Meta | Como verificar |
|---|---|---|
| Velocidade do núcleo de física | Pelo menos 100 vezes mais rápido que o tempo real para um carro, num núcleo de CPU | Benchmark registrado na spec que cria o modelo |
| Passo fixo de simulação | Intervalo constante e configurável, igual em treino e em visualização | Teste de unidade |
| Pilotagem do Marco 1 | Volta da rede no máximo 3% mais lenta que o perfil de velocidade do mesmo carro em Interlagos | Teste com o carro próprio, resultado registrado na spec |
| Diferença para a volta real no Marco 1 | Medida e mostrada, sem reprovar o marco, conforme a ADR 0013 | Comparação com a volta de referência, resultado registrado na spec |
| Número vindo do regulamento | 100% com seção, artigo, issue e data em `docs/referencias.md` | Revisão no PR |

## CFD
| Requisito | Meta | Como verificar |
|---|---|---|
| Convergência | Coeficientes estacionários e com incerteza dentro do limite do CA-05 da spec 0.2.1. Os resíduos são relatados e não reprovam | Relatório do pós-processamento |
| Independência de malha | Diferença do Cd e do Cl de no máximo 5% do Cd da malha mais fina, conforme o CA-06 da spec 0.2.1 | Duas execuções registradas na spec que rodar a CFD |
| Tempo de uma execução | Até 2 horas por configuração na instância escolhida | Medido e registrado na spec 0.2.0 |
| Custo | Estimado antes de cada `apply` e conferido depois. Teto de US$ 25 para o redesenho do carro, conforme a ADR 0014. Alerta de orçamento na conta | Estimativa, gasto acumulado e custo real registrados na spec |
| Instância que para no meio | A execução retoma do último checkpoint, perdendo no máximo 15 minutos de cálculo | Provada localmente e com host falso. Na AWS, limite declarado na ADR 0014 |
| Nada rodando depois | Zero recurso do projeto ativo após o `destroy` | Comando de verificação no runbook |

## Visualização
| Requisito | Meta | Como verificar |
|---|---|---|
| Quadros por segundo | 60 quadros por segundo numa GPU integrada da geração Intel UHD 630, em 1920x1080 | Medição no navegador registrada na spec |
| Carga inicial | Cena interativa em até 3 segundos numa conexão de 50 Mbit/s | Lighthouse ou medição no navegador |
| Tamanho dos artefatos da cena | Até 10 MB somando geometria, linhas de corrente e dados | Teste que falha acima do limite |
| Acessibilidade | WCAG 2.2 AA nos controles e textos, com movimento reduzido respeitado | Auditoria automática e revisão manual |
| Idiomas | Português do Brasil e inglês por arquivo de tradução | Teste que falha com texto solto no componente |

## Segurança e custo
| Requisito | Meta | Como verificar |
|---|---|---|
| Segredo no repositório | Zero | gitleaks no CI |
| Credencial da AWS | Nenhuma chave de longa duração no repositório ou no CI. IAM com privilégio mínimo | Revisão do Terraform e do CI |
| Dado de terceiro no repositório | Zero, incluindo telemetria, bordas de pista e PDF do regulamento | Teste que falha se `data/` tiver arquivo rastreado |
