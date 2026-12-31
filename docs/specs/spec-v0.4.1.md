# Spec v0.4.1, redesenho do carro

Status: Aprovada em 2026-12-31
Classificação: Agrupa, com a 0.7.0
Data: 2026-12-31

## Objetivo
Dar ao carro do projeto carga aerodinâmica e equilíbrio próprios, calculados por CFD, para ele tomar o lugar do carro provisório na corrida e na cena 3D. Tudo dentro do teto de US$ 25 da ADR 0014.

## Lugar no roadmap
- **O que do núcleo faz funcionar:** o carro que a rede pilota passa a ser o carro que o projeto desenhou. O Marco 1 só fecha com ele.
- **Maior dúvida:** se cinco ajustes bastam para sair de 0,45 m² e chegar a pelo menos 3,4 m² de CL·A, com o carro estável. A conta por parte responde primeiro, sem custo, e os três primeiros ajustes respondem depois.

**Número da versão.** 0.4.1 evita renumerar da 0.5.0 à 0.8.0. A regra pede MINOR para escopo novo, então é uma exceção: a spec corrige o carro entregue na 0.2.0, sem mudar contrato. Ela corre em paralelo e pode ser entregue depois da 0.5.0.

## De onde o carro parte
Geometria 1.0.2 no modo de curva, com média das iterações 1001 a 7000. Os valores das partes vêm só da pressão, no fim de cada execução.

| Medida, em CL·A | `standard` | `fine` |
|---|---|---|
| Total | 0,45 m² | 0,39 m² |
| Eixo dianteiro e traseiro | 0,42 e 0,03 m² | 0,44 e -0,05 m² |
| Asa dianteira | 0,59 m² | 0,60 m² |
| Asa traseira | 0,22 m² | 0,17 m² |
| Assoalho e fundo | 0,42 m² | 0,32 m² |
| Rodas e carroceria | -0,75 m² | -0,76 m² |

A soma das partes difere do total da CFD em 0,03 m² na `standard` e em 0,06 m² na `fine`.

**A `standard` mostra cerca de 30% mais carga que a `fine` na asa traseira e no assoalho**, as duas partes que mais precisam crescer. Por isso a malha que decide a meta é escolhida antes das execuções, em Decisões.

O que a meta de 3,8 m² pede de cada parte, em conta do próprio projeto:

| Parte | Meta da ADR 0013 | Área disponível | Coeficiente médio necessário |
|---|---|---|---|
| Asa dianteira | 1,0 m² | 0,72 m², voltada para baixo no carro atual | 1,4 |
| Asa traseira | 1,1 m² | 0,53 m², a maior planta que cabe em RV-RW-PROFILES | 2,1 |
| Assoalho e fundo | 2,5 m² | 5,1 m², voltada para baixo no carro atual | 0,5 |

**Reduzir a sustentação das rodas e da carroceria vale tanto quanto ganhar carga.** Cada 0,1 m² recuperado ali conta igual.

## Escopo
A spec tem quatro entregas. **Nenhuma execução paga acontece antes da entrega 3.**

### Entrega 1, nuvem sob demanda e verificação sem custo
1. **Compra só sob demanda**, conforme a ADR 0014. Sai todo o código, a opção, a variável, a etiqueta e a permissão da forma de compra antiga, em `nd_cloud`, `infra/` e `infra/bootstrap/`. A zona tem um padrão fixo e pode ser trocada. Falta de capacidade para o comando, sem trocar nada sozinho.
2. **Iterações como opção do `up`**, com 2000 no ajuste e 7000 na prova.
   - O número segue do `up` até o caso, o `case-meta.json` e a estimativa.
   - Ele entra na chave de configuração do caso, que hoje só cobre os arquivos-fonte.
   - Ajuste e prova da mesma geometria ficam em caminhos separados, no bucket e no download: `results/<versão>/<modo>/<malha>-<iterações>/`.
