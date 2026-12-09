# Relatório, sim, spec 0.2.0

Status: parcial. Geometria 1.0.2 e modelo de forças feitos. Pós-processamento, exportação da cena e contratos de arquitetura por fazer. Ver "Estado atual".
Branch: `feature/simulacao-aerodinamica-sim`

## Estado atual

Verificação em `sim/` no commit `aa3709d`: `uv run ruff check .`, `uv run ruff format --check .` e `uv run pyright` limpos e `uv run pytest tests/geometry` com `56 passed`. A suíte inteira e o `docker build` do estado final ficam para o fechamento.

### Commits
| Commit | Conteúdo |
|---|---|
| `8cef3e5` | Gerador de geometria, CA-01 e CA-02 |
| `829c764` | Cordas, incidências e envergaduras das asas como constantes em `design.py` |
| `a5c7ebd` | `AeroForceModel` por TDD, CA-11 |
| `f176215` | `self_intersections` em `geometry/mesh.py`, com testes sintéticos |
| `560c12d` | Tira a seção central repetida das asas (`_full_span`) e sobe a versão para 1.0.1 |
| `c046a40` | Teste que aplica `self_intersections` a cada região dos dois STL |
| `e9d45ce` | Fim afilado, de 80 mm, na cerca do assoalho |
| `c3014d2` | Funde os vértices do STL a menos de 10 µm um do outro, com `geometry/proximity.py` |
| `bc922d2` | Sobe a versão para 1.0.2 |
| `aa3709d` | Nome do teste da cadeia de vértices diz que triângulos repetidos são permitidos |

### CA-03 e as versões 1.0.1 e 1.0.2

Resultado do `surfaceCheck -checkSelfIntersection` na imagem local `neural-delta-cfd` (OpenFOAM v2606) sobre os arquivos gerados no contêiner da `sim`. A linha "Found N nearby points" e a linha de auto-interseção são lidas do log de cada execução.

| Versão | Modo | Pontos de auto-interseção | Pontos próximos | Fechada, sem triângulo ilegal |
|---|---|---|---|---|
| 1.0.0 (Windows) | CORNER_MODE | 3 | não lido | sim |
| 1.0.0 (Windows) | STRAIGHT_MODE | 4 | 16 | sim |
| 1.0.1 (contêiner) | CORNER_MODE | 1, em (3,53; -0,213571; 0,144715) | 0 | sim |
| 1.0.1 (contêiner) | STRAIGHT_MODE | 1, no mesmo ponto | 16 | sim |
| 1.0.2 (contêiner) | CORNER_MODE | 0 | 0 | sim |
| 1.0.2 (contêiner) | STRAIGHT_MODE | 0 | 0 | sim |

Erro registrado: ao enviar os hashes da 1.0.1, a `sim` afirmou que os 16 pontos próximos do flap traseiro tinham sumido. Isso não tinha sido verificado. Os `grep` sobre o log do `surfaceCheck` só procuravam auto-interseção, "illegal" e "closed", e a linha "Found N nearby points" nunca foi lida. A `cfd` rodou o `surfaceCheck` sobre o `STRAIGHT_MODE.stl` oficial da 1.0.1 (`fdf07515...`) e viu os 16 pontos. A `sim` leu depois o log local do mesmo arquivo e confirmou: 0 no CORNER_MODE e 16 no STRAIGHT_MODE.

