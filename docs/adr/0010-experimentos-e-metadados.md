# ADR 0010, experimentos e metadados

Status: Aceita
Data: 2026-12-08

## Contexto
A seção 19 do `AGENTS.md` exige que todo experimento seja reproduzível, com semente, versão do código, versão dos dados, hiperparâmetros e ambiente, e que o dataset tenha versão. O autor pediu que cada dado, experimento e simulação guarde a origem, a edição do regulamento, a temporada, a corrida, a versão do modelo físico e a semente. O projeto tem um autor só e roda localmente.

## Decisão
- **MLflow com armazenamento local**, em banco SQLite e artefatos em `data/`, fora do git. Cada treino, simulação e CFD é uma execução registrada.
- **Campos obrigatórios em toda execução:** semente, commit do git, se havia alteração não commitada, hash do manifesto de dados, edição do regulamento, versão do modelo físico, versão da geometria quando houver, hiperparâmetros e versões de Python e das bibliotecas. A linha de comando recusa rodar sem eles.
- **Versão dos dados por manifesto com hash.** Cada download gera uma entrada com fonte, URL, temporada, corrida, sessão, data do download, licença e hash SHA-256. O conjunto de avaliação é fixado no manifesto e nunca entra no treino.
- **Artefato pesado fora do git,** como dado baixado, resultado de CFD, checkpoint e modelo exportado, sempre com script que baixa ou gera.

## Alternativas descartadas
- **DVC.** Resolve versão de dataset com armazenamento remoto, mas para dados que qualquer pessoa baixa da fonte pública um manifesto com hash basta. Entra por ADR nova se o projeto passar a gerar datasets próprios grandes para compartilhar.
- **MLflow com servidor remoto.** Sem uso compartilhado, seria custo e operação sem função.
- **Weights & Biases.** Serviço externo com conta, para um registro que pode ficar local.

## Consequências
- Qualquer resultado divulgado aponta para a execução que o produziu, com o método e a métrica.
- A spec 0.1.0 já entrega o registro e o manifesto funcionando, com teste.

## Referências
- MLflow Tracking, https://mlflow.org/docs/latest/ml/tracking/
- SHA-256, FIPS 180-4, https://csrc.nist.gov/pubs/fips/180-4/upd1/final