3. **Controle do gasto.**
   - O `up` guarda cada execução num registro no bucket de estado, em `cfd/spend.json`, que sobrevive ao `destroy`. O papel do projeto já tem acesso a essa pasta.
   - Antes de confirmar, ele mostra o gasto acumulado, a estimativa da próxima e o saldo.
   - Estimativa maior que o saldo é recusada.
   - A instância se desliga no menor destes dois tempos: 1,5 vez a estimativa ou o que o saldo paga.
   - Execução sem duração conhecida conta pelo tempo máximo. Registro ilegível ou execução ainda aberta impede uma nova.
4. **Geometria oficial no GitHub Actions**, num workflow manual sem credencial da nuvem.
   - Gera a geometria no contêiner da `sim` e roda o `surfaceCheck` no contêiner da `cfd`, nos dois modos.
   - Publica um pacote com os arquivos, os hashes e o resultado.
   - O `up` recusa geometria sem esse resultado aprovado ou com hash diferente.
5. **Ensaio de malha no mesmo workflow**, só `snappyHexMesh` e `checkMesh` na `standard`, sem calcular o escoamento. Uma malha reprovada na AWS custaria perto de US$ 1, quase toda a folga do teto.
   - O ensaio é testado antes com a geometria 1.0.2. A estimativa é de cerca de 1 hora em 4 núcleos, e o limite é a memória de 16 GB.
   - Se não couber, sai da spec, e isso é registrado.
   - Ele reduz o risco, mas não o elimina, porque a divisão em 64 núcleos muda um pouco a malha.
6. **Documentação de operação:** runbook, C4 e modelo de ameaças passam a dizer sob demanda. Sai do runbook a subseção de transição do acesso, já concluída.

### Entrega 2, conta por parte e primeiro desenho
7. **Carga por parte e por eixo**, no contexto `cfd_results`, a partir de resultados que o caso já gera.
   - Partes: asa dianteira, asa traseira, assoalho e fundo, rodas, carroceria.
   - Eixos: colunas `Cl(f)` e `Cl(r)` do OpenFOAM.
8. **Relatório de ajuste**, separado do de convergência. Usa a média das iterações 1001 a 2000 e diz que não prova convergência.
9. **Regras que faltam no teste do regulamento.** Um carro mais agressivo encosta em limites que hoje ninguém confere:

| Artigo | O que conferir |
|---|---|
| C3.10.1, de (e) a (k) | Forma, espessura no fim de cada perfil e inclinação das superfícies da asa dianteira |
| C3.11.1, de (b) a (g) | Até três perfis na asa traseira, saída do primeiro a no máximo 10 graus, curvaturas e folgas |
| C3.5.1 | Assoalho dentro do volume e no máximo duas seções por plano Z |
| C3.5.4 | Raio mínimo de 25 mm no assoalho principal, com as exceções do artigo |
| C3.5.12 (p) | Fundo coincidente com o volume de referência nas regiões prescritas |

   O texto público não traz as medidas de `RS-FLOOR-REF` e `RS-FLOOR-STEP`. O projeto declara a região que adotou, e isso é interpretação própria.
10. **Desenho 2.0.0**, dentro dos limites acima. O que pode mudar: número, corda e incidência dos perfis das asas, forma do difusor, borda do assoalho, placas e carroceria. Rodas, entre-eixos e altura do carro não mudam.
11. **Previsão por parte, antes de gastar.** O relatório traz a carga esperada de cada parte, com o método e a referência pública. O autor vê a previsão antes do primeiro ajuste. Se ela não chegar a 3,4 m², ele decide se vale começar.

### Entrega 3, ajustes e prova
12. **Até 5 ajustes**, na `standard` do modo de curva com 2000 iterações. Cada um segue a mesma ordem:

| Passo | O que acontece |
|---|---|
| Desenhar | Versão nova da geometria, de 2.0.0 em diante, com a previsão escrita antes |
| Verificar sem custo | Regras do regulamento, `surfaceCheck` e ensaio de malha |
| Confirmar | O autor vê gasto acumulado, custo e saldo, e confirma |
| Rodar | Uma execução por vez |
| Ler | Carga por parte e por eixo, previsão contra resultado e estabilidade |

   - **Parada por sucesso:** pelo menos 3,4 m², com 40 a 50% na frente e carro estável.
   - **Parada para decidir:** depois do terceiro ajuste, com menos de 1,9 m².
   - **Limite atingido:** segue para a prova o carro estável com mais carga.
   - **Nenhum estável:** não há prova, e o autor decide.
