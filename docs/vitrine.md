# Vitrine, Neural Delta

Ficha de divulgação. Atualizada ao fechar cada spec, é a base dos posts no LinkedIn e das frases de currículo. Só fatos que existem no código, com o arquivo que comprova quando for afirmação técnica.

## Estado atual
- **Em uma frase:** simulador de corrida em que redes neurais vão pilotar carros com física real. Hoje tem um carro de fórmula próprio, a CFD dele na AWS, uma cena 3D do ar passando pelo carro e uma página com voltas reais de 2026 em Interlagos.
- **Última spec entregue:** v0.3.0, Interlagos real, 2026-12-23
- **Spec em andamento:** nenhuma
- **Situação do projeto:** ativo

## O que mudou na última spec
O projeto ganhou a base real contra a qual o carro simulado vai ser comparado. Um comando baixa a pista de Interlagos e a telemetria pública de um treino de 2026, com hash e licença de cada arquivo no manifesto. Outro alinha as voltas à pista e exporta a volta de referência e as melhores voltas dos oito carros mais rápidos. O site mostra essas voltas em três vistas, com mapa, tabela de tempos e gráficos, e a volta rodando.

O diagnóstico da aerodinâmica mostrou que o carro do projeto ainda não tem carga para acompanhar a volta real nas curvas rápidas. A correção é decidida na 0.4.0.

**Cuidado ao divulgar:** ainda não há rede neural nem carro simulado na pista. Toda diferença de tempo mostrada é entre voltas reais. A interface é provisória, de protótipo.

## O que as specs 0.2.0 e 0.2.1 entregaram
O projeto ganhou um carro de fórmula próprio, gerado por script dentro dos limites do regulamento técnico de 2026 da FIA, nos dois modos da aerodinâmica ativa. A CFD do carro inteiro roda no OpenFOAM numa máquina de 64 núcleos da AWS, criada pelo Terraform só para a execução e destruída logo depois, com o custo estimado mostrado antes de subir. O pós-processamento só aceita o resultado com a convergência provada por médias de lotes, registra cada execução no MLflow e exporta a cena que o site mostra em 3D, com pressão, linhas do escoamento, esteira e as setas de carga e arrasto.

A 0.2.1 trocou os critérios de convergência depois da primeira execução real, quando a investigação mostrou que o resíduo do solver para num platô que nenhuma correção legítima remove. Três critérios ficaram reprovados e estão no roadmap para uma correção futura da CFD.

## O que dá para mostrar agora
| Mídia | Arquivo | O que mostra |
|---|---|---|
| Print | `docs/midia/track-map-pt-BR-dark-desktop.png` e `docs/midia/track-map-pt-BR-dark-phone.png` | Mapa de Interlagos com setores, painel da volta e tabela, no desktop e no celular emulado |
| Print | `docs/midia/track-times-pt-BR-light-desktop.png` | Classificação dos oito carros, com setores e pneus |
| Print | `docs/midia/track-data-pt-BR-dark-desktop.png` | Velocidade, diferença de tempo, acelerador, freio e marcha de duas voltas reais |
| Print | `docs/midia/aero-pt-BR-dark-desktop.png` e `docs/midia/aero-en-dark-desktop.png` | O carro no modo de curva, com pressão, escoamento, esteira e setas das forças |
| Print | `docs/midia/aero-*-light-*.png` | O mesmo no tema claro |
| Print | `docs/midia/aero-*-phone.png` | A cena no celular, emulado no Chrome |
| Print | `docs/midia/keyboard-focus-mode.png` e `docs/midia/keyboard-focus-speed.png` | Troca de modo e de velocidade pelo teclado |

Os prints `track-*.png` mostram dado real e seguem a licença das fontes, não a MIT: OpenF1 (CC BY-NC-SA 4.0), racetrack-database (LGPL-3.0) e OpenStreetMap (ODbL 1.0). Quem publicar mantém os créditos visíveis e o uso não comercial.

