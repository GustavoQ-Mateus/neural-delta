# Spec v0.2.1, convergência e dependência de malha da CFD

Status: Entregue em 2026-12-13
Classificação: Agrupa, entra no post da 0.2.0
Data: 2026-12-09
Branch: `feature/simulacao-aerodinamica`, entregue no mesmo PR da 0.2.0

## Objetivo
Trocar três critérios de aceite da spec 0.2.0 que a primeira execução real na AWS mostrou serem inatingíveis ou mal definidos para este caso, antes de a 0.2.0 ser entregue. O resto da 0.2.0 continua valendo sem mudança.

## Contexto
As duas malhas `standard` reais, geometria 1.0.2, 3.757.970 células e 2000 iterações, reprovaram o CA-05 da 0.2.0. Os resíduos param de cair perto da iteração 500, com queda de só 1,3 a 1,4 ordem no Uy. O Cd varia de 4 a 5% e o Cl de 33 a 101% nas últimas 500 iterações, em torno de médias estáveis.

A investigação da sessão cfd, registrada em `docs/relatorio-0.2.0-cfd.md` na seção "CA-05, a standard real reprova, e a investigação da oscilação", testou a tolerância do solver linear, o limitador de gradiente, a relaxação, a qualidade da malha e as rodas paradas. Nada disso remove a oscilação. Só a primeira ordem em `div(phi,U)` a remove, e muda o Cd em 5,9%, o que não é correção legítima. A conclusão, por exclusão e sem simulação transiente que a prove, é que a esteira oscila e o solver permanente de segunda ordem não a assenta. A amplitude cresce com o refinamento da malha.

A mesma investigação mostrou que o Cl do modo de curva muda muito com a malha: -0,03, -0,09 e -0,33 em três malhas. Uma porcentagem sobre um Cl perto de zero não mede nada, por isso o CA-06 passa a medir o Cl relativo ao Cd.

## Escopo
1. **Iterações.** O caso oficial passa de 2000 para 7000 iterações em todas as malhas, em `MESH_LEVELS` de `cfd/nd_cfd/settings.py`, e o estimador de custo acompanha.
2. **Resultado antigo não é reaproveitado.** Hoje o executor pula um par que já tem resultado no bucket e retoma de um checkpoint que existir. Um resultado ou checkpoint gerado com outra configuração do caso não pode ser reaproveitado. A sessão cfd escolhe o mecanismo e o descreve no relatório, e um teste prova que um checkpoint ou resultado de configuração diferente é ignorado.
3. **Pós-processamento** na `sim`, com os critérios novos abaixo: médias de lotes, estacionariedade, os limites do CA-05, o CA-06 com o Cl relativo ao Cd e o CA-10 com a incerteza da diferença.
4. **Relato.** O relatório de convergência e o README apresentam os coeficientes como média de iterações de um solver permanente, com a incerteza `2u`, e não como média de um escoamento transiente.
5. **Reprodutibilidade do diagnóstico.** Os scripts da investigação são versionados em `cfd/diagnostics/`, fora do caminho do executor, com um README curto que diz o que cada um faz.

## Fora do escopo
- Simulação transiente (URANS ou LES).
- Mudança da geometria, do modelo de turbulência ou dos esquemas numéricos do caso.
- Malha a mais para incerteza de discretização por três níveis.

## Critérios de aceite
Os critérios abaixo substituem os de mesmo número da spec 0.2.0. Os demais critérios da 0.2.0 continuam valendo como estão.

Definições, para todos os critérios abaixo:
- **Janela.** As iterações depois das primeiras 1000, descartadas como transiente.
- **Média e incerteza.** Para Cd e Cl, a média da janela e a incerteza `u` dessa média por médias de lotes (Flyvbjerg e Petersen, 1989), com pelo menos 10 lotes de pelo menos 500 iterações cada.

| Id | Critério | Como verificar |
|---|---|---|
| CA-05 | Cada modo, em cada malha, tem pelo menos 6000 iterações de janela e passa em três testes. **Estacionariedade:** a diferença entre as médias da primeira e da segunda metade da janela é no máximo `2 · sqrt(u_a² + u_b²)`, para Cd e Cl. **Incerteza do Cd:** `2u` do Cd é no máximo 0,5% do Cd médio. **Incerteza do Cl:** `2u` do Cl é no máximo 1% do Cd médio. Os resíduos não reprovam. São relatados a mediana do platô na janela e a razão entre a mediana da última metade e a da primeira metade, que deve ficar entre 0,5 e 2 | Relatório do pós-processamento e testes do pytest com séries sintéticas que passam e que reprovam em cada um dos três testes |
| CA-06 | Entre a malha `standard` e a `fine` do modo de curva, a diferença do Cd médio é no máximo 5% do Cd da `fine`, e a diferença do Cl médio é no máximo 5% do Cd da `fine`. As duas execuções passam no CA-05 | Duas execuções registradas e relatório do pós-processamento |
| CA-10 | O modo de reta tem menos arrasto e menos carga aerodinâmica que o modo de curva, na mesma malha: a diferença entre as médias é maior que `2 · sqrt(u_curva² + u_reta²)`, para o Cd e para o `-Cl` | Relatório do pós-processamento |

## Decisões da aprovação
- O limite do Cl em 1% do Cd no CA-05 é escolha do autor, não vem da referência. A 70 m/s, 1% do Cd corresponde a cerca de 29 N.
- Os resíduos deixarem de reprovar é desvio explícito da recomendação de três ordens de queda da política de precisão numérica do Journal of Fluids Engineering, publicada com Celik et al. (2008), aceito pelo autor porque a investigação mostrou um platô que nenhuma correção legítima remove.
- O limite do Cl no CA-06 em 5% do Cd foi proposto pela orquestradora e aprovado pelo autor.

