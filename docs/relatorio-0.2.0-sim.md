# Relatório, sim, spec 0.2.0

Status: final da `sim`. Tudo o que a spec pede à `sim` está implementado e verificado com dados sintéticos. O que depende do resultado real da CFD está listado em "Pendente do resultado real da CFD".
Branch: `feature/simulacao-aerodinamica-sim`
Último commit de código: `01c0a76`, da spec 0.2.1. O estado de 0.2.0 abaixo, de `7ea9fdf`, continua valendo para tudo o que a 0.2.1 não troca. Os critérios CA-05, CA-06 e CA-10 foram trocados pela spec 0.2.1, ver "Spec 0.2.1, critérios novos do pós-processamento".

## Estado atual

Verificação do estado final, árvore limpa no commit `7ea9fdf`, a partir de `sim/`:

| Comando | Resultado |
|---|---|
| `uv sync --locked` | `Resolved 153 packages`, `Checked 149 packages`, sem mudança no lock |
| `uv run ruff check .` | `All checks passed!` |
| `uv run ruff format --check .` | `74 files already formatted` |
| `uv run pyright` | `0 errors, 0 warnings, 0 informations` |
| `uv run pytest` | `283 passed, 1 warning in 290.89s`. O aviso é um `SADeprecationWarning` do `mlflow`, de fora do projeto |
| `docker build -t neural-delta-sim sim` | saiu com 0, imagem `sha256:4baebb1577a77478fe0651c58c1a21fb53ae9ba717b56c632e62c518d44d8009` |

Testes por pasta, pela coleta do pytest: `geometry` 56, `aero` 13, `cfd_results` 117, `architecture` 11, `platform` 56, `cli` 29, `repository` 1. A imagem do `docker build` acima é outra que a usada para gerar a geometria 1.0.2 (`sha256:ad328810...`), porque foi refeita depois do commit `7ea9fdf`. O comando de "Geometria oficial 1.0.2", rodado nela sobre uma pasta temporária, gerou os cinco arquivos com os mesmos SHA-256 da tabela, e a pasta `sim/data/container/geometry/1.0.2/` não foi tocada.

### Spec 0.2.1, critérios novos do pós-processamento
Mudou só `cfd_results/convergence.py` e `cfd_results/comparison.py`, com os testes e as fixtures. O contrato da cena não mudou. Aprovada em 2026-12-09, a spec troca o CA-05, o CA-06 e o CA-10 e fica em `docs/specs/spec-v0.2.1.md` na branch da orquestradora.

**Critérios implementados.** Constantes com nome em `convergence.py` e `comparison.py`.
- **Janela:** as iterações depois das primeiras 1000 (`TRANSIENT_ITERATIONS`). Média e incerteza `u` de Cd e Cl por médias de lotes (Flyvbjerg e Petersen, 1989): `u = desvio dos lotes com ddof=1 / sqrt(número de lotes)`.
- **CA-05:** janela de pelo menos 6000 iterações (`MINIMUM_WINDOW_ITERATIONS`). Estacionariedade de Cd e Cl: `|média da 1ª metade - média da 2ª metade| <= 2 * sqrt(u_a² + u_b²)`. `2u` do Cd no máximo 0,5% do Cd médio e `2u` do Cl no máximo 1% do Cd médio. Os resíduos não reprovam.
- **CA-06:** `|ΔCd| <= 5%` do Cd da malha mais fina e `|ΔCl| <= 5%` do Cd da malha mais fina, com as duas execuções passando no CA-05. Cd da fina perto de zero (menos de 1e-12) vira problema, e não divisão por zero.
- **CA-10:** na mesma malha, `Cd_curva - Cd_reta > 2 * sqrt(u_curva² + u_reta²)` e `(-Cl_curva) - (-Cl_reta) > 2 * sqrt(...)`, as duas com `>` estrito. Sem incerteza em uma das execuções, a comparação aponta o problema em vez de passar.
- **Relato:** o texto do relatório de convergência diz que os coeficientes são a média das iterações de um solver permanente, e traz `2u`, o limite e a diferença das metades. O README é da orquestradora no fechamento, e não foi tocado.

