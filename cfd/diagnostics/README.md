# Diagnóstico da convergência (CA-05)

Scripts usados na investigação da oscilação dos coeficientes, descrita em `docs/relatorio-0.2.0-cfd.md`. Ficam fora do `nd_cfd` e não entram na imagem: o `.dockerignore` só copia `case/` e `nd_cfd/`. Nenhum deles é chamado pelo executor nem pelo CI, e o `pyright` do projeto não os analisa. O `ruff` sim.

## Dentro do contêiner
Rodam com a imagem `neural-delta-cfd`, trocando o entrypoint, e com um volume Docker montado em `/work` para as malhas e os casos. Os caminhos do STL e do `geometry.json` são argumentos.

| Script | O que faz |
|---|---|
| `prepare_mesh.py <modo> <malha> <geometry.json> <work>` | Gera e guarda a malha base em `<work>/base_<modo>_<malha>`. A malha `medium` existe só aqui |
| `run_variant.py <variante> <modo> <malha> <iterações> <work>` | Copia a malha base, aplica a variante (`base`, `tight`, `nolimiter`, `upwind`, `simple`, `wheelsstatic`), grava todo passo e roda o `simpleFoam` com 6 núcleos |
| `export_fields.sh <caso> <saída>` | Converte para ASCII os dois últimos tempos e exporta centros, volumes, não ortogonalidade e `U` por processador |

```
docker run --rm -v ndcfd-diag:/work -v "$PWD/diagnostics:/scripts:ro" --entrypoint /openfoam/run \
  neural-delta-cfd python3 /scripts/run_variant.py tight CORNER_MODE medium 800 /work
```

## No computador, com numpy
Rodam com `uv run --no-project --with numpy python <script>`. `fetch_series.sh <volume> <pasta-da-execução> <destino>` copia do volume os arquivos `coefficient.dat` e `solverInfo.dat` que os scripts abaixo leem.

| Script | O que faz |
|---|---|
| `summary.py <janela> <rótulo>=<pasta>...` | Média, desvio, incerteza `u`, tempo de autocorrelação, períodos dominantes e resíduos medianos da janela final |
| `criterion.py <rótulo>=<pasta>...` | Iterações necessárias para `2u` dentro de 0,5%, 1% e 2% do Cd, estacionariedade entre as metades da janela e queda dos resíduos |
| `cp.py <rótulo> <arquivo>...` | Extremos e limiares do Cp em uma superfície amostrada |
| `fields.py <saída-do-export_fields> <STL>` | Onde, em volume, tamanho de célula e não ortogonalidade, está a mudança do campo de velocidade entre os dois últimos passos |

`series.py` é a biblioteca comum, com a leitura das tabelas do OpenFOAM e a incerteza por autocorrelação.
