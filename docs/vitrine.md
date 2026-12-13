# Vitrine, Neural Delta

Ficha de divulgação. Atualizada ao fechar cada spec, é a base dos posts no LinkedIn e das frases de currículo. Só fatos que existem no código, com o arquivo que comprova quando for afirmação técnica.

## Estado atual
- **Em uma frase:** simulador de corrida em que redes neurais vão pilotar carros com física real. Hoje tem um carro de fórmula próprio, a CFD dele na AWS e uma cena 3D do ar passando pelo carro no navegador.
- **Última spec entregue:** v0.2.1, critérios de convergência da CFD, junto com a v0.2.0, simulação aerodinâmica, 2026-12-13
- **Spec em andamento:** nenhuma
- **Situação do projeto:** ativo

## O que mudou na última spec
O projeto ganhou um carro de fórmula próprio, gerado por script dentro dos limites do regulamento técnico de 2026 da FIA, nos dois modos da aerodinâmica ativa. A CFD do carro inteiro roda no OpenFOAM numa máquina de 64 núcleos da AWS, criada pelo Terraform só para a execução e destruída logo depois, com o custo estimado mostrado antes de subir. O pós-processamento só aceita o resultado com a convergência provada por médias de lotes, registra cada execução no MLflow e exporta a cena que o site mostra em 3D, com pressão, linhas do escoamento, esteira e as setas de carga e arrasto.

A 0.2.1 trocou os critérios de convergência depois da primeira execução real, quando a investigação mostrou que o resíduo do solver para num platô que nenhuma correção legítima remove. Três critérios ficaram reprovados e estão no roadmap para uma correção futura da CFD.

## O que dá para mostrar agora
| Mídia | Arquivo | O que mostra |
|---|---|---|
| Print | `docs/midia/aero-pt-BR-dark-desktop.png` e `docs/midia/aero-en-dark-desktop.png` | O carro no modo de curva, com pressão, escoamento, esteira e setas das forças |
| Print | `docs/midia/aero-*-light-*.png` | O mesmo no tema claro |
| Print | `docs/midia/aero-*-phone.png` | A cena no celular, emulado no Chrome |
| Print | `docs/midia/keyboard-focus-mode.png` e `docs/midia/keyboard-focus-speed.png` | Troca de modo e de velocidade pelo teclado |

## Números medidos
| Medida | Valor | Onde foi medido |
|---|---|---|
| Cd e Cl no modo de curva, malha `fine` | 0,741 e -0,287, com `2u` de 0,0012 e 0,0067 | Relatório do pós-processamento, changelog da spec 0.2.1 |
| Cd e Cl no modo de reta, malha `standard` | 0,703 e -0,163, com `2u` de 0,0014 e 0,0024 | Relatório do pós-processamento, changelog da spec 0.2.1 |
| Carga do modo de reta em relação ao de curva, mesma malha | Cerca de metade | Changelog da spec 0.2.1, CA-10 |
| Carga comparada a um carro de fórmula real | Cerca de 11 vezes menor em CL·A | `README.pt-BR.md`, com Katz (2006) |
| Malha da CFD | 3,76 milhões de células na `standard` e 5,89 milhões na `fine` | `checkMesh`, changelog da spec 0.2.0 |
| Custo das três execuções oficiais na AWS | US$ 12,05 antes dos créditos | Cost Explorer, changelog da spec 0.2.0 |
| Tamanho da cena publicada | 6,1 MB, contra o teto de 10 MB | Changelog da spec 0.2.0, CA-14 |
| Quadros por segundo da cena | 59,7 a 59,8, e primeiro quadro em 2,20 s de mediana a 50 Mbit/s | `docs/relatorio-0.2.0-web.md`, CA-13 |
| Testes | 505: 311 no `sim/`, 43 no `cfd/`, 36 no `infra/` e 115 no `web/`, mais 2 do `terraform test` | Verificação do PR das specs 0.2.0 e 0.2.1 |

## Stack atual
- **Simulação:** Python 3.14, uv, Pydantic e pydantic-settings, structlog, Typer e MLflow 3.18 com SQLite local.
- **Geometria:** build123d, com STL e glb escritos pelo próprio projeto para o hash não mudar.
- **CFD:** OpenFOAM v2606, com snappyHexMesh e simpleFoam com k-omega SST, num contêiner próprio.
- **Nuvem:** AWS EC2 c7a.16xlarge, spot ou sob demanda, e S3, tudo em Terraform com estado remoto e orçamento, e a linha de comando `nd_cloud`.
- **Qualidade em Python:** ruff, pyright em modo strict, pytest e import-linter para as regras de dependência entre contextos.
- **Web:** Node.js 26, Next.js 16 exportado como site estático, React 19, TypeScript 6 em modo strict, next-intl, three.js com React Three Fiber e Ajv para validar a cena contra o contrato.
- **Qualidade em TypeScript:** ESLint 10, Prettier e Vitest.
- **Ambiente:** Docker Compose com imagens fixadas por digest e usuário não root.
- **CI:** GitHub Actions com CodeQL, gitleaks, Trivy, OpenSSF Scorecard e Renovate, agora também sobre `cfd/` e `infra/`, com `terraform test`.
- **Comunidade:** `SECURITY.md` com relato privado de vulnerabilidade, `CONTRIBUTING.md`, Contributor Covenant 3.0 e formulários de issue.

**Removido ou substituído:** nada até aqui.

## Partes mais difíceis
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

## Divulgação
| Spec | Classificação | Post | Data | Link |
|---|---|---|---|---|
| v0.1.0 | Interno | Sem post | 2026-12-08 | |
| v0.1.1 | Interno | Sem post | 2026-12-08 | |
| v0.2.0 | Post | A gravar, com a v0.2.1 | | |
| v0.2.1 | Agrupa | Junto com a v0.2.0 | | |