**Decisões registradas.**
- **Tamanho do lote quando as iterações não dividem exato.** Dez lotes de `janela // 10` iterações (`BATCH_COUNT = 10`), e o resto, no máximo 9 iterações, é descartado do começo da janela, o lado mais perto do transiente. A média da janela é a média das iterações usadas. Com a janela mínima de 6000, o lote tem 600 iterações, acima das 500 da spec, e o número de lotes é 10, no mínimo da spec. Janelas maiores têm lotes maiores, o que é mais prudente para um sinal com período lento. Motivo de fixar 10 lotes, e não lotes de 500: as metades da estacionariedade ficam alinhadas aos lotes (os 5 primeiros e os 5 últimos), sem resto dentro da metade e sem número ímpar de lotes. A regra de 10 lotes de 500 vale para a janela inteira, porque cada metade só teria 10 lotes de 500 com janela de 10000, que contradiz o mínimo de 6000. Cada metade tem 5 lotes e 4 graus de liberdade na `u`, o que torna o limite da estacionariedade menos preciso que o da janela inteira.
- **Resíduos fora da faixa só são relatados.** Por campo `*_initial`, o relatório traz a mediana do platô na janela e a razão entre a mediana da segunda metade e a da primeira. Razão fora de 0,5 a 2 aparece no texto como `outside the expected range` e não entra em `problems`, então não reprova. Razão com mediana da primeira metade igual a zero fica indefinida.
- **Janela curta.** Com menos de 6000 iterações na janela, o relatório não calcula lotes nem `u`, relata a média da janela (ou da série inteira, quando tem até 1000 iterações) e reprova com `only N iterations of window after the first 1000 of M, at least 6000 are needed`. Assim o `aero postprocess` não quebra com execução curta e ainda registra a execução no MLflow, como antes.
- **Tolerância de arredondamento.** As comparações `<=` do CA-05 somam `ROUNDING_TOLERANCE = 1e-12`, porque uma série constante pode dar médias de metades diferentes por um bit e o limite delas é zero.
- **CA-06 por modo, como na 0.2.0.** O pós-processamento compara as duas malhas mais finas, por número de células, de cada modo que tenha duas execuções. A spec 0.2.1 cita só o modo de curva, e o modo de reta com uma execução só aparece como `not evaluated`. Se o balde tiver `coarse` e `standard` e não tiver `fine`, o comando compara `coarse` e `standard`, o que a spec não pede. Quem passar as pastas decide.
- **Malha do CA-10.** O CA-10 compara os modos "na mesma malha", e o plano da 0.2.1 gera `standard` da curva, `standard` da reta e `fine` da curva. Pareando a malha mais fina de cada modo, o comando compararia a `fine` da curva com a `standard` da reta e sairia com 6 por "meshes differ" mesmo com todos os critérios passando. Agora `postprocess._runs_of_the_mode_comparison` escolhe, entre as malhas de mesmo nome que os dois modos têm, a de mais células da curva, e só sem malha em comum volta à mais fina de cada modo, que reprova com `meshes differ`, como antes. Achado na revisão do plano, não na execução real, e coberto por dois testes novos em `test_postprocess.py`.
- **Exportação da cena.** `scene_export.py` já decide por `check_convergence` e usa `report.drag.mean` e `report.lift.mean`, então acompanha o critério novo sem mudança de código. O que muda no resultado: os coeficientes da cena passam a ser a média da janela, e não das últimas 500 iterações, e uma execução que não passa no CA-05 continua recusada. Só as fixtures dos testes da cena passaram a 7000 iterações.
- **MLflow.** `drag_coefficient`, `lift_coefficient` e `converged` seguem com os mesmos nomes e agora valem a média da janela e o CA-05 novo. A incerteza não é gravada, porque a spec não pede. Se a orquestradora quiser `2u` no MLflow, é uma linha em `registration.py`.
- **Fixtures.** `tests/support/cfd_cases.py` ganhou `CONVERGED_ITERATIONS` (7000, derivado das constantes de produção) e as séries `by_batch`, `alternating` e `noisy`, que montam a série por médias de lote para a `u` sair exata e sem sorteio. Nenhum teste usa gerador aleatório.