13. **Prova, com 7000 iterações, nesta ordem:** `standard` da curva, `standard` da reta, `fine` da curva. Os ajustes não testam o modo de reta. Se a prova mostrar o carro instável em qualquer modo, o trabalho para antes da `fine`, que é a mais cara.
14. **Estabilidade** pelo teste do CA-05 da 0.4.0, com os coeficientes por eixo de cada resultado.

### Entrega 4, o carro entra no projeto
15. **Arquivo `sim/parameters/car-2.0.0.json`.** CL·A, CD·A e divisão por eixo dos dois modos passam a ter origem `cfd`. O resto fica igual ao carro provisório.
16. **Comparação da 0.4.0 refeita** com o carro próprio, ao lado do provisório. O resultado é mostrado e não reprova esta spec, conforme a ADR 0013.
17. **Cena 3D nova**, com o carro próprio e a mesma malha nos dois modos. Só os arquivos da cena mudam, a menos que a causa abaixo esteja na tela. A linha de corrente que termina na roda traseira tem a causa achada e é corrigida ou explicada na tela.

## Fora do escopo
- Qualquer ajuste do carro pela telemetria, conforme a ADR 0013.
- CFD fora da AWS, e qualquer execução além das 8 do plano sem nova decisão do autor.
- Altura do carro variando, inclinação, ar sujo e vácuo.
- Redesenho da interface e visual novo da cena, que são da 0.7.0.
- Teste de retomada na AWS, conforme a ADR 0014.
- Novo treino da rede, que é da 0.6.0.

## Desenho
- **Módulos tocados:** `geometry` e `cfd_results` na `sim`, `nd_cfd`, `nd_cloud`, `infra/` e os arquivos da cena na `web`. `vehicle` não muda. A `cli` lê o resultado da CFD e chama o teste de estabilidade.
- **Domínio:** objetos imutáveis e funções puras, conforme a ADR 0015.

| Objeto ou função | Regra que protege |
|---|---|
| Carga por parte | Toda face pertence a uma parte só, e a soma fecha com o total dentro da tolerância |
| Carga por eixo | As duas parcelas somam a carga total |
| Relatório de ajuste | Nunca se apresenta como convergido |
| Saldo | Gasto acumulado mais a próxima execução nunca passa do teto |

- **Convenção dos eixos:** o OpenFOAM toma o momento no nível do chão, no meio do entre-eixos. As parcelas já incluem a transferência de carga causada pelo arrasto, e o modelo físico não pode somá-la de novo.
- **Portas e adaptadores:** nenhuma interface nova. A `cli` da `nd_cloud` lê e grava o registro de gasto pelo mesmo acesso à AWS que já usa.
- **Fluxo do `up`:**

| Passo | Se falhar |
|---|---|
| Conferir identidade e verificação da geometria | Recusa, sem criar nada |
| Ler o registro de gasto | Recusa, sem criar nada |
| Estimar e comparar com o saldo | Recusa e mostra quanto falta |
| Pedir a confirmação | Para, sem criar nada |
| Registrar a execução e aplicar | Se a instância não subir, a execução fecha com gasto zero só depois de conferir que ela não existe |
| Fechar o registro com a duração real | Sem duração, conta o tempo máximo |

- **Dados e concorrência:** uma execução por vez. O registro de gasto tem um dono só, o `nd_cloud`.
- **Em TDD:** saldo e recusas do `up`, tempo máximo, chave de configuração com iterações, caminhos separados, recusa de geometria sem verificação, carga por parte e por eixo, relatório de ajuste e regras novas do regulamento.
- **Quebra proposital na revisão:** com a soma do gasto acumulado desligada, o teste do CA-03 tem de reprovar.

## Decisões
- ADR 0013: meta, estabilidade e o que acontece abaixo da meta.
- ADR 0014: sob demanda, 5 ajustes, 3 provas e teto de US$ 25.
- ADR 0007: geometria própria dentro do regulamento, com versão nova.