## Impacto em contrato e schema
Nenhum. O contrato `docs/contratos/aero-scene.schema.json` não muda. Se o pós-processamento gravar a incerteza na cena, isso exige contrato novo e fica fora desta spec.

## Impacto em segurança
Nenhum. Não muda a superfície de ataque nem as permissões da AWS.

## Custo
Estimativa para a c7a.16xlarge sob demanda, a US$ 3,28 por hora, com 0,444 s por iteração medidos na `standard`:

| Execução | Duração | Custo |
|---|---|---|
| `standard` da curva, com o teste do CA-07 | 1,1 h | US$ 3,6 |
| `standard` da reta | 1,1 h | US$ 3,6 |
| `fine` da curva | 2,0 a 2,3 h, suposto | US$ 6,6 a 7,5, suposto |

O total fica perto de US$ 15, contra o orçamento de US$ 20 por mês. A duração da `fine` supõe o tempo por iteração proporcional ao número de células, que ainda não foi medido. Se ela não couber no teto de 3 horas do `up` sob demanda, um segundo `up` retoma do checkpoint. O teste do CA-07 na `standard` da curva valida essa retomada antes da `fine`.

## O que observar
- A amplitude da oscilação cresce com o refinamento, então a `fine` pode pedir mais que 7000 iterações. Se o CA-05 reprovar na `fine` por incerteza, o resultado é registrado como está, e mais iterações exigem spec nova.
- O Cl muda de sinal com as rodas paradas (-0,090 para +0,138 na malha intermediária). A carga aerodinâmica deste carro é pequena e sensível ao modelo, e o README do CA-16 diz isso.

## Verificação
- `sim/`: pytest com os testes novos do CA-05, do CA-06 e do CA-10, ruff, pyright e o teste de arquitetura.
- `cfd/` e `infra/`: pytest, incluindo o teste de que resultado e checkpoint de outra configuração não são reaproveitados, e `terraform test`.
- Execução real conforme o runbook: as duas `standard` e a `fine`, todas sob demanda, com o relatório do pós-processamento no changelog.

## Referências
- Celik, Ghia, Roache e Freitas, Procedure for Estimation and Reporting of Uncertainty Due to Discretization in CFD Applications, Journal of Fluids Engineering 130(7), 078001, 2008, https://doi.org/10.1115/1.2960953.
- Flyvbjerg e Petersen, Error estimates on averages of correlated data, Journal of Chemical Physics 91(1), 461 a 466, 1989, https://doi.org/10.1063/1.457480.

## Changelog

Entregue no mesmo PR da spec 0.2.0. Execuções sob demanda na c7a.16xlarge em us-east-1, geometria 1.0.2, 7000 iterações cada: `CORNER_MODE` `standard` e `STRAIGHT_MODE` `standard` em 2026-12-09 e `CORNER_MODE` `fine` em 2026-12-10. O custo está no changelog da 0.2.0.

**Exceção autorizada pelo autor em 2026-12-13.** O CA-05, o CA-06 e o CA-10 não passam, e o autor autorizou abrir o PR assim, sem spec nova, com a correção registrada em `docs/roadmap.md`, em "Correção da CFD".

### Resultado de cada critério
Números do relatório do pós-processamento, com `2u` entre parênteses.

| Id | Resultado | Números |
|---|---|---|
| CA-05 | Reprovado na `standard` da curva, só na estacionariedade do Cl. Passa na `fine` da curva e na `standard` da reta | Curva `standard`: Cd 0,712861 (0,001206), Cl -0,331494 (0,005404), metades do Cl diferem 0,011857 contra o limite de 0,007819. Curva `fine`: Cd 0,741257 (0,001235), Cl -0,287375 (0,006692). Reta `standard`: Cd 0,702581 (0,001381), Cl -0,163468 (0,002408). Razão dos resíduos entre 0,94 e 1,01 em todas |
| CA-06 | Reprovado. O Cd passa e o Cl não, e a `standard` não passou no CA-05 | Diferença do Cd de 3,831% e do Cl de 5,952% do Cd da `fine`, contra 5% |
| CA-10 | Reprovado pela regra, porque a `standard` da curva não passou no CA-05. As diferenças passam com folga | Arrasto 0,010279 contra o limiar de 0,001834. Carga 0,168026 contra 0,005916 |

### Escopo
1. `MESH_LEVELS` com 7000 iterações nas malhas `standard` e `fine`, em `cfd/nd_cfd/settings.py`.
2. Resultado e checkpoint levam a chave de configuração do caso, o sha256 dos arquivos de origem, e o executor ignora os de outra configuração, provado em `cfd/tests/test_configuration.py` e `cfd/tests/test_run.py`. Nas execuções reais, o checkpoint antigo da `fine` foi ignorado e a malha refeita.
3. Pós-processamento com médias de lotes, estacionariedade e os limites novos, em `sim/`, testado com séries sintéticas em `sim/tests/cfd_results/test_convergence.py` e `sim/tests/cfd_results/test_comparison.py`.
4. O relatório e o README apresentam os coeficientes como média de iterações de um solver permanente, com `2u`.
5. Scripts da investigação em `cfd/diagnostics/`, com README.

### Não verificado
- A retomada por checkpoint na AWS, que a seção de custo previa testar na `standard` da curva. O autor decidiu não testar, em 2026-12-09.
- O comparativo de malhas do modo de reta, que não tem execução `fine`.