## Números medidos
| Medida | Valor | Onde foi medido |
|---|---|---|
| Volta real de referência | 70,763 s, a mais rápida em pista seca do evento | Changelog da spec 0.3.0, CA-06 |
| Alinhamento da telemetria com a pista | 2,58 m na mediana e 6,58 m no percentil 95 | Changelog da spec 0.3.0, CA-07 |
| Distância pela velocidade contra a linha calculada | 4232,9 m contra 4233,1 m | Changelog da spec 0.3.0, CA-08 |
| Diferença entre voltas nas divisas de setor, contra o tempo oficial | Erro máximo de 0,083 s | Changelog da spec 0.3.0, CA-24 |
| Maior salto da diferença de tempo entre pontos vizinhos | De 0,29 s pela posição para 0,055 s pela velocidade medida | `docs/relatorio-0.3.0-sim-voltas.md` |
| Atrito pedido do pneu nos trechos com pico acima de 220 km/h | 2,46 a 4,46 com o carro do projeto, 0,97 a 2,23 com a carga de referência. Estimativa pelo lado de cima | Changelog da spec 0.3.0, CA-10 |
| Página da pista, quadros por segundo com a volta rodando | 240 em 390 px, e 187 a 232 com a CPU 6 vezes mais lenta. Navegador sem tela numa máquina forte, não é medida de aparelho | `docs/relatorio-0.3.0-web.md` |
| Cd e Cl no modo de curva, malha `fine` | 0,741 e -0,287, com `2u` de 0,0012 e 0,0067 | Relatório do pós-processamento, changelog da spec 0.2.1 |
| Cd e Cl no modo de reta, malha `standard` | 0,703 e -0,163, com `2u` de 0,0014 e 0,0024 | Relatório do pós-processamento, changelog da spec 0.2.1 |
| Carga do modo de reta em relação ao de curva, mesma malha | Cerca de metade | Changelog da spec 0.2.1, CA-10 |
| Carga comparada a um carro de fórmula real | Cerca de 11 vezes menor em CL·A | `README.md`, com Katz (2006) |
| Malha da CFD | 3,76 milhões de células na `standard` e 5,89 milhões na `fine` | `checkMesh`, changelog da spec 0.2.0 |
| Custo das três execuções oficiais na AWS | US$ 12,05 antes dos créditos | Cost Explorer, changelog da spec 0.2.0 |
| Tamanho da cena publicada | 6,1 MB, contra o teto de 10 MB | Changelog da spec 0.2.0, CA-14 |
| Quadros por segundo da cena | 59,7 a 59,8, e primeiro quadro em 2,20 s de mediana a 50 Mbit/s | `docs/relatorio-0.2.0-web.md`, CA-13 |
| Testes | 922: 487 no `sim/`, 43 no `cfd/`, 47 no `infra/` e 345 no `web/`, mais 5 do `terraform test`. No CI, 14 dos 345 são pulados, porque leem o dado real que não está no git | CI da `main` no commit `544d8de` e verificação da spec 0.3.0 |

## Stack atual
- **Simulação:** Python 3.14, uv, Pydantic e pydantic-settings, structlog, Typer e MLflow 3.18 com SQLite local.
- **Dados reais:** OpenF1 e racetrack-database, baixados só com a biblioteca padrão do Python, e NumPy e SciPy para a pista e o alinhamento das voltas.
- **Geometria:** build123d, com STL e glb escritos pelo próprio projeto para o hash não mudar.
- **CFD:** OpenFOAM v2606, com snappyHexMesh e simpleFoam com k-omega SST, num contêiner próprio.
- **Nuvem:** AWS EC2 c7a.16xlarge, spot ou sob demanda, e S3, tudo em Terraform com estado remoto e orçamento, e a linha de comando `nd_cloud`.
- **Qualidade em Python:** ruff, pyright em modo strict, pytest e import-linter para as regras de dependência entre contextos.
- **Web:** Node.js 26, Next.js 16 exportado como site estático, React 19, TypeScript 6 em modo strict, next-intl, three.js com React Three Fiber e Ajv para validar os arquivos contra os contratos. Na página da pista, SVG, Recharts, Radix, Lucide e a fonte Saira.
- **Qualidade em TypeScript:** ESLint 10, Prettier e Vitest.
- **Ambiente:** Docker Compose com imagens fixadas por digest e usuário não root.
- **CI:** GitHub Actions com CodeQL, gitleaks, Trivy, OpenSSF Scorecard e Renovate, agora também sobre `cfd/` e `infra/`, com `terraform test`.
- **Comunidade:** `SECURITY.md` com relato privado de vulnerabilidade, `CONTRIBUTING.md`, Contributor Covenant 3.0 e formulários de issue.

**Removido ou substituído:** FastF1, previsto como fonte da telemetria e trocado pelo OpenF1 antes de entrar no código, porque passou a exigir assinatura F1TV (ADR 0012). O teste dele está previsto para março de 2027.

