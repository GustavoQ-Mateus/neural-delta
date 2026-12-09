# ADR 0004, formato da simulação

Status: Aceita
Data: 2026-12-08

## Contexto
A mesma física serve ao treino, que roda milhões de passos sem tela, e à visualização, que mostra uma volta no navegador. As duas precisam dar o mesmo resultado, e todo resultado precisa ser reproduzível pela semente, conforme a seção 19 do `AGENTS.md`.

## Decisão
- **Passo fixo de tempo**, configurável, igual no treino e no que é exportado para a web. O valor padrão é escolhido na spec que cria o modelo físico, com o benchmark de precisão e de velocidade.
- **Sem tela.** A simulação nunca desenha nada. A web reproduz o que foi gravado.
- **Determinística.** Toda aleatoriedade vem de um gerador criado a partir da semente da execução.
- **Ambiente no padrão Gymnasium** para o treino, com observação, ação e recompensa definidas na spec do Marco 1.
- **Saída gravada como volta simulada**, um arquivo com a série de estados e comandos por passo, no formato definido em `docs/contratos/`, com a versão do modelo físico e a semente no cabeçalho.

## Alternativas descartadas
- **Passo variável.** Quebra a reprodutibilidade e faz o treino e a tela divergirem.
- **Simulação rodando dentro do navegador desde o início.** Exigiria portar a física para TypeScript e manter duas versões. O modelo treinado pode ir ao navegador por ONNX depois, se uma spec pedir.

## Consequências
- O que o visitante vê é exatamente o que a física calculou.
- O arquivo da volta simulada é um contrato. Mudança incompatível muda a versão.

## Referências
- Gymnasium, API de ambiente, https://gymnasium.farama.org/api/env/
- NumPy, geradores aleatórios com semente, https://numpy.org/doc/stable/reference/random/generator.html