**Testes novos, séries sintéticas.** Cada reprovação afirma que o problema esperado aparece e que os outros dois não: estacionariedade de Cd e de Cl (degrau entre as metades, com `2u` da janela dentro do limite), `2u` do Cd e do Cl acima do limite com as metades de acordo, as fronteiras 0,5% do Cd (`0,0067` passa, `0,0068` reprova) e 1% do Cd (`0,0134` passa, `0,0136` reprova), janela de 6000 passa e de 5999 reprova, transiente ignorado, resto do lote descartado do começo, `u = amplitude / 3` para 10 lotes alternados, Cl perto de zero julgado pelo Cd, resíduos acima do antigo limite que não reprovam, razão 3 e razão 0,5 relatadas, mediana do platô sem o transiente e razão indefinida. CA-06: Cl medido contra o Cd (`-0,03` contra `-0,07` passa, e uma variação de 4% do Cl reprova com Cd igual), diferença relativa ao Cd da fina e Cd da fina perto de zero. CA-10: diferença acima, dentro e abaixo da incerteza combinada, para Cd e para a carga, separando qual dos dois reprova.

**Conferência com os dados reais.** As duas `standard` de 2000 iterações de `sim/data/container/cfd/1.0.2/` foram copiadas para uma pasta temporária, com `ND_DATA_DIR` e `ND_MLFLOW_TRACKING_URI` apontando para ela, e rodadas com `uv run neural-delta aero postprocess` no worktree. O manifesto oficial e o MLflow da `sim` não foram tocados.

| Modo | Cd da janela de 1000 | Cl da janela de 1000 | Resultado do CA-05 |
|---|---|---|---|
| CORNER_MODE | 0,712741 | -0,336958 | reprova, `only 1000 iterations of window after the first 1000 of 2000, at least 6000 are needed` |
| STRAIGHT_MODE | 0,705312 | -0,155044 | reprova, mesma mensagem |

O comando saiu com 6. Os Cd batem com os da investigação da cfd para a janela de 1000 (0,7127 e 0,7053) e a diferença de Cl é 0,1819, contra 0,182 do relatório dela, o que confere o corte da janela. O platô do `Uy_initial` na curva é 1,9e-2, igual ao do relatório da cfd, e as razões dos resíduos ficam entre 0,96 e 1,11, dentro da faixa. O CA-06 aparece como `not evaluated` (uma malha por modo) e o CA-10 reprova por falta de incerteza, junto com as duas execuções não convergidas.

**O que não foi verificado.** Nenhuma série real de 7000 iterações existe ainda, então os limites de 0,5% e 1% do Cd, a estacionariedade e o estimador de 10 lotes de 600 não foram vistos em dado real. O relatório da cfd estima por autocorrelação que o Cl da reta pede cerca de 5238 iterações de janela, perto do mínimo de 6000, e a `u` por lotes pode dar mais que isso se houver conteúdo lento perto do tamanho do lote. A concordância entre as duas estimativas de `u` não foi conferida.

**Verificação, a partir de `sim/`, no commit `01c0a76`, árvore limpa.**
```text
uv sync --locked          Resolved 153 packages, Checked 149 packages, sem mudança no lock
uv run ruff check .       All checks passed!
uv run ruff format --check .   74 files already formatted
uv run pyright            0 errors, 0 warnings, 0 informations
uv run pytest             305 passed, 1 warning in 310.34s (o aviso é o mesmo SADeprecationWarning do mlflow)
```
A suíte inclui os testes com marcador `integration` e o teste de arquitetura (`import-linter`). Eram 283 testes antes. Os `1cb1cc2` e `01c0a76` entram juntos nessa contagem, e `ruff`, `ruff format --check` e `pyright` foram repetidos no commit final. A imagem Docker da `sim` não foi refeita, porque o `Dockerfile` e as dependências não mudaram.

### Correções do code review da branch integrada, 2026-12-13
- `0eb49e1`: tabela da CFD sem `Cd`, `Cl` ou resíduo vira `MalformedOutputError`, saída 5, e não traceback.
- `1b69afa`: `extra_tags` com nome reservado (`nd.git_*`, `nd.data_manifest_sha256`, `nd.regulation_edition`, `nd.physics_model_version`, `nd.geometry_version`, `nd.env.*`) recusa a execução.
- `e381b81`: o `record_cfd_run` grava `nd.cfd.result_sha256` e o `aero scene` busca a execução por essa tag. **Execuções já registradas, incluídas as oficiais, não têm a tag: o `aero scene` sobre elas recusa** com `run aero postprocess on it again`. Escolhi recusar em vez de aceitar com aviso porque a cena publica o `mlflow_run_id` como proveniência do resultado, e sem a tag não há como afirmar isso. Rodar o `aero postprocess` de novo é local e barato, e cria uma execução nova com a tag. A cena publicada e `sim/data/container` não foram tocados.
- A diferença de malha entre os modos da cena fica como está, por decisão do autor.
- Verificação de `sim/`: `ruff check` limpo, `ruff format` sem mudança, `pyright` 0 erros, `pytest` 311 passed em 357.94s.