Aprovadas com esta spec:
- **A `standard` decide a meta e alimenta o carro da corrida, nos dois modos.** É a única malha com os dois modos, e é a dos ajustes. A `fine` mostra a incerteza. Se a `standard` passar de 3,4 m² e a `fine` não, o texto público traz os dois números.
- **Ensaio de malha no GitHub Actions**, sem calcular escoamento. O repositório é público, e os executores padrão não têm custo.
- **Número 0.4.1**, como exceção explicada acima.

## Dependências novas
Nenhuma prevista. Se a entrega 2 precisar de uma, ela volta ao autor antes.

## Critérios de aceite
| Id | Critério | Como verificar |
|---|---|---|
| CA-01 | Nenhum caminho do código compra de outra forma que não sob demanda, e o papel do projeto não tem permissão para isso | `terraform test`, testes do `nd_cloud` e busca no código |
| CA-02 | Ajuste e prova da mesma geometria nunca reaproveitam nem sobrescrevem o resultado um do outro | Testes em `cfd/` e `infra/`, com 2000 e 7000 iterações |
| CA-03 | O `up` recusa a execução cuja estimativa passa do saldo, e o tempo máximo da instância nunca permite passar de US$ 25 no total | Testes com saldo cheio, justo, curto, registro ilegível e execução aberta |
| CA-04 | Duas execuções do workflow no mesmo commit dão os mesmos hashes, e o `up` recusa geometria sem verificação aprovada | Duas execuções no GitHub Actions e teste do `up` |
| CA-05 | O ensaio de malha aprova a geometria 1.0.2 no GitHub Actions, ou é retirado com o motivo registrado | Execução do workflow |
| CA-06 | A soma das partes fica a no máximo 0,10 m² do total da CFD nas três execuções existentes, e os dois eixos somam o total a no máximo 0,001 m² | Teste com dado sintético no CI e comando com os resultados existentes |
| CA-07 | Toda geometria enviada à AWS respeita as regras antigas e as novas, nos dois modos, com um caso que reprova para cada regra nova | Testes do pytest |
| CA-08 | Cada ajuste tem previsão anterior à execução, resultado por parte e por eixo, estabilidade, custo estimado e custo real | Tabela no changelog, com o commit da previsão anterior ao resultado |
| CA-09 | **Carro final**, conforme a tabela de resultado | Relatório da prova |
| CA-10 | **Estável nos dois modos** a 100, 200 e 300 km/h, pelo teste do CA-05 da 0.4.0 | Comando com os coeficientes da prova |
| CA-11 | A prova é medida pelos critérios CA-05, CA-06 e CA-10 da 0.2.1. O que reprovar vira limite declarado, com o número | Relatório do pós-processamento |
| CA-12 | O arquivo do carro novo passa na validação da 0.4.0, com origem `cfd` nos valores aerodinâmicos e nenhum valor de telemetria | Teste do pytest |
| CA-13 | A comparação da 0.4.0 roda com o carro próprio e fica registrada ao lado do provisório | Comando com dado real, no changelog |
| CA-14 | A cena nova cumpre o contrato e o limite de 10 MB, usa a mesma malha nos dois modos e foi vista no navegador nos temas claro e escuro e nos dois idiomas | Vitest e prints em `docs/midia/` |
| CA-15 | Depois do uso, só restam o bucket de estado e o que o bootstrap criou, e o gasto total fica em até US$ 25 | `leftovers`, registro de gasto e Cost Explorer |

### Resultado do carro final
Medido na `standard` da curva, com 7000 iterações.

| Resultado | Condição | O que acontece |
|---|---|---|
| **Meta atingida** | CL·A de pelo menos 3,4 m², 40 a 50% na frente, estável nos dois modos | O carro próprio entra na corrida |
| **Abaixo da meta** | Estável nos dois modos, fora de um dos outros limites | O carro próprio entra com o número real, e o texto público diz que ficou abaixo |
| **Reprovado** | Instável em algum modo | A corrida segue com o provisório, a spec não fecha e o autor decide |

## Custo
Estimativas da ADR 0014, com a c7a.16xlarge a US$ 3,28 por hora:

