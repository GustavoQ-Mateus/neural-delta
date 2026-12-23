# ADR 0002, linguagem de cada parte

Status: Aceita, substituída em parte pela ADR 0012 na menção ao FastF1
Data: 2026-12-08

## Contexto
A simulação e o treino usam o ecossistema de aprendizado de máquina, como PyTorch, Gymnasium, MLflow e FastF1, que é Python. A visualização roda no navegador. A nuvem é declarada em código, conforme a seção 11 do `AGENTS.md`.

## Decisão
| Parte | Linguagem | Motivo |
|---|---|---|
| Simulação, treino, dados, geometria e pós-processamento da CFD | Python | FastF1, Gymnasium, PyTorch e MLflow são bibliotecas Python. Uma linguagem só no núcleo evita ponte entre processos |
| Visualização | TypeScript estrito | three.js e Next.js são do ecossistema JavaScript, e o tipo estrito pega erro de contrato |
| Infraestrutura | HCL do Terraform | Exigido pela seção 11 |
| CFD | Dicionários do OpenFOAM | Formato nativo da ferramenta, conforme a ADR 0006 |

A versão exata de cada uma é fixada na spec 0.1.0, na mais nova que todas as bibliotecas usadas suportam.

## Alternativas descartadas
- **Física em C++ ou Rust com ligação para Python.** É mais rápida, mas o requisito de 100 vezes o tempo real ainda não foi medido como impossível em Python com NumPy. Pela seção 18, otimização só depois de medir. Se o benchmark falhar, uma ADR nova decide.
- **Pygame ou Arcade para ver a simulação.** Descartado pelo autor em 08/12. A única interface é a web, conforme a ADR 0005.

## Consequências
- O CI tem dois conjuntos de verificação, Python e TypeScript, mais o `terraform validate`.
- O contrato dos arquivos trocados entre Python e TypeScript gera os tipos do lado da web.

## Referências
- Gymnasium, https://gymnasium.farama.org/
- FastF1, https://docs.fastf1.dev/
- three.js, https://threejs.org/docs/