### O que já está pronto
- **Geometria 1.0.2**, gerada no contêiner, com `surfaceCheck` limpo nos dois modos e 0 pares no verificador exato. Hashes e comando na seção "Geometria oficial 1.0.2". A cfd usa a pasta `1.0.1` e a `1.0.2` fica ao lado.
- **Decisões da orquestradora, aceitas e registradas:** geometria oficial é a do contêiner da `sim`; rodas com `radius - 0,010`; STL ASCII com os 5 sólidos; C4.1 e C4.2 não se aplicam à geometria; pneus 280/705 e 375/710 como interpretação; STL e glb escritos pelo projeto; semente `none` só em execução de CFD; `force_curve` de 0 a 100 m/s com passo de no máximo 5 m/s; uso do `scipy` em `geometry/proximity.py` mantido, sem `scipy-stubs`; `geometry.json` sem sistema nem versão do OCP; formato da cfd lido só de `c60c86c`, sem merge da branch dela.
- **Modelo de forças** (`aero/force_model.py`), CA-11.
- **Pós-processamento** (`cfd_results/`, comando `neural-delta aero postprocess --bucket-url <url> [--report <arquivo>] <pasta>...`), CA-05, CA-06, CA-10 e CA-12:
  - cada pasta traz o `result.tar.gz` como baixado; a extração é segura (recusa caminho absoluto, `..`, link e arquivo especial, com limite de 1.000 membros e 2 GiB);
  - CA-05, CA-06 e CA-10, **trocados pela spec 0.2.1** (versão da 0.2.0, já substituída: resíduos abaixo de 1e-4 e variação de 1% nas últimas 500 iterações, diferença de malha de 5% em Cd e Cl, e Cd e `-Cl` menores no modo de reta sem incerteza). Os critérios vigentes estão em "Spec 0.2.1, critérios novos do pós-processamento". As duas comparações recusam execuções de geometrias diferentes, de modos errados ou com a malha mais fina sem mais células;
  - registra o arquivo bruto no manifesto, com a URL `<bucket-url>/results/<geometria>/<modo>/<malha>/result.tar.gz`, e a execução no MLflow com `seed` igual a `none`, `nd.geometry_version`, `nd.aero.mode`, `nd.cfd.mesh`, `nd.cfd.mesh_cell_count`, `nd.cfd.openfoam_version`, o commit do código em `nd.git_commit` e o commit do caso, quando existe, em `nd.cfd.case_git_commit`;
  - tudo é lido e validado antes de qualquer registro. Códigos de saída: 4 execução recusada, 5 resultado inválido, 6 critério reprovado.
  - Rodado à mão no sample de `c60c86c`: os dois modos aparecem como não convergidos (300 iterações, malha grossa, corpo de teste), o comando registra as duas execuções e sai com 6, como esperado.
- **Regra da semente:** `ExperimentRecord.seed` aceita `"none"` só com `kind=RunKind.CFD`, com testes nos dois sentidos para cada tipo.
- **Exportação da cena** (`cfd_results/scene_export.py`, comando `neural-delta aero scene --output <pasta> <pasta-do-modo>...`), CA-14 na parte da `sim`:
  - exige uma pasta por modo, as duas já registradas por `aero postprocess` (hash do arquivo igual ao do manifesto e execução no MLflow achada pelas tags), convergidas, da mesma geometria e com o STL igual ao do `geometry.json`;
  - escreve só `scene.json` e um glb por modo; o glb leva `_PRESSURE_COEFFICIENT` por vértice, pelo vizinho mais próximo da face da CFD; `force_curve` pelo `AeroForceModel`; linhas de corrente cortadas no plano da esteira, com espaçamento mínimo de 0,1 m e no máximo 100 linhas por modo; esteira em ordem de linha e coluna do referencial do glTF;
  - limite de 10 MiB para o conjunto, recusa sem escrever nada; mesma entrada e mesmo relógio dão os mesmos bytes;
  - os testes validam a saída contra `docs/contratos/aero-scene.schema.json` com `jsonschema` e conferem o que o schema não expressa: três coordenadas por ponto, `rows` vezes `columns` valores na esteira e o hash de cada glb.
