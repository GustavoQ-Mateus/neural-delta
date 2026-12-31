# ADR 0014, CFD sob demanda, com teto de gasto

Status: Aceita
Data: 2026-12-31
Substitui: ADR 0011
Substitui em parte: ADR 0009, só a seção CFD, na forma de compra e nos limites

## Contexto
O redesenho do carro da ADR 0013 precisa de execuções novas de CFD. Na 0.2.0, o spot interrompeu a `fine` durante a geração da malha, antes do primeiro checkpoint, e o trabalho se perdeu. A retomada nunca foi testada na AWS.

Custo de referência na c7a.16xlarge em us-east-1, a US$ 3,28 por hora sob demanda, mais US$ 0,016 de IPv4 e disco:

| Execução | Duração estimada | Custo estimado |
|---|---|---|
| `standard` curta, 2000 iterações | 0,56 h | US$ 1,84 |
| `standard` completa, 7000 iterações | 1,18 h | US$ 3,89 |
| `fine` completa, 7000 iterações | 2,06 h | US$ 6,80 |

As três execuções completas da 0.2.0 custaram US$ 11,66 de instância, contra US$ 14,58 estimados.

**2000 iterações bastam para comparar desenhos.** Nas três execuções oficiais da geometria 1.0.2, a média das iterações de 1000 a 2000 ficou perto da média oficial, de 1000 a 7000:

| Execução | Diferença no Cd | Diferença no Cl | Em CL·A |
|---|---|---|---|
| Curva `standard` | -0,003 | -0,009 | 0,012 m² |
| Curva `fine` | 0,000 | -0,007 | 0,009 m² |
| Reta `standard` | 0,000 | -0,001 | 0,001 m² |

O erro é pequeno perto dos 3,4 m² que faltam. Um carro novo pode oscilar mais, então a prova final continua com 7000 iterações.

## Decisão
**Toda CFD roda na AWS, sob demanda. O spot sai do projeto.**

- **Plano do redesenho:** até 5 ajustes curtos, na `standard` do modo de curva com 2000 iterações, e 3 execuções de prova com 7000, que são a `standard` da curva, a `standard` da reta e a `fine` da curva. Estimativa de US$ 23,80.
- **Teto de US$ 25 no total**, definido pelo autor em 2026-12-31, somando ajuste, prova, falha e repetição. A folga é de cerca de US$ 1,20, então uma execução perdida já obriga a parar e perguntar.
- **Antes de cada execução**, o autor vê o gasto acumulado e o custo da próxima, e confirma. Se a próxima puder passar do teto, a sessão para e pergunta.
- **Antes de gastar**, a geometria passa nas verificações sem custo: medidas do regulamento, sólidos válidos, auto-interseção e `surfaceCheck`.
- **A primeira execução paga espera o teste de estabilidade do carro**, que nasce na primeira entrega da 0.4.0. O desenho e as verificações sem custo podem começar antes.
- **Depois do terceiro ajuste**, se o CL·A não chegou a 1,9 m², metade da meta, o autor decide se vale continuar.
- **Meta atingida**, os ajustes param e começa a prova. Limite atingido, vale a regra da ADR 0013.
- O alerta de US$ 20 por mês continua. Ele ignora crédito, então pode disparar dentro do teto.
- O checkpoint fica, para o caso de a instância parar. O `destroy` depois do uso e a conferência de sobras também.

### Pendências da CFD anterior
Nenhuma tem execução própria, para proteger a folga do teto.

| Critério da 0.2.0 e da 0.2.1 | Como é respondido |
|---|---|
| CA-05, convergência | Pelas 3 provas |
| CA-06, dependência de malha | Pela `standard` e pela `fine` da curva |
| CA-10, reta contra curva | Pelas duas `standard` |
| CA-07, retomada na AWS | Não é testado. Sem spot, a interrupção fica rara. A retomada só foi provada localmente e com host falso, e isso é um limite declarado |

O que reprovar nas provas vira limite declarado, com o número, sem terceira malha nem execução extra.

### O que muda no código e no runbook
Entra na spec do redesenho, antes da primeira execução paga:
- `nd_cloud up` compra só sob demanda. Saem a consulta de preço spot, a escolha de zona por preço e a oferta de reserva.
- O número de iterações vira opção do `up`, com 2000 no ajuste e 7000 na prova, e entra na chave de configuração do caso e na estimativa.
- `infra/` perde a variável de forma de compra, o bloco de spot, a etiqueta do pedido e as permissões de spot do papel.
- O runbook, os requisitos não funcionais e o C4 passam a dizer sob demanda.
- A geometria oficial e o `surfaceCheck` rodam no GitHub Actions, para não exigir Docker na máquina do autor.

## Alternativas descartadas
- **Spot, com ou sem reserva.** Custa cerca de um terço, mas pode cair no meio e perder tempo. Recusado pelo autor.
- **CFD na placa de vídeo do autor, com o `gpuSimpleFoam`.** Não teria custo de nuvem, mas pede WSL2, um programa sem uso conhecido por terceiros e um teste de equivalência antes do primeiro desenho. Descartada pelo autor em 2026-12-31.
- **Oito execuções completas.** Custariam cerca de US$ 34, sem ganho para escolher entre desenhos.
- **Prova curta também.** Com 2000 iterações na prova e o último ajuste valendo como a curva `standard`, o total cairia para cerca de US$ 14. A incerteza seria maior, e o CA-05 da 0.2.1 pede 7000. Fica como opção se o gasto precisar cair.

## Consequências
- Nenhuma execução cai por falta de spot, e o custo de cada uma é previsível.
- São poucas tentativas para muito trabalho. O carro pode não chegar à meta, e a ADR 0013 diz o que acontece.
- Até o código mudar, o `up` ainda tem spot como padrão. Nenhuma execução paga roda antes dessa mudança.

## Referências
- Amazon EC2 On-Demand Pricing, https://aws.amazon.com/ec2/pricing/on-demand/
- Amazon EC2 Spot Instances, interrupções, https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/spot-interruptions.html
- gpuSimpleFoam, https://github.com/Kev96Xiao/gpuSimpleFoam
