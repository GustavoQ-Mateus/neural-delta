# Relatório, sim, spec 0.2.0

Status: parcial, em pausa. Geometria e modelo de forças feitos. CA-03 reprovado e em análise. Ver "Estado na pausa".
Branch: `feature/simulacao-aerodinamica-sim`

## Estado na pausa

Pausa pedida pelo autor. Último commit de código: `f176215`. Verificação nesse commit, em `sim/`: `uv run ruff check .`, `uv run ruff format --check .` e `uv run pyright` limpos, e `uv run pytest` com `130 passed`.

### Feito
| Commit | Conteúdo |
|---|---|
| `8cef3e5` | Gerador de geometria e CA-01 e CA-02 |
| `829c764` | Cordas, incidências e envergaduras das asas como constantes em `design.py`, com os cinco arquivos idênticos no Windows antes e depois |
| `a5c7ebd` | `AeroForceModel` por TDD, CA-11 |
| `f176215` | `self_intersections` em `geometry/mesh.py`, com testes sintéticos. Ainda não é aplicado ao carro |

### CA-03, reprovado pela `cfd`, em análise
Reproduzi o resultado com `surfaceCheck -checkSelfIntersection` da imagem local `neural-delta-cfd`, sobre cópias dos STL do Windows: 3 pontos no `CORNER_MODE` e 4 no `STRAIGHT_MODE`, os mesmos informados.

| Local (m) | O que foi descoberto |
|---|---|
| (-1,21987, 0,13, 0,106148) | Reduzido a dois triângulos coplanares da mesma face plana, no trecho central da asa dianteira. Um está em y de -0,13 a 0 e o outro em y de 0 a 0,13, e eles não se tocam. Conclusão provável: falso positivo numérico do `surfaceCheck` em arestas colineares, e não peça atravessando peça |
| (-1,23368, 0,13, 0,101384) | Não reduzido. É um vértice na mesma quina em y = 0,13, sem outro triângulo a menos de 0,5 mm |
| (3,53, -0,213571, 0,144715) | Não reduzido. Fica na face plana do difusor, na aresta em x = 3,53, perto do fim de um strake |
| (3,87722, 0,15, 0,842063), só no `STRAIGHT_MODE` | Não reduzido. y = 0,15 é a quina equivalente da asa traseira |
| 16 pontos próximos, só no `STRAIGHT_MODE` | O limite é 1e-6 da caixa envolvente, cerca de 5,3 µm. São arestas de 3,5 a 5 µm no flap traseiro, perto de x = 3,82 e z = 0,854 |

Descartado:
- Cruzamento real de aresta com triângulo: `self_intersections` não acha nenhum nos dois STL, em precisão dupla nem simples. Ele não cobre sobreposição coplanar.
- Diferença de leitura do arquivo: o STL tem 6 casas e nenhum vértice é fundido na leitura.
- Os pontos mudam quando se recorta a superfície, porque a tolerância do `surfaceCheck` depende da caixa envolvente. Para reduzir um ponto, é preciso manter os seis triângulos extremos em todo recorte.

Hipótese para os pontos das quinas: `_full_span` em `wings.py` usa três seções iguais em y = -s, 0 e s (s = 130 na frente e 150 atrás). O trecho central vira duas faces planas seguidas, com arestas colineares, e é isso que confunde o `surfaceCheck`.

### Próximo passo
1. Reduzir os outros três pontos com o mesmo método, para confirmar ou derrubar a hipótese. O script está no scratchpad da sessão (`narrow_fixed.py`) e pode ter sido apagado. Método: manter os triângulos extremos, remover metades enquanto o `surfaceCheck` ainda apontar o ponto.
2. Tirar a seção central repetida em `_full_span` e rodar o `surfaceCheck` de novo. Para o ponto do difusor e os 16 pontos próximos, achar a causa antes de mudar.
3. Subir `GEOMETRY_VERSION` para `1.0.1`, aplicar `self_intersections` ao carro nos dois modos em um teste e rodar a suíte.
4. Gerar a versão oficial no contêiner e mandar os cinco hashes à orquestradora.

### Geometria oficial, ainda não gerada
Decisão da orquestradora: a geometria oficial é a gerada na imagem Docker, sem misturar com arquivo do Windows. A geração no contêiner foi interrompida quando o CA-03 reprovou. Comando previsto, a partir da raiz do repositório no Git Bash:

```
docker build -t neural-delta-sim sim
MSYS_NO_PATHCONV=1 docker run --rm -e ND_DATA_DIR=/data -e ND_MLFLOW_TRACKING_URI=sqlite:////data/mlflow.db \
  -v "$(cygpath -w "$PWD/sim/data/container"):/data" neural-delta-sim neural-delta geometry build
```

Os arquivos saem em `sim/data/container/geometry/<versão>/`. Este comando ainda não foi executado até o fim.

Pergunta pendente para a orquestradora: gravar no `geometry.json` o sistema e a versão do OCP muda só o hash desse arquivo. Não foi feito, aguardando o ok.

### Falta do handoff
Pós-processamento (`cfd_results` e `aero postprocess`), exportação da cena, contratos de arquitetura, `jsonschema` em dev, pacotes novos em `TRACKED_PACKAGES`, `docker build` no estado final e fechamento deste relatório.

Para o pós-processamento: o formato está em `git show 20acc82:cfd/OUTPUT.md`, com exemplo em `cfd/sample-output/<MODO>/result.tar.gz` no mesmo commit. O `scipy` 1.18.1 já foi consultado no Context7 (`/scipy/scipy`). Regra aceita para a semente: `seed` igual a `none` só em execução de CFD, com teste garantindo semente inteira nos outros tipos.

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
| `scipy` | 1.18.1 | Context7 `/scipy/scipy`, ainda sem uso no código |
| `build123d[stubs]` (dev) | 0.14.0 | Extra oficial, traz `cadquery-ocp-stubs` 8.0.1.1.0 |

Transitivas novas no lock incluem `cadquery-ocp-proxy`, `lib3mf`, `ocp-gordon` e `ocpsvg`.

## Imagem Docker
O `docker build -t neural-delta-sim sim` passou no commit `8cef3e5`. A imagem final ganhou `libgl1` e `libx11-6`, instalados com `--no-install-recommends`: o `ldd` sobre o OCP mostrou `libGL.so.1` e `libX11.so.6` ausentes na `slim`, e sem eles `import build123d` falha.

## Supressões do pyright
Todas em `geometry/gltf.py`, porque o `pygltflib` não distribui stubs: `reportMissingTypeStubs` no import, `reportUnknownMemberType` em `set_binary_blob` e em `load_from_bytes`, e `reportUnknownArgumentType` no `save_to_bytes`.

## Desvios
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