- **Dependência nova de teste:** `jsonschema` já estava em dev. O `pyproject.toml` ganhou `pythonpath = ["tests/support"]` no pytest e `extraPaths = ["src", "tests/support"]` no pyright, para os testes importarem `cfd_cases` e `geometry_cases`.

### Feito nesta retomada
- **Contratos de arquitetura** (`7caa596`): `pyproject.toml` ganhou o contrato "Domain contexts do not depend on geometry or CFD results", com `aero`, `driving`, `track` e `vehicle` proibidos de importar `neural_delta.geometry` e `neural_delta.cfd_results`, e `build123d`, `OCP` e `scipy` entraram na lista proibida do contrato existente. O `aero` não importava nenhum dos dois, conferido por `grep` antes. `tests/architecture/test_import_contracts.py` passou a esperar `3 kept, 0 broken` e ganhou cinco casos que quebram o contrato de propósito: `build123d` em `aero`, `OCP` em `vehicle`, `scipy` em `track`, `geometry` em `aero` e `cfd_results` em `driving`.
- **`TRACKED_PACKAGES`** (`7ea9fdf`): `build123d`, `cadquery-ocp-novtk`, `numpy`, `pydantic` e `pygltflib` e `scipy` acrescentados aos quatro que já existiam, em ordem alfabética. O teste exato de tags em `tests/cli/test_smoke_command.py` lista os dez nomes e compara com `metadata.version`. `tests/platform/test_provenance.py` é novo e confere que cada pacote da lista está instalado e que `environment_versions` devolve exatamente Python, sistema e a lista.

### Critérios da `sim`
Os comandos são os da seção "Estado atual". "Passa" quer dizer que os testes do critério estão entre os `283 passed` da execução completa.

| Id | Resultado | Onde |
|---|---|---|
| CA-01 | Passa, nos dois modos | `tests/geometry/test_regulation_limits.py`, tabela por linha da ADR 0007 em "Geometria, commit `8cef3e5`" |
| CA-02 | Passa para o mesmo sistema, Windows ou Linux. Entre os dois os arquivos diferem, ver "CA-02 e o hash entre plataformas" | `tests/geometry/test_exported_files.py` |
| CA-03 | Parte da `sim` passa: sólidos válidos, STL fechado e `self_intersections` zerado. O `surfaceCheck` da `cfd` deu 0 pontos de auto-interseção e 0 pontos próximos nos dois modos da 1.0.2, tabela em "CA-03 e as versões 1.0.1 e 1.0.2". O `checkMesh` que a spec cita é da `cfd` e não foi rodado pela `sim` | `tests/geometry/test_self_intersections.py`, `test_close_vertices.py` e `test_exported_files.py` |
| CA-05 | Critério da spec 0.2.1 implementado e testado com séries sintéticas que passam e reprovam em cada teste. Sobre as duas `standard` reais de 2000 iterações reprova por janela curta, como esperado. **O resultado de 7000 iterações só sai com a nova execução da CFD** | `tests/cfd_results/test_convergence.py` |
| CA-06 | Critério da spec 0.2.1, com o Cl relativo ao Cd. Idem | `tests/cfd_results/test_comparison.py` |
| CA-10 | Critério da spec 0.2.1, com a incerteza da diferença. Idem | `tests/cfd_results/test_comparison.py` |
| CA-11 | Passa, força proporcional ao quadrado da velocidade e troca de modo em no máximo 0,4 s | `tests/aero/test_force_model.py` |
| CA-12 | Registro testado com MLflow em SQLite, marcador `integration`. **O registro de uma execução real só acontece com o resultado real** | `tests/cfd_results/test_registration.py` e `test_postprocess.py` |
| CA-14, parte da `sim` | Passa: saída validada contra `docs/contratos/aero-scene.schema.json`, três coordenadas por ponto, `rows` vezes `columns` na esteira, hash de cada glb e limite de 10 MiB. **O tamanho com dado real não foi medido**. O Vitest e a saída final em `web/public/aero/` são da orquestradora | `tests/cfd_results/test_scene_export.py` e `test_scene_elements.py` |