| Etapa | Execuções | Estimativa | Acumulado |
|---|---|---|---|
| Ajustes | 5, a US$ 1,84 | US$ 9,20 | US$ 9,20 |
| Prova, `standard` da curva e da reta | 2, a US$ 3,89 | US$ 7,78 | US$ 16,98 |
| Prova, `fine` da curva | 1 | US$ 6,80 | US$ 23,78 |

Antes da `fine`, o saldo previsto é de US$ 8,02, que paga cerca de 2,4 horas contra 2,1 estimadas. Se os ajustes pararem antes do quinto, a folga cresce. O GitHub Actions não tem custo em repositório público.

## Riscos
- **O carro pode ficar longe da meta.** Faltam cerca de 8 vezes de carga na `standard`, com cinco tentativas. A previsão por parte e a parada no terceiro ajuste limitam o gasto.
- **O modo de reta só aparece na prova.** Se ele desequilibrar o carro, corrigir pede execução fora do plano.
- **A malha pode favorecer o resultado.** A `standard` já lê mais carga que a `fine` nas partes que vão crescer.
- **A `fine` pode não caber no saldo** se alguma execução falhar. Nesse caso ela não roda sem nova decisão do autor.

## Impacto em contrato e schema
Nenhum em `docs/contratos/`. A interface entre `cfd/` e `sim/`, em `cfd/OUTPUT.md`, muda no caminho do resultado.

## Impacto em segurança
- O papel do projeto perde permissões. Nenhuma é acrescentada.
- O workflow novo não recebe credencial nem segredo e tem só leitura do repositório.
- O pacote baixado do GitHub Actions é conferido por hash antes de ir para a AWS.
- O modelo de ameaças ganha a linha do registro de gasto adulterado ou apagado, que faria o teto deixar de valer.

## O que observar
- Gasto acumulado e saldo em toda execução.
- Previsão contra resultado, por parte, a cada ajuste.
- Diferença entre a `standard` e a `fine` na asa traseira e no assoalho.

## Verificação
- `sim/`, `cfd/` e `infra/`: `uv sync --locked`, `ruff check`, `ruff format --check`, `pyright` e `pytest`.
- `infra/`: `terraform fmt -check`, `validate` e `test`.
- `web/`: a verificação completa do projeto, por causa dos arquivos da cena.
- Execuções reais pelo runbook, com o resultado de cada critério no changelog.

## Divisão do trabalho
| Escopo | Branch | Worktree | Depende de |
|---|---|---|---|
| Entrega 1, `infra`, `cfd` e workflow | `feature/cfd-sob-demanda` | `.worktrees/cfd-sob-demanda` | Esta spec na `main` |
| Entrega 2, `sim`, só `geometry`, `cfd_results` e o mínimo na `cli` | `feature/carro-redesenho` | `.worktrees/carro-redesenho` | Esta spec na `main` |
| Entrega 3, ajustes e prova | `feature/carro-ajustes` | `.worktrees/carro-ajustes` | Entregas 1 e 2 e a primeira entrega da 0.4.0, todas na `main` |
| Entrega 4, `sim` e arquivos da cena na `web` | `feature/carro-proprio` | `.worktrees/carro-proprio` | Entrega 3 e a segunda entrega da 0.4.0 na `main` |

As entregas 1 e 2 podem correr ao mesmo tempo que a física do carro. O workflow manual só funciona depois de estar na `main`, então a entrega 1 entra antes do primeiro ajuste.

## Ações do autor
- Reaplicar o `infra/bootstrap/` depois da entrega 1, para o papel perder as permissões antigas. Não tem custo.
- Confirmar o custo de cada execução na hora.
- Ver a previsão por parte antes do primeiro ajuste.
- Decidir depois do terceiro ajuste, se a carga estiver abaixo de 1,9 m².

## Referências
- FIA 2026 F1 Regulations, Section C [Technical], Issue 21, artigos C3.5, C3.10 e C3.11 e Apêndice C2, conforme a ADR 0008.
- GitHub, executores hospedados, https://docs.github.com/en/actions/reference/runners/github-hosted-runners

## Changelog
