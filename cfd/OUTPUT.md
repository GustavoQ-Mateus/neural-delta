# Entrada e saída do caso de CFD

Interface entre `cfd/` e `sim/`. Mudança neste formato é avisada à orquestradora antes do código.

## Entrada
Uma pasta com `geometry.json` e um STL por modo.

```json
{
  "geometry_version": "...",
  "regulation_edition": "...",
  "reference_area": 1.2,
  "ground_height": -0.045,
  "wheels": {
    "wheel_front_left": { "center": [0.0, -0.8, 0.305], "radius": 0.36, "axis": [0.0, -1.0, 0.0] },
    "wheel_front_right": {},
    "wheel_rear_left": {},
    "wheel_rear_right": {}
  },
  "modes": {
    "CORNER_MODE": { "stl": { "path": "CORNER_MODE.stl", "sha256": "..." } },
    "STRAIGHT_MODE": { "stl": { "path": "STRAIGHT_MODE.stl", "sha256": "..." } }
  }
}
```

Campos a mais, como `glb`, são ignorados. A rotação de cada roda é `reference_speed` dividida pela altura do eixo sobre o chão, `center[2] - ground_height`, para a parede ter a velocidade do chão no contato. Roda com essa altura maior que `radius` não toca o chão, e a execução falha. O STL precisa ser **ASCII**, porque o binário não guarda nome de sólido, com exatamente os sólidos `body`, `wheel_front_left`, `wheel_front_right`, `wheel_rear_left` e `wheel_rear_right`. `path` é relativo ao `geometry.json`. Comprimentos em metros, no referencial da FIA: X para trás, Y para a direita, Z para cima. O ar escoa no sentido de +X.

## Saída
Um `result.tar.gz` por execução, ou seja, por modo e por malha. No bucket ele fica em `results/<geometry_version>/<modo>/<malha>/result.tar.gz`.

```
case-meta.json
logs/log.surfaceCheck, log.checkMesh, log.simpleFoam e os demais
postProcessing/forces/coefficient.dat
postProcessing/residuals/solverInfo.dat
postProcessing/surface/Cp_car.raw
postProcessing/streamlines/streamlines.csv
postProcessing/wake/wakePlane_U.xy
```

Execução retomada tem um log por tentativa, como `log.simpleFoam.1`. Os arquivos de `forces` e `residuals` já vêm unidos, com uma linha por iteração, sem repetição.

Todas as posições são em metros no mesmo referencial da entrada, e todas as velocidades em m/s.

### `forces/coefficient.dat`
Separado por espaço e tabulação, cabeçalho em linhas com `#`, uma linha por iteração. A última linha de cabeçalho nomeia as colunas:

`Time Cd Cd(f) Cd(r) Cl Cl(f) Cl(r) CmPitch CmRoll CmYaw Cs Cs(f) Cs(r)`

`Time` é o número da iteração. `Cd` é positivo no sentido de +X. `Cl` é positivo para cima, então carga aerodinâmica é `Cl` negativo, como pede o contrato da cena. `(f)` e `(r)` são as parcelas nos eixos dianteiro e traseiro.

### `residuals/solverInfo.dat`
Mesmo estilo, separado por espaço e tabulação. Leia pelo nome das colunas da última linha de cabeçalho, que começa com `# Time`:

`Time U_solver Ux_initial Ux_final Ux_iters Uy_initial ... U_converged k_solver k_initial ... omega_initial ... p_initial p_final p_iters p_converged`

O resíduo do CA-05 é o das colunas `*_initial`. As colunas `*_solver` são texto e as `*_converged` são `true` ou `false`.

### `surface/Cp_car.raw`
Duas linhas de cabeçalho com `#` e depois `x y z Cp`, separados por espaço. Um ponto por face da superfície do carro na malha, no centro da face. Já é o **coeficiente de pressão**, não a pressão cinemática. Inclui carroceria e rodas, sem distinção de região.

### `streamlines/streamlines.csv`
`track,x,y,z,U_x,U_y,U_z`, com uma linha de cabeçalho. `track` identifica a linha de corrente, e os pontos de cada uma vêm em ordem, do início para o fim. As sementes ficam num plano 1 m à frente do carro, na grade `mesh_settings.streamline_columns` por `streamline_rows` do `case-meta.json`. As linhas seguem até sair do domínio, cerca de 40 m atrás do carro, então quem consome corta e reduz.

### `wake/wakePlane_U.xy`
Sem cabeçalho: `x y z U_x U_y U_z`, separados por espaço e tabulação. É o plano normal a X atrás do carro, o mesmo que o contrato da cena chama de normal a Z no referencial do glTF. A grade está em `wake_grid` no `case-meta.json`, com `columns` valores em `y_range` e `rows` valores em `z_range`. Ordene pelas coordenadas, não pela ordem das linhas. Um ponto fora da malha é omitido pelo OpenFOAM, então confira que há `rows` vezes `columns` linhas.

### `case-meta.json`
| Campo | Conteúdo |
|---|---|
| `openfoam_version`, `openfoam_package` | `v2606` e a versão exata do pacote, `2606.0~rc2-1` |
| `base_image` | Imagem oficial com tag e digest |
| `case_git_commit` | Commit do caso quando informado, senão `null` |
| `case_configuration` | Chave da configuração do caso, recebida em `--case-configuration`. Na AWS é o hash dos arquivos-fonte do caso. Vazia numa execução local sem a opção. Um resultado ou checkpoint de outra chave nunca é reaproveitado |
| `geometry_version`, `regulation_edition`, `stl_sha256` | Da entrada |
| `mode`, `mesh`, `mesh_cell_count`, `mesh_settings` | Modo, nível de malha, número de células e parâmetros da malha |
| `started_at`, `finished_at` | UTC |
| `iterations`, `cores`, `resumed_from_iterations` | A última lista fica vazia quando não houve retomada |
| `half_car` | Sempre `false`. O carro é simulado inteiro e `reference_area` é a área inteira |
| `reference_speed`, `reference_area`, `reference_length`, `centre_of_rotation` | Usados no `forceCoeffs`. O comprimento é o entre-eixos |
| `air_density`, `kinematic_viscosity` | 1,225 kg/m³ e 1,5e-5 m²/s |
| `ground_height`, `wake_grid` | Altura do chão móvel e grade da esteira |

## Saída de exemplo
`sample-output/CORNER_MODE/result.tar.gz` e `sample-output/STRAIGHT_MODE/result.tar.gz` vêm de uma execução local no contêiner com a malha `coarse`, 300 iterações, sobre o **corpo de teste** de `test_body/`. Servem só para testar a leitura. Os números não têm valor físico: o corpo é uma caixa com quatro cilindros, a malha é grossa e não há convergência verificada.

## Como rodar localmente
```
python cfd/test_body/generate.py <pasta-de-entrada>
docker build -t neural-delta-cfd cfd
docker volume create nd-cfd-work
docker run --rm --shm-size=1g -v <pasta-de-entrada>:/work/input:ro -v nd-cfd-work:/work neural-delta-cfd \
  --geometry /work/input/geometry.json --mode CORNER_MODE --mesh coarse --work /work/run --cores 4
```
O resultado fica em `/work/run/result/` no volume.

A opção `--case-configuration <chave>` é opcional. Com ela, um resultado ou checkpoint que esteja na pasta de trabalho com outra chave é ignorado e apagado, e o caso roda do zero.