### Pendente do resultado real da CFD
Não dá para fechar na `sim`, porque ela só tem o sample não convergido de `c60c86c`, de um corpo de teste:
- **CA-05, CA-06 e CA-10:** rodar `neural-delta aero postprocess --bucket-url <url> <pasta>...` sobre as execuções reais. No sample, os dois modos aparecem como não convergidos e o comando sai com 6, como esperado.
- **CA-12 real:** o mesmo comando registra cada execução no MLflow, com `seed` igual a `none`.
- **CA-14 real:** olhar, depois de `aero scene` sobre os resultados reais, a distância máxima entre vértice do glb e face da CFD (campo `maximum_pressure_distance` do log `scene_exported`), o tamanho das linhas de corrente e do conjunto frente aos 10 MiB, e a regularidade da esteira de 61 por 38 pontos. As constantes para ajustar estão em `cfd_results/scene_elements.py` (`MAXIMUM_STREAMLINES`, `STREAMLINE_POINT_SPACING`) e `cfd_results/scene_export.py` (`MAXIMUM_SCENE_BYTES`). A contagem de células varia entre execuções idênticas da CFD, e nenhum teste fixa esse número.

### Pontos a avisar à orquestradora
- O `aero scene` só avisa, e não recusa, quando a árvore do git está suja.
- O `aero postprocess` deriva a chave do objeto de `results/<geometria>/<modo>/<malha>/result.tar.gz`, o layout do `OUTPUT.md` de `c60c86c`.
- A geometria 1.0.2 muda o hash de `geometry.json` e dos arquivos em relação à 1.0.1, que a `cfd` usou para ajustar a malha. A geometria oficial é a 1.0.2.
- O Context7 esteve fora do ar na maior parte das duas sessões. Versões fixadas e documentação consultada estão em "Dependências". `jsonschema` 4.26.0 e `import-linter` 2.17 já estavam no `dev` e foram usados pelo que as assinaturas e os testes mostram, sem consulta ao Context7 nesta retomada.
- Linhas para `docs/referencias.md`, abaixo, com os links abertos em 2026-12-09. Em aberto: a licença do SciPy e a do jsonschema não aparecem nas páginas de documentação e vêm de conhecimento comum, a conferir no repositório de cada um; o link do OpenFOAM respondeu sem conteúdo e ficou sem URL, falta apontar a página da documentação do formato de `forceCoeffs`; o DOI de Möller e Trumbore redireciona para o editor, que devolveu 403, então título e autores não foram conferidos.

### Para quem continua
- Os scripts do verificador exato e os arquivos de apoio da investigação do CA-03 ficam em `sim/data/scratch/`, pasta fora do git. O sample da cfd extraído está em `sim/data/sample-c60c86c/` e a execução manual do `aero postprocess` em `sim/data/smoke/`, também fora do git.
- Os testes usam `tests/support/cfd_cases.py` e `tests/support/geometry_cases.py` para montar saídas de CFD e uma geometria sintética pequena. Nenhum teste lê `c60c86c` nem escreve no `data/` real.
- O hook de formatação reescreve os arquivos depois de cada escrita. Um `replace` por script sobre um arquivo recém-escrito pode falhar em silêncio, então confira a saída antes de encadear um commit.

### Commits
| Commit | Conteúdo |
|---|---|
| `8cef3e5` | Gerador de geometria, CA-01 e CA-02 |
| `829c764` | Cordas, incidências e envergaduras das asas como constantes em `design.py` |
| `a5c7ebd` | `AeroForceModel` por TDD, CA-11 |
| `f176215` | `self_intersections` em `geometry/mesh.py`, com testes sintéticos |
| `560c12d` | Tira a seção central repetida das asas e sobe a versão para 1.0.1 |
| `c046a40` | Teste que aplica `self_intersections` a cada região dos dois STL |
| `e9d45ce` | Fim afilado, de 80 mm, na cerca do assoalho |
| `c3014d2` | Funde os vértices do STL a menos de 10 µm um do outro, com `geometry/proximity.py` |
| `bc922d2` | Sobe a versão para 1.0.2 |
| `aa3709d` | Nome do teste da cadeia de vértices diz que triângulos repetidos são permitidos |
| `fd4dd59`, `e34adf8` | Relatório: verificação da 1.0.2 e desvio do `scipy` aceito |
| `6b62cf3` | Leitura da saída do caso e extração segura do resultado |
| `ab0a889` | Convergência do CA-05 e relatório em texto |
| `d21c4f8` | Comparação de malhas e de modos, CA-06 e CA-10 |
| `b8c2a08` | Semente `none` só para execução de CFD |
| `476783e` | Registro do resultado no manifesto e no MLflow, CA-12 |
| `5369b22` | Comando `aero postprocess` |
| `79ccf14` | Leitura da pressão na superfície, das linhas de corrente e da esteira |
| `887a87b`, `8db9faf`, `db722ad` | Curva de forças, linhas de corrente e pressão por vértice da cena (o `8db9faf` foi commitado com um teste falhando por engano e o `db722ad` o corrige) |
| `5628c40` | Exportador da cena e busca da execução no MLflow por tags |
| `f3aac76` | Comando `aero scene` |
| `b9052a0` | Relatório: estado na troca de sessão |
| `7caa596` | Contratos de arquitetura do domínio contra `geometry`, `cfd_results`, `build123d`, `OCP` e `scipy` |
| `7ea9fdf` | Pacotes novos em `TRACKED_PACKAGES` e teste de que estão instalados |
| `1cb1cc2` | Spec 0.2.1: convergência por médias de lotes, CA-05, CA-06 e CA-10 novos, com testes e fixtures |
| `01c0a76` | Compara os modos na malha mais fina que os dois têm, para o CA-10 |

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

