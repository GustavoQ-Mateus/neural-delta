# Guia de planejamento

Vale antes da 0.1.0, conforme a seção 2 do `AGENTS.md`. A sessão conduz e recomenda com o motivo, e o autor decide. Um passo por vez, cada documento em Draft até a aprovação. Nenhum código nesta fase, a não ser teste curto e descartável para tirar uma dúvida, autorizado pelo autor.

O centro é a arquitetura, nos passos 4 e 5. Os três primeiros existem para dar a ela o que precisa e são curtos.

## 1. O que o sistema faz
Documento: `docs/produto/visao.md`, com cerca de uma página
- O que o sistema faz, do começo ao fim?
- Qual é o núcleo, em uma frase? Se essa parte não funcionar, o sistema não existe.
- Como se vê que o núcleo funciona?
- O que o autor quer praticar ou mostrar com o projeto?
- O que fica fora?

## 2. Exigências técnicas
Documento: `docs/arquitetura/requisitos-nao-funcionais.md`
- Quanto o sistema precisa processar, em pedidos, arquivos, quadros ou passos de simulação, no começo e no limite previsto?
- Qual tempo de resposta, volume de dados, custo mensal e disponibilidade?
- Que dado é sensível?
- O que limita o projeto, como máquina, custo, licença ou lei?
- Quais três qualidades pesam mais? Elas decidem o empate no passo 4.

Número sem fonte é marcado como estimativa, com o jeito de medir depois.

## 3. Domínio
Documentos: `docs/produto/glossario.md` e o rascunho dos contextos
- Quais são os contextos e o que cada um faz?
- Quem depende de quem, e quem é dono de cada dado?
- Onde há regra de negócio de verdade e onde é só cadastro?

## 4. Arquitetura
Documento: `docs/adr/0001-estilo-de-arquitetura.md`

Comparar pelo menos duas opções, uma delas a mais simples que atende:

| Critério | Opção mais simples | Outra opção |
|---|---|---|
| Atende aos números do passo 2 | <como> | <como> |
| Três qualidades que mais pesam | <como> | <como> |
| Esforço para construir e operar | <estimativa> | <estimativa> |
| Testar a regra sem banco, rede e nuvem | <como> | <como> |
| Custo de mudar depois | <qual> | <qual> |
| O que o autor pratica com ela | <o quê> | <o quê> |

Estilos a considerar, conforme o problema:

| Estilo | Serve quando | Cobra |
|---|---|---|
| Monolito modular | Ponto de partida de quase todo projeto | Disciplina nas fronteiras, garantida por teste |
| Serviços por contexto | Partes precisam de escala, linguagem, hardware ou entrega próprios | Rede, contratos, falha parcial e operação |
| Orientado a eventos | Muitos consumidores, picos ou etapas que não esperam umas pelas outras | Duplicidade, ordem e consistência eventual |
| Pipeline de etapas | Dado passa por transformações em sequência | Retomada e versão de cada etapa |

Perguntar ao autor os nove itens de desenho da seção 3 do `AGENTS.md`, um bloco curto por vez. O que ajuda a decidir:

| Conceito | Entra quando | Sinal de exagero |
|---|---|---|
| Hexagonal ou Clean Architecture | A regra precisa ser testada sem banco, rede, modelo ou nuvem | Interface com uma implementação só e sem teste que a use |
| DDD tático | Há regras que não podem ser quebradas, com estados e transições | Agregado que só guarda campos |
| Funções puras | O centro é cálculo, como física, pontuação ou previsão | Classe criada só para guardar uma função |
| CQRS | A leitura pede formato ou escala bem diferente da escrita | Dois modelos iguais |
| Event Sourcing | O histórico é o dado principal e o estado precisa ser reconstruído | Só se queria auditoria |
| Fila ou evento | Quem chama não precisa esperar, ou vários consomem | Dois módulos no mesmo processo falando por fila |
| Outbox | Gravar no banco e publicar evento precisam andar juntos | Não há evento publicado |
| Saga | A operação passa por mais de um serviço e precisa desfazer | Tudo cabe numa transação |
| TDD | Regra, cálculo ou decisão com resultado esperado conhecido | Tela, infraestrutura ou treino de modelo |

A ADR traz tudo o que a seção 3 do `AGENTS.md` pede.

## 5. Desenho
Documentos: `docs/arquitetura/`, `docs/contratos/`, `docs/seguranca/` e as demais ADRs
- C4 de contexto e de contêineres, com a spec em que cada contêiner entra.
- Modelo de dados e o fluxo principal, passo a passo.
- Como as partes conversam e o que acontece quando uma falha.
- Estrutura de pastas e as regras que o teste de arquitetura vai conferir.
- Ameaças principais e a proteção de cada uma.
- Uma ADR por escolha difícil de desfazer, como linguagem, banco e licença.

## 6. Roadmap
Documento: `docs/roadmap.md`, pelo modelo
- Qual é a menor fatia que faz o núcleo funcionar de ponta a ponta?
- Ela passa pelas partes principais da arquitetura? Se não, o que falta e em qual spec entra?
- O que ninguém sabe ainda se funciona, e qual teste curto responde?
- Alguma spec aprofunda uma parte antes de o núcleo funcionar inteiro? Se sim, ela vai para depois.
- Cada linha diz o que do núcleo faz funcionar?

## Conferência final
- [ ] Os nove itens de desenho foram perguntados e têm a resposta do autor na ADR 0001.
- [ ] Os seis passos têm documento aprovado pelo autor.
- [ ] O núcleo, a primeira fatia e a ADR 0001 falam da mesma coisa.
- [ ] Toda parte do núcleo tem uma spec que a entrega.
- [ ] Todo contêiner do C4 tem uma spec em que entra.
- [ ] Toda dúvida que pode derrubar o núcleo tem teste marcado antes da spec que depende dela.

## Referências
- Microsoft, estilos de arquitetura, https://learn.microsoft.com/en-us/azure/architecture/guide/architecture-styles/
- arc42, estratégia da solução, https://docs.arc42.org/section-4/
- Martin Fowler, Monolith First, https://martinfowler.com/bliki/MonolithFirst.html
- Alistair Cockburn, Hexagonal Architecture, https://alistair.cockburn.us/hexagonal-architecture/
- Martin Fowler, Domain Driven Design, https://martinfowler.com/bliki/DomainDrivenDesign.html
- Martin Fowler, CQRS, https://martinfowler.com/bliki/CQRS.html
- Martin Fowler, Event Sourcing, https://martinfowler.com/eaaDev/EventSourcing.html
- Martin Fowler, Test Driven Development, https://martinfowler.com/bliki/TestDrivenDevelopment.html
- Chris Richardson, outbox e Saga, https://microservices.io/patterns/data/transactional-outbox.html e https://microservices.io/patterns/data/saga.html
- Shape Up, Get One Piece Done, https://basecamp.com/shapeup/3.2-chapter-11
- Google, Rules of Machine Learning, https://developers.google.com/machine-learning/guides/rules-of-ml
- The Scrum Guide, https://scrumguides.org/scrum-guide.html
