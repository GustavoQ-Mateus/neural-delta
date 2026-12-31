# ADR 0011, instância sob demanda como reserva do spot

Status: Aceita, com substituição proposta na ADR 0014
Data: 2026-12-08
Substitui em parte: ADR 0009, só a alternativa descartada "Instância sob demanda em vez de spot"

## Contexto
A ADR 0009 põe a CFD numa instância spot e descarta a sob demanda pelo custo. O spot pode não ter capacidade na região e no tipo escolhidos no momento do `apply`, e aí a execução não começa. Na aprovação da spec 0.2.0, o autor aceitou pagar o preço sob demanda nesse caso para não travar a entrega.

Na consulta de 2026-12-08, a c7a.8xlarge em us-east-1 custa cerca de US$ 1,64 por hora sob demanda e entre US$ 0,51 e US$ 0,66 por hora no spot, conforme a página de preços de terceiros listada nas referências. O alerta de US$ 20 por mês cobre cerca de 12 horas sob demanda contra 30 a 39 horas no spot.

## Decisão
- O spot continua sendo o padrão.
- Se o pedido de spot falhar por falta de capacidade, a linha de comando oferece a mesma instância sob demanda, mostra o custo estimado pelo preço sob demanda e só segue com a confirmação do autor.
- O checkpoint no S3, o `destroy` depois do uso e o alerta de orçamento valem igual para as duas formas.
- O changelog da spec registra qual forma cada execução usou, com o custo estimado e o real.

## Alternativas descartadas
- **Só spot, esperando a capacidade voltar.** Pode travar a entrega por tempo indefinido.
- **Trocar de família ou de região no spot.** Muda o tempo medido e o custo comparado na spec, e exige revalidar o caso.
- **Sob demanda sempre.** Custa cerca de três vezes mais sem necessidade.

## Consequências
- O comando de estimativa de custo da 0.2.0 consulta os dois preços.
- O Terraform recebe a forma de compra como variável.

## Referências
- Amazon EC2 On-Demand Pricing, https://aws.amazon.com/ec2/pricing/on-demand/
- Amazon EC2 Spot Instances, https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/using-spot-instances.html
- Preço da c7a.8xlarge consultado em 2026-12-08, https://instances.vantage.sh/aws/ec2/c7a.8xlarge