#### O que causava cada coisa
- **Pontos nas quinas das asas e 16 pontos do flap traseiro na 1.0.0.** Hipótese de que a seção central repetida de `_full_span` (três seções iguais em y = -s, 0 e s) virava duas faces planas seguidas com arestas colineares. Ao tirar a seção central, os pontos das quinas das asas sumiram na 1.0.1 e passou de 3 e 4 pontos para 1 em cada modo. Os 16 pontos próximos não sumiram, ao contrário do que foi dito.
- **Os 16 pontos próximos, só no STRAIGHT_MODE.** Não são geometria. O B-rep do corpo não tem aresta menor que 0,14 mm (as menores são bordos de fuga) e os elementos da asa traseira não têm aresta menor que 0,05 mm. São colunas de vértices a 3 a 5 µm uns dos outros, dentro de faces do flap girado, em y = -0,2110, 0,2805 e -0,4025 e x perto de 3,82, vindas da triangulação do OpenCascade. O `surfaceCheck` barra vértices a menos de 1e-6 da caixa envolvente, cerca de 5,3 µm.
- **Primeira tentativa, descartada.** Arredondar o STL a 10 µm. O `self_intersections` do projeto achou 15 pontos de cruzamento no corpo depois do arredondamento, porque o arredondamento de todos os vértices cria cruzamentos reais entre triângulos quase coplanares. Não foi para o código.
- **Correção adotada.** `merge_close_vertices` em `geometry/mesh.py` junta os vértices a menos de `CLOSE_VERTEX_DISTANCE`, 10 µm, em `geometry/export.py`. Cada grupo fica no primeiro vértice, todos os outros vértices ficam exatamente onde estavam, e os triângulos que colapsam são descartados. Vale para o STL. O glb não muda. O fechamento do STL continua checado e a exportação falha se um sólido ficar aberto.
- **O ponto de (3,53; -0,213571; 0,144715).** Ficava no fim da cerca do assoalho, no fundo plano, num leque de triângulos coplanares. Na 1.0.2 sumiu nos dois modos. **A cerca com fim afilado e a fusão de vértices entraram juntas na 1.0.2, então não dá para dizer qual das duas tirou o ponto.** O ponto que sobrava na 1.0.1 também não foi provado como falso positivo do `surfaceCheck`, só indicado, e a evidência abaixo vale para os dois.

#### Verificador exato
Para não depender só do `surfaceCheck`, e porque mover um vértice, mesmo por menos de 10 µm, pode criar um cruzamento que o teste de fechamento não pega, os STL passaram por um verificador próprio, que não está no repositório. Fica em `sim/data/scratch/`, pasta fora do git.

- Coordenadas do STL em micrômetros inteiros (o STL tem 6 casas em metros) e aritmética exata, com inteiros e frações do Python, sem tolerância.
- Cada par de triângulos com caixas envolventes sobrepostas, achados por uma grade de 20 mm, é testado com as arestas de cada um contra o outro, fechado. É problema qualquer interseção além de um vértice ou aresta compartilhados, inclusive sobreposição coplanar e vértice no interior do outro triângulo.
- Oito casos sintéticos, todos certos: aresta compartilhada coplanar com lados opostos (legítima), sobreposição coplanar do mesmo lado (acusa), dobra de 90 graus em aresta compartilhada (legítima), só um vértice em comum (legítima), triângulo que perfura outro (acusa), coplanares separados (legítima), vértice no interior de outro triângulo (acusa) e contenção coplanar (acusa).

| Arquivos | Modo | Triângulos | Pares candidatos | Pares com interseção além de vértice ou aresta compartilhados |
|---|---|---|---|---|
| 1.0.1, contêiner | CORNER_MODE | 98.232 | 955.875 | 0 |
| 1.0.1, contêiner | STRAIGHT_MODE | 103.884 | 1.066.265 | 0 |
| 1.0.2, contêiner | CORNER_MODE | 98.232 | 956.052 | 0 |
| 1.0.2, contêiner | STRAIGHT_MODE | 103.636 | 1.058.230 | 0 |

Os números da 1.0.1 vêm dos STL gerados na iteração anterior pela mesma imagem, e o `surfaceCheck` dá o mesmo ponto nos arquivos oficiais. Os da 1.0.2 foram calculados nos arquivos oficiais. O `self_intersections` do projeto, aplicado a cada região dos dois STL no teste `test_no_triangle_of_the_stl_crosses_another_triangle_of_its_region`, também acha 0. Esse teste não cobre sobreposição coplanar, e o verificador exato cobre.

Ainda sobre a redução do STL por bissecção na 1.0.1: mantendo os triângulos extremos, ela não convergiu para um conjunto local. Sobraram 30 triângulos, entre eles um grupo de triângulos de 3 mm a cerca de 10 cm do ponto, e o recorte produziu um segundo ponto que não existe no STL inteiro. Isso indica dependência da estrutura de busca do `surfaceCheck`.

### Geometria oficial 1.0.2

Gerada no contêiner da `sim`, em `sim/data/container/geometry/1.0.2/`, pasta fora do git. A pasta `1.0.1` fica ao lado, sem alteração, porque a `cfd` a usa. Imagem `neural-delta-sim` com id `sha256:ad328810aeb3e21d566743f5e09e8a77a8e2739eb8006538f6e35524e5e40665`, de `docker build -t neural-delta-sim sim`, com base `python:3.14.10-slim-trixie@sha256:f57c4c23b985d95deea5bc5249e2f9c8a512b4cc9d5d3fd31900cbd2f5f0a604` e `uv` de `ghcr.io/astral-sh/uv:0.13.13@sha256:b22461f453ec935bce4a4c3f81f6a0b108868936a28d19ba268187a561bb27af`. Comando, a partir da raiz do repositório no Git Bash:

