# ADR 0012, fonte da telemetria e limite da posição pública

Status: Aceita
Data: 2026-12-23
Substitui em parte: ADR 0002, só a menção ao FastF1 como biblioteca de dados

## Contexto
O projeto precisa de uma volta real de Interlagos em 2026 para validar a física, conforme a ADR 0008, e de um caminho que qualquer pessoa repita na própria máquina.

A consulta de 2026-12-23 mostrou duas coisas que o roadmap não previa:

1. **O FastF1 passou a exigir conta paga.** A Formula 1 passou a pedir autenticação na API de dados em outubro de 2026, e o FastF1 3.9.0 e posteriores pedem assinatura F1TV Access ou superior. Sem conta, o FastF1 3.10.0 não carregou nenhuma sessão do evento, e o servidor respondeu 401.
2. **A posição pública do carro não mostra o traçado.** A posição de cada carro cai sempre sobre a mesma linha fixa. Comparadas entre si, voltas de pilotos diferentes ficam a menos de 0,3 m no percentil 95. Isso vale para o treino seco, a classificação molhada, a primeira volta da corrida de 2026 e as corridas de 2023, 2024 e 2025. A documentação do OpenF1 avisa que o dado não tem detalhe da posição lateral. Uma volta processada pelo FastF1, publicada pelo TracingInsights, cai na mesma linha, a 0,15 m no percentil 95. Trocar de fonte não recupera o traçado.

## Decisão
- A telemetria vem do **OpenF1**, pela API HTTP de dados históricos, sem conta e sem credencial.
- O cliente usa a biblioteca padrão do Python. O `fastf1` não entra como dependência agora.
- **Teste do FastF1 a partir de março de 2027**, quando o autor volta a ter a assinatura F1TV, decisão do autor em 2026-12-23. O teste compara a mesma volta nas duas fontes, em amostragem, falhas, canais e posição. Adotar o FastF1 depois disso pede ADR nova. O OpenF1 continua sendo o caminho de quem não tem assinatura.
- A posição do carro serve **só para saber em que distância da volta ele está**. Ela nunca é apresentada como o traçado do piloto, nem usada como alvo de treino ou de validação lateral.
- O que se compara com o real é velocidade, acelerador, freio, marcha, tempo de setor e tempo de volta, ao longo da distância.

## Alternativas descartadas
- **FastF1 com conta F1TV.** É a biblioteca mais madura, mas exige assinatura de quem quiser reproduzir o projeto, põe uma credencial no ambiente e traz a mesma linha fixa.
- **Arquivos prontos do TracingInsights.** Não pedem conta, mas são dado já processado por terceiro, com interpolação feita antes de chegar ao projeto. Servem de conferência.
- **Extrair o traçado de vídeo a bordo.** Seria o traçado de verdade, mas a transmissão tem direitos reservados e a extração é um projeto à parte.

## Consequências
- Qualquer pessoa reproduz o download sem conta.
- O projeto não pode afirmar que comparou o traçado simulado com o real. O roadmap e a visão, que prometiam isso no Marco 1, mudam no mesmo PR desta ADR.
- O projeto depende de um serviço mantido por voluntários. O manifesto com hash garante a versão do dado já baixado, mas não que ele continue disponível.
- A licença do OpenF1 é CC BY-NC-SA 4.0. Serve a este projeto, sem fins comerciais, com crédito. O dado não entra no repositório, que é MIT.

## Referências
- OpenF1, documentação e termos, https://openf1.org/
- FastF1, notas da versão 3.9.0, https://github.com/theOehrly/Fast-F1/releases/tag/v3.9.0
- TracingInsights, telemetria de 2026, https://github.com/TracingInsights/2026
