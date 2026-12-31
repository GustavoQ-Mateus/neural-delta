# ADR 0015, desenho do domínio e contextos atuais

Status: Proposta
Data: 2026-12-31
Substitui em parte: ADR 0001, só a lista de contextos e a regra dos tipos de `telemetry`

## Contexto
A ADR 0001 definiu o monolito modular com portas e adaptadores, mas não disse como é o domínio por dentro. A partir da 0.4.0 ele passa a ter estado, passo de simulação e controle. O código também foi além da ADR em dois pontos:
- `geometry`, `cfd_results`, `platform` e `cli` existem e não estão na lista de contextos.
- `telemetry` entrega tipos próprios, como `ReferenceLap` e `LapSeries`, e a ADR pede só tipos do domínio.

## Decisão
**O domínio usa objetos imutáveis e funções puras, sem agregados. A simulação leva um carro por vez.**

### Contextos e dependências
| Contexto | Papel | Pode depender de |
|---|---|---|
| `track` | Domínio | Nenhum |
| `aero` | Domínio | `track` |
| `vehicle` | Domínio | `aero` |
| `driving` | Domínio | `vehicle`, `aero` e `track` |
| `learning` | Treino | Domínio, e `telemetry` pelas voltas de treino |
| `telemetry` | Adaptador de dados externos | `track` e `platform` |
| `geometry` | Gera o carro desenhado | `aero` e `platform` |
| `cfd_results` | Lê e registra o resultado da CFD | `aero`, `geometry` e `platform` |
| `platform` | Configuração, log, manifesto e experimentos | Nenhum contexto |
| `cli` | Borda | Todos |

`telemetry` pode ter tipos próprios. Eles vão para a `cli` e para `learning`, e nunca entram em `track`, `aero`, `vehicle` ou `driving`, que recebem números e tipos do domínio.

### Itens de desenho
| Item | Decisão |
|---|---|
| Divisão e organização interna | As da ADR 0001 |
| Domínio | `dataclass` congelada para estado, comandos e parâmetros. O passo recebe o estado e os comandos e devolve o próximo estado |
| Leitura e escrita | Um modelo só. CQRS e Event Sourcing não se aplicam, porque não há banco nem leitura com formato próprio |
| Comunicação | Chamada direta dentro da `sim`, e arquivo com contrato para a `web` |
| Dados | Arquivos em `data/`, com um dono por arquivo, manifesto e MLflow, conforme a ADR 0010. Arquivo de versão publicada não é sobrescrito |
| Falha | Entrada inválida é recusada antes de rodar. Saída da pista, valor inválido ou tempo esgotado encerra a volta com o motivo |
| Concorrência | Nenhuma dentro da simulação. O treino usa processos separados, cada um com o próprio estado e semente |
| Escala | O que satura primeiro é o custo do passo em Python. A meta é a dos requisitos não funcionais, e a medição decide antes de otimizar |
| Testes | TDD em toda regra e cálculo do domínio. Dado real por comando, fora do CI |

Interface de porta só entra quando houver mais de uma implementação ou um falso que o teste use.

## Alternativas descartadas
- **DDD tático com agregados.** Protege regras com estados e transições, mas aqui o centro é cálculo, e o agregado só guardaria campos.
- **Objeto mutável que avança a si mesmo.** Evita copiar o estado, mas dificulta repetir, comparar e testar um passo isolado.
- **Vários carros em lote, com vetores.** Pode ser mais rápido no treino, mas complica a física antes de ela existir. Volta se a medição da 0.4.0 ou da 0.5.0 pedir.
- **Mudar o código para caber na ADR 0001.** Mexeria em módulos entregues e testados sem ganho.

## Consequências
- O passo é testável sozinho e repetível bit a bit.
- Cada passo cria um estado novo, e o benchmark da 0.4.0 inclui esse custo.
- Passar para lote depois exige reescrever o passo.
- As regras de dependência novas entram no teste de arquitetura na 0.4.0.

## Referências
- Alistair Cockburn, Hexagonal Architecture, https://alistair.cockburn.us/hexagonal-architecture/
- Martin Fowler, CQRS, https://martinfowler.com/bliki/CQRS.html
- Python, `dataclasses`, instâncias congeladas, https://docs.python.org/3/library/dataclasses.html#frozen-instances