```
MSYS_NO_PATHCONV=1 docker run --rm -e ND_DATA_DIR=/data -e ND_MLFLOW_TRACKING_URI=sqlite:////data/mlflow.db \
  -v "$(cygpath -w "$PWD/sim/data/container"):/data" neural-delta-sim neural-delta geometry build
```

| Arquivo | SHA-256 |
|---|---|
| `CORNER_MODE.stl` | `6e9c7fbe780f830e38fc4c05ee4fc66903399014a2b09b2b5ed937e939b79911` |
| `STRAIGHT_MODE.stl` | `fd1c3df3e0dc2eccb35f9a65ae978b4d6dca110c71fe189cdc21058cfb8194f3` |
| `CORNER_MODE.glb` | `14e4e441fb8bcdbda35067c9d3a2380bacec3469db6c479b0f05dd2e847e1bce` |
| `STRAIGHT_MODE.glb` | `9856e2a1bd173df7782a1618752f0aceda2f83f308fbcfcaf75fb59855e6a014` |
| `geometry.json` | `0d0946bfbc2d7a6ff02be2d36aa57d09fa43ae6b3decb4c236a052f0a19a135b` |

Área de referência 1,365188 m², a mesma da 1.0.0. Por decisão da orquestradora, o `geometry.json` não grava sistema nem versão do OCP, e o rastreio da geração fica nesta seção. Para 1.0.1, os hashes enviados foram `06e67d41...` (CORNER_MODE.stl), `fdf07515...` (STRAIGHT_MODE.stl), `8289aace...` (CORNER_MODE.glb), `8dac08c5...` (STRAIGHT_MODE.glb) e `894ac752...` (geometry.json).

### Falta do handoff
Pós-processamento (`cfd_results` e `aero postprocess`), exportação da cena, contratos de arquitetura, `jsonschema` em dev, pacotes novos em `TRACKED_PACKAGES`, `docker build` no estado final e fechamento deste relatório.

Formato da saída da cfd: `git show c60c86c:cfd/OUTPUT.md`, com exemplo em `c60c86c:cfd/sample-output/<MODO>/result.tar.gz`. Não se faz merge da branch da `cfd`. Regra aceita para a semente: `seed` igual a `none` só em execução de CFD, com teste garantindo semente inteira nos outros tipos.

## Geometria, commit `8cef3e5`

### O que foi feito
| Arquivo | Conteúdo |
|---|---|
| `geometry/regulation.py` | Limites da Section C Issue 21 como constantes |
| `geometry/design.py` | Interpretação do projeto, separada do regulamento, e `GEOMETRY_VERSION = "1.0.0"` |
| `geometry/volumes.py` | Volumes do Apêndice C2 construídos pelas coordenadas do texto |
| `geometry/wings.py`, `floor.py`, `bodywork.py`, `wheels.py`, `car.py` | Montagem do carro nos dois modos |
| `geometry/mesh.py` | Triangulação, solda de vértices, fechamento, normais e área frontal |
| `geometry/export.py`, `gltf.py` | STL ASCII, glb e `geometry.json` |
| `aero/mode.py` | `AeroMode` e o tempo máximo de troca de modo |
| `platform/regulation.py` | `REGULATION_EDITION`, para a geometria e o MLflow usarem a mesma constante |
| `cli/app.py` | Comando `neural-delta geometry build` |

