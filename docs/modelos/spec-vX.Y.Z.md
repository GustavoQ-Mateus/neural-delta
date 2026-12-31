# Spec vX.Y.Z, <nome curto>

Status: Draft
Classificação: <Post | Agrupa | Interno>
Data: <AAAA-MM-DD>

## Objetivo
<O que muda para quem usa, em 2 ou 3 linhas.>

## Lugar no roadmap
- **O que do núcleo faz funcionar:** <qual parte, e como se vê que ela funciona>
- **Maior dúvida:** <o que ainda não se sabe se funciona, e como esta spec responde>

## Escopo
<O que entra, com o comportamento esperado, os limites e os casos de erro.>

## Fora do escopo
- <O que fica para depois, e em qual versão, se já se sabe>

## Desenho
- **Módulos tocados:** <contextos, e quem depende de quem>
- **Domínio:** <agregados, objetos de valor ou funções puras, e a regra que cada um protege>
- **Portas e adaptadores:** <interface definida pelo domínio e quem a implementa>
- **Fluxo:** <passo a passo do caminho principal, e o que acontece quando cada passo falha>
- **Dados e concorrência:** <dono do dado, limite da transação, repetição e acesso simultâneo>
- **Em TDD:** <regras que começam pelo teste>

## Decisões
- <ADR aplicada ou criada>

## Dependências novas
| Dependência | Para quê | Licença |
|---|---|---|
| <nome e versão> | <motivo> | <licença> |

## Critérios de aceite
| Id | Critério | Como verificar |
|---|---|---|
| CA-01 | <comportamento observável e testável> | <teste, comando ou tela> |

## Impacto em contrato e schema
<Arquivos em `docs/contratos/` e migrations, ou nenhum.>

## Impacto em segurança
<O que muda na superfície de ataque e a linha do modelo de ameaças.>

## O que observar
<Logs, métricas e alertas que mostram se funciona.>

## Divisão do trabalho
| Escopo | Branch | Worktree | Depende de |
|---|---|---|---|
| <escopo> | `feature/<nome-curto>` | `.worktrees/<nome-curto>` | <escopo ou nada> |

## Ações do autor
- <O que só o autor pode fazer, como criar conta, chave ou permissão>

## Changelog
<Vazio até o fechamento. Este texto vira a release no GitHub. Além do resultado de cada critério, diz o que do núcleo já funciona e o que mudou no roadmap.>