## Partes mais difíceis
- **Diferença de tempo que saltava.** Calculada pela posição, a diferença entre duas voltas reais pulava até 0,29 s em 10 m. Calculada pela velocidade medida, com o instante de partida corrigido, o maior passo caiu para 0,055 s, e o erro nas divisas de setor ficou em até 0,083 s. Prender a volta aos tempos de setor também foi testado e descartado, porque piorou o erro fora do ajuste. Arquivos: `sim/src/neural_delta/telemetry/` e `docs/relatorio-0.3.0-sim-voltas.md`.
- **Posição pública que não é o traçado.** A posição é uma linha fixa, igual para todos os pilotos. O projeto usa a posição só para alinhar a volta e achar a distância, e diz isso na página. Arquivos: `docs/adr/0012-fonte-da-telemetria.md` e `sim/src/neural_delta/telemetry/alignment.py`.
- **Dado de terceiro que nunca entra no repositório.** Cada arquivo baixado tem hash, fonte e licença no manifesto, arquivo alterado é recusado e um teste falha se algo de `data/` ou `web/public/track/` for rastreado pelo git. Arquivos: `docs/contratos/data-manifest.schema.json` e `sim/tests/`.
- **Convergência de um solver que não converge do jeito clássico.** O resíduo do simpleFoam parou num platô e o Cl oscilava. Em vez de esconder isso, a média das iterações passou a ter incerteza calculada por médias de lotes e um teste de estacionariedade, e o resultado reprovado ficou registrado como está. Arquivos: `sim/src/neural_delta/cfd_results/` e `cfd/diagnostics/`.
- **Nuvem que só existe durante a execução.** O `up` mostra preço, duração, custo e teto antes de criar qualquer coisa, a máquina se desliga sozinha no teto e o `leftovers` confere que nada ficou depois do `destroy`. Arquivos: `infra/nd_cloud/` e `docs/operacao/cfd-na-aws.md`.
- **Resultado antigo nunca é reaproveitado por engano.** Resultado e checkpoint levam o hash da configuração do caso, e o executor ignora os de outra configuração. Arquivos: `cfd/nd_cfd/` e `cfd/tests/test_configuration.py`.
- **Carro dentro do regulamento, verificado por teste.** Cada limite geométrico da tabela da ADR 0007 tem teste, e a malha só é aceita com `surfaceCheck` e `checkMesh` limpos. Arquivos: `sim/tests/geometry/test_regulation_limits.py` e `docs/adr/0007-geometria-do-carro.md`.
- **Proveniência da cena.** A cena publica o hash de cada arquivo e a execução do MLflow que a gerou, e o site recusa um carro cujo hash não bate. Arquivos: `docs/contratos/aero-scene.schema.json` e `web/src/aero/data/`.

## Para o currículo e o LinkedIn
- **Competências do LinkedIn,** com os nomes como existem lá, a mais forte primeiro: Python, Dinâmica dos fluidos computacional (CFD), OpenFOAM, Amazon Web Services (AWS), Terraform, MLOps, Three.js, TypeScript, Next.js, GitHub Actions
- **Frases de currículo,** verbo de ação mais tecnologia mais resultado comprovado:
  1. Simulei em OpenFOAM a aerodinâmica de um carro de fórmula próprio, gerado em Python dentro do regulamento de 2026, com malhas de até 5,9 milhões de células numa máquina AWS de 64 núcleos.
  2. Automatizei a nuvem efêmera em Terraform com estimativa de custo antes de subir e conferência de sobras depois de derrubar, e as três execuções oficiais custaram US$ 12.
  3. Implementei critérios de convergência por médias de lotes que reportam cada coeficiente com incerteza e recusam resultado não estacionário.
  4. Construí em React Three Fiber a cena 3D do escoamento, com a cena validada contra contrato JSON Schema e o hash de cada arquivo conferido no navegador.
  5. Alinhei telemetria pública de 2026 à pista de Interlagos com NumPy e SciPy, e calculei a diferença entre oito voltas reais com erro de até 0,083 s nas divisas de setor.
  6. Construí em React e SVG a página que compara as voltas, sem violação na auditoria automática WCAG 2.2 AA em 30 combinações de vista, tema, aparelho e idioma.

## Divulgação
Além do post grande de cada marco, saem mini posts de tecnologia ao longo das specs, sobre código, fluxo, integração e defeitos encontrados. Eles não aparecem na tabela.

| Spec | Classificação | Post | Data | Link |
|---|---|---|---|---|
| v0.1.0 | Interno | Sem post | 2026-12-08 | |
| v0.1.1 | Interno | Sem post | 2026-12-08 | |
| v0.2.0 | Post | A gravar, com a v0.2.1 | | |
| v0.2.1 | Agrupa | Junto com a v0.2.0 | | |
| v0.3.0 | Agrupa | Sem post próprio. Sai no post da v0.5.0, junto com a v0.4.0 | | |