### Arquivos gerados
Gerados do commit `8cef3e5` no Windows, em `G:\Dev\Projetos\neural-delta-sim\sim\data\geometry\1.0.0\`, pasta fora do git.

| Arquivo | SHA-256 |
|---|---|
| `CORNER_MODE.stl` | `bcd6c7844a77975dcbe6ae6be4b168ab92f64e22f3697e105d125b5770645509` |
| `STRAIGHT_MODE.stl` | `96cdeaae89a21077048f0762780b284056159aa0ee65a0b9b68a8c6431e7a7f8` |
| `CORNER_MODE.glb` | `818b2cd474517227bfd36a6ba76c2d0dce0327ef9613c00a74d9f6f8d143184f` |
| `STRAIGHT_MODE.glb` | `3ea381c56cb54cc7e62f97aa7b23917d2f7c2a778ab82ac391647b64f93bdf4b` |
| `geometry.json` | `85d5c5328f753522911d713bee3d7c9de6333b42656ccb6de37ea6ca2d37b070` |

- Área de referência: 1,365188 m², frontal do modo de curva, carro inteiro, com o que fica abaixo do chão descontado.
- Referencial: X igual a zero no eixo dianteiro, Y igual a zero no plano de simetria, Z igual a zero no plano de referência, em metros.
- Chão em z = -0,040 m.

| Roda | `radius` (m) | `center_z` (m) | `center_z - ground_height` (m) |
|---|---|---|---|
| Dianteiras | 0,3525 | 0,3025 | 0,3425 |
| Traseiras | 0,3550 | 0,3050 | 0,3450 |

O raio de rolamento é `radius - 0,010`, e não `radius - 0,005`. O pneu é cortado reto 5 mm abaixo do chão e o centro desce 10 mm. Com 5 mm de descida, o corte teria tamanho zero. A orquestradora aceitou.

### Critérios
`uv run pytest tests/geometry -v`: `40 passed in 235.23s`.

| Id | Resultado |
|---|---|
| CA-01 | Passa, nos dois modos, para as linhas geométricas da tabela da ADR 0007. C4.1 e C4.2 não se aplicam à geometria (decisão D1), até a física do carro na 0.4.0 |
| CA-02 | Passa por plataforma. Ver a limitação abaixo |
| CA-03 | Parte da `sim` passa: sólidos válidos e STL fechado, cada aresta em exatamente dois triângulos e em sentidos opostos. **Reprovado** no `surfaceCheck` da `cfd`, ver "Estado na pausa" |

Testes por linha da tabela, cada um nos dois modos:

| Linha | Teste em `tests/geometry/test_regulation_limits.py` |
|---|---|
| C2.1 coordenadas | `test_c2_1_x_runs_rearwards_y_to_the_right_and_z_upwards` |
| C2.3 largura | `test_c2_3_no_part_but_the_wheels_is_further_than_950_mm_from_the_symmetry_plane` |
| C2.3 altura do fundo | `test_c2_3_no_part_lies_below_the_floor_reference_volumes` |
| C2.3 entre-eixos | `test_c2_3_wheelbase_is_at_most_3400_mm` |
| C2.3 eixo dianteiro | `test_c2_3_front_axle_is_between_0_and_150_mm_behind_the_survival_cell_front` |
| C2.3 cockpit | `test_c2_3_cockpit_rear_is_between_1830_and_2030_mm_behind_the_survival_cell_front` |
| C3.10 asa dianteira | `test_c3_10_front_wing_profiles_lie_within_rv_fw_profiles` |
| C3.11 asa traseira | `test_c3_11_rear_wing_profiles_lie_within_rv_rw_profiles` |
| C3.5 assoalho | `test_c3_5_floor_lies_within_the_floor_reference_volumes` |
| C3.10.10 e C3.11.6 aerodinâmica ativa | `test_c3_10_10_and_c3_11_6_straight_mode_only_reduces_flap_incidence` |
| C10.7 aro | `test_c10_7_wheel_rims_have_the_overall_width_and_lip_diameter` |

### CA-02 e o hash entre plataformas
Nada variável entra nos arquivos: sem data, números com formato fixo, chaves do JSON ordenadas e triangulação sem paralelismo. Dois processos no Windows geram arquivos idênticos, e dois contêineres Linux também.

Entre Windows e Linux os arquivos diferem. O OpenCascade triangula de forma diferente nas duas plataformas: o corpo tem 92 triângulos a mais no Linux. A área de referência é a mesma, 1,365188 m².

| Arquivo no Linux (imagem `neural-delta-sim`) | SHA-256 |
|---|---|
| `CORNER_MODE.stl` | `8a673a63c8b1503635b01f0bd137b6b187b7f639cccfb564a3d431fdba3ba553` |
| `STRAIGHT_MODE.stl` | `caf4f103f88bb6ea70b06beb326273b110933647ac75602ce336102646b889f2` |

Consequência: a geometria usada na CFD e a usada na cena precisam vir da mesma pasta. Ninguém deve regenerar e esperar o mesmo hash em outra plataforma.

### O que não é verificado
- Volumes que só existem em CAD da FIA (Apêndice C2, item 2.1), como `RV-PU-ICE`, `RV-DIFF`, `RV-F-RIM-MIN`, `RV-R-RIM-MIN`, `RV-HALO`, `RV-COCKPIT-*` e `RV-FLOOR-WINGLET`. Com isso, o C3.5.2 (b), que manda o assoalho cobrir `RV-PU-ICE` e `RV-DIFF`, não é conferido.
- Bico, laterais, cobertura do motor, cauda, placas das asas e pilares não são testados contra volumes. A tabela da ADR 0007 não os lista. O README não deve dizer que o carro inteiro cabe em todos os volumes.
- Raios de curvatura, regras de visibilidade e superfícies `RS-*` dos artigos C3.
- Diâmetro do aro (462,5 mm) e largura de montagem do pneu (315 e 401,3 mm). A roda é um sólido fechado (simplificação da ADR 0007) e essas medidas ficam internas.
- Não há prancha, entradas de arrefecimento, retrovisores nem antenas.

### Aproximações na construção dos volumes
- O raio de aresta R200 do item 4.4 de `RV-FLOOR-BODY` não é aplicado. Ele tiraria menos de 0,2 mm num canto onde o assoalho fica 2 mm acima.

### Interpretações do projeto
- Perfil das asas: NACA de quatro dígitos invertido, 10% de espessura, 6% de arqueamento a 40% da corda.
- Troca de modo no `AeroForceModel`: os coeficientes variam linearmente ao longo dos 0,4 s. O regulamento limita só o tempo. Uma troca revertida no meio do caminho não é representada.
- As coordenadas do assoalho e da carroceria ficam em tabelas nos módulos `floor.py` e `bodywork.py`, separadas das constantes do regulamento, e não em `design.py`.
- Modo de reta: os flaps dianteiros giram 12° sobre o eixo que passa pelos bordos de ataque, e o flap traseiro gira 15° sobre um eixo paralelo a Y.
- Asa traseira com dois elementos, dentro de `RV-RW-PROFILES` nos dois modos, mais estrito que o C3.11.6 (g) (ii).
- Altura de rodagem: plano de referência 40 mm acima do chão, sem inclinação.
- Pneus: largura e diâmetro derivados, linhas abaixo.

## Dependências

| Pacote | Versão | Documentação consultada |
|---|---|---|
| `build123d` | 0.14.0 | Context7 `/gumyr/build123d` e o código instalado da 0.14.0 |
| `cadquery-ocp-novtk` | 8.0.1.1.0 | Transitiva do build123d |
| `numpy` | 2.5.5 | Context7 `/numpy/numpy`, que serve a 2.5.4. Consultado depois do primeiro uso, para conferir o `np.unique` |
| `pygltflib` | 1.16.5 | Context7 `/gitlab_dodgyville/pygltflib` |
| `scipy` | 1.18.1 | Context7 `/scipy/scipy` na sessão anterior. Em `geometry/proximity.py` usa `cKDTree.query_pairs`, `cKDTree.query`, `coo_matrix` e `csgraph.connected_components`. O Context7 estava fora do ar nesta sessão, e esses usos foram conferidos nas assinaturas e docstrings da 1.18.1 instalada (`inspect.signature` e `__doc__`) e por testes |
| `build123d[stubs]` (dev) | 0.14.0 | Extra oficial, traz `cadquery-ocp-stubs` 8.0.1.1.0 |

Transitivas novas no lock incluem `cadquery-ocp-proxy`, `lib3mf`, `ocp-gordon` e `ocpsvg`.

## Imagem Docker
O `docker build -t neural-delta-sim sim` passou no commit `8cef3e5`. A imagem final ganhou `libgl1` e `libx11-6`, instalados com `--no-install-recommends`: o `ldd` sobre o OCP mostrou `libGL.so.1` e `libX11.so.6` ausentes na `slim`, e sem eles `import build123d` falha.

## Supressões do pyright
Em `geometry/proximity.py`, porque o `scipy` não distribui stubs: `reportMissingTypeStubs` nos dois imports, e os módulos `spatial`, `sparse` e `csgraph` ficam em constantes anotadas como `Any` (`UNTYPED_SPATIAL`, `UNTYPED_SPARSE` e `UNTYPED_CSGRAPH`), de modo que o retorno de cada função do módulo é convertido por `np.asarray` com tipo explícito e nenhum valor sem tipo sai dele. Uma instalação de `scipy-stubs` seria dependência nova e não foi pedida.

Todas as outras em `geometry/gltf.py`, porque o `pygltflib` não distribui stubs: `reportMissingTypeStubs` no import, `reportUnknownMemberType` em `set_binary_blob` e em `load_from_bytes`, e `reportUnknownArgumentType` no `save_to_bytes`.

## Desvios
- **Uso do `scipy` além do vizinho mais próximo, aceito pela orquestradora.** O handoff permite o `scipy` só para o vizinho mais próximo. A fusão de vértices do CA-03 usa `cKDTree.query_pairs` e `scipy.sparse.csgraph.connected_components` para achar os grupos de vértices próximos, isolado em `geometry/proximity.py`. Não se troca por union-find feito à mão e não se adiciona `scipy-stubs`.
- **Context7 fora do ar** durante a 1.0.1 e a 1.0.2: ver a linha do `scipy` na tabela de dependências.
- **E1, aceito pela orquestradora.** STL e glb são escritos pelo projeto a partir da triangulação do build123d, sem `export_stl` e `export_gltf`. Motivo: um bloco `solid` nomeado por região, hash estável e o atributo `_PRESSURE_COEFFICIENT`.
- A triangulação chama `BRepMesh_IncrementalMesh` do OCP direto, com deflexão absoluta de 1,5 mm e sem paralelismo. O `mesh` do build123d usa deflexão relativa.

## Linhas para `docs/referencias.md`
| O que é | Onde foi usado | Link | Licença | Consulta |
|---|---|---|---|---|
| FIA 2026 F1 Regulations, Section C, Issue 21, artigos C2.1, C2.3, C3.5, C3.10, C3.11, C4.1, C4.2, C10.7, C10.10 e Apêndice C2 | `geometry/regulation.py` e `volumes.py` | https://www.fia.com/regulation/category/110 | Documento da FIA, não redistribuído | 2026-12-08 |
| build123d 0.14.0 | `geometry` | https://build123d.readthedocs.io | Apache-2.0 | 2026-12-08 |
| NumPy 2.5.5 | `geometry` | https://numpy.org/doc/stable/ | BSD-3-Clause | 2026-12-09 |
| pygltflib 1.16.5 | `geometry/gltf.py` | https://gitlab.com/dodgyville/pygltflib | MIT | 2026-12-08 |
| Especificação glTF 2.0 | `geometry/gltf.py` | https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html | Khronos | 2026-12-08 |
| Ordenadas dos aerofólios NACA de quatro dígitos, Ladson e outros, NASA TM-4741, 1996 | `geometry/wings.py` | https://ntrs.nasa.gov/citations/19970008124 | Obra do governo dos EUA | 2026-12-09 |
| Reduções dos pneus de 2026: 25 e 30 mm na largura, 15 e 10 mm no diâmetro | `geometry/design.py` | https://press.pirelli.com/pirelli-reveals-2026-f1-tyres-a-fresh-logo-design-and-new-compounds/ e https://www.formula1.com/en/latest/article/the-beginners-guide-to-formula-1-tyres.61SvF0Kfg29UR2SPhakDqd | Citação de fato | 2026-12-08 |
| Diâmetro anterior de 720 mm | `geometry/design.py` | https://www.autosport.com/f1/news/smaller-f1-tyres-similar-grip-pirellis-2026-challenge/10623937/ | Citação de fato | 2026-12-09 |
| Larguras anteriores de 305 e 405 mm | `geometry/design.py` | https://www.silverstone.co.uk/index.php/news/five-biggest-changes-coming-f1-2026-regulations | Citação de fato | 2026-12-09 |

| Interseção raio e triângulo de Möller e Trumbore, Journal of Graphics Tools, 1997 | `geometry/mesh.py` | https://doi.org/10.1080/10867651.1997.10487468 | Artigo, só o algoritmo | Link não aberto, conferir no fechamento |

Falta a linha da equação de arrasto e pressão dinâmica usada em `aero/force_model.py`.

Contas dos pneus: diâmetro 720 - 15 = 705 mm na frente e 720 - 10 = 710 mm atrás. Largura 305 - 25 = 280 mm na frente e 405 - 30 = 375 mm atrás. **Derivado, sem documento primário com o valor final.** A página do Silverstone foi lida pelo resumo da busca, sem abrir o conteúdo.