### Formato da saída da cfd
O formato vem de `git show c60c86c:cfd/OUTPUT.md`, com exemplo em `c60c86c:cfd/sample-output/<MODO>/result.tar.gz`. Não se faz merge da branch da `cfd`. O que depende do resultado real está em "Pendente do resultado real da CFD", no começo deste relatório.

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
| CA-03 | Parte da `sim` passa: sólidos válidos e STL fechado, cada aresta em exatamente dois triângulos e em sentidos opostos. O `surfaceCheck` da `cfd` reprovou a 1.0.0 e passou a 1.0.2, ver "CA-03 e as versões 1.0.1 e 1.0.2" |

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

| Interseção raio e triângulo de Möller e Trumbore, Journal of Graphics Tools, 1997 | `geometry/mesh.py` | https://doi.org/10.1080/10867651.1997.10487468 | Artigo, só o algoritmo | Em aberto, ver abaixo |

| SciPy 1.18.1, `spatial.cKDTree`, `sparse` e `sparse.csgraph` | `geometry/proximity.py`, usado também pelo vizinho mais próximo da pressão em `cfd_results/scene_elements.py` | https://docs.scipy.org/doc/scipy/reference/generated/scipy.spatial.cKDTree.html | BSD-3-Clause, não confirmada na página | 2026-12-09, página do manual 1.18.0 com `query` e `query_pairs` |
| jsonschema 4.26.0 | `tests/cfd_results/test_scene_export.py`, só em desenvolvimento | https://python-jsonschema.readthedocs.io/ | MIT, não confirmada na página | 2026-12-09, documentação da 4.26.0 |
| Equação de arrasto e pressão dinâmica, forças proporcionais a q vezes área vezes coeficiente | `aero/force_model.py` | https://www.grc.nasa.gov/www/k-12/VirtualAero/BottleRocket/airplane/drageq.html | Obra do governo dos EUA | 2026-12-09, página confirma D = Cd * A * 0,5 * rho * V^2 e chama a metade de rho V^2 de pressão dinâmica |
| Médias de lotes para a incerteza da média de uma série correlacionada, Flyvbjerg e Petersen, Journal of Chemical Physics 91(1), 461 a 466, 1989 | `cfd_results/convergence.py` | https://doi.org/10.1063/1.457480 | Artigo, só o método | Em aberto: o link vem da spec 0.2.1 e não foi aberto por esta sessão, e a fórmula `u = desvio com ddof=1 / sqrt(lotes)` vem do conhecimento comum do método |
| Formato de saída do OpenFOAM lido por `cfd_results` | `cfd_results/case_output.py` | Formato do projeto em `cfd/OUTPUT.md` do commit `c60c86c`. Link do OpenFOAM em aberto | Documento do projeto | Em aberto, ver abaixo |

Contas dos pneus: diâmetro 720 - 15 = 705 mm na frente e 720 - 10 = 710 mm atrás. Largura 305 - 25 = 280 mm na frente e 405 - 30 = 375 mm atrás. **Derivado, sem documento primário com o valor final.** A página do Silverstone foi lida pelo resumo da busca, sem abrir o conteúdo.
