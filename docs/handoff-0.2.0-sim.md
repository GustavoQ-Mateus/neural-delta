# Handoff, sim, spec 0.2.0

Status: Pronto para implementar
Spec: `docs/specs/spec-v0.2.0.md`, aprovada
Sessão: implementadora do projeto Python em `sim/`
Relatório de fechamento: `docs/relatorio-0.2.0-sim.md`

## Antes de começar
Leia, nesta ordem: `AGENTS.md`, a spec 0.2.0 com a seção "Decisões da aprovação", as ADRs 0001, 0006, 0007, 0008 e 0010, `docs/produto/glossario.md`, `docs/contratos/aero-scene.schema.json` e `docs/contratos/data-manifest.schema.json`. Leia também `docs/handoff-0.2.0-cfd.md`, na seção "Interface entre cfd e sim", que você consome. Este handoff não substitui a spec. Se os dois divergirem, vale a spec, e você para e avisa a orquestradora.

## Onde trabalhar
- Worktree `G:\Dev\Projetos\neural-delta-sim`, na branch `feature/simulacao-aerodinamica-sim`, criada a partir de `feature/simulacao-aerodinamica`.
- Você só cria e altera arquivos dentro de `sim/`, mais o relatório.
- Não toque em `cfd/`, `infra/`, `web/`, `compose.yaml`, `.github/`, `docs/referencias.md`, contratos, README, vitrine, specs nem ADRs. Precisou mudar algum deles, escreva no relatório o que e por quê.
- `git add` só com os caminhos do seu escopo. Não faça push nem PR. A orquestradora junta as branches.
- O hook `Stop` não enxerga o worktree se a sessão nascer na pasta principal. Rode a verificação abaixo você mesmo antes de declarar qualquer coisa pronta.

## Ordem de trabalho
A geometria é a primeira entrega, porque a sessão `cfd` precisa do STL para testar o caso. Assim que o item 1 passar no CA-01 a CA-03, faça commit e avise a orquestradora no relatório parcial.

## Escopo
1. **Gerador de geometria**, pacote novo `neural_delta/geometry/`, com build123d 0.14.0.
   - Monta o carro dentro dos limites da tabela da ADR 0007, nos modos `CORNER_MODE` e `STRAIGHT_MODE`. O mais próximo possível de um carro de 2026, sem traço de equipe real.
   - Cada limite é uma constante com nome, com o artigo do regulamento no nome do teste. Os números vêm do PDF da Section C Issue 21, fora do git, em `G:\Dev\Projetos\neural-delta\data\regulamentos\FIA 2026 F1 Regulations - Section C [Technical] - Iss 21 - 2026-10-19.pdf`. Use só a Issue 21. As outras edições da pasta não valem para esta spec, conforme a ADR 0008. Não invente valor de volume do Apêndice C2: sem o número, pare e pergunte.
   - O que é interpretação do projeto, como perfil das asas, incidência e quanto o modo de reta reduz o flap, fica em constantes com nome, separadas das constantes do regulamento.
   - Versão do gerador numa constante, como `GEOMETRY_VERSION`.
   - Exporta, por modo, para `ND_DATA_DIR/geometry/<versão>/`:
     - `<modo>.stl` em metros, no referencial da FIA do artigo C2.1, com um sólido nomeado por região: `body`, `wheel_front_left`, `wheel_front_right`, `wheel_rear_left` e `wheel_rear_right`;
     - `<modo>.glb` para a web, no referencial do glTF descrito no contrato da cena;
     - `geometry.json` com versão, edição do regulamento, SHA-256 de cada arquivo, área de referência frontal em m², centro e raio de cada roda e eixo de rotação. A sessão `cfd` lê este arquivo, conforme a interface do handoff dela.
   - Comando `neural-delta geometry build`.
2. **Testes de conformidade**, CA-01 a CA-03:
   - um teste do pytest por limite da tabela da ADR 0007, nos dois modos;
   - mesma versão, mesmo hash de STL e de glb, CA-02. Se a exportação gravar data ou outro dado variável, resolva e registre como;
   - sólido válido pelo build123d e STL fechado, com cada aresta compartilhada por exatamente dois triângulos, conferido com NumPy. A auto-interseção é conferida pela sessão `cfd` com `surfaceCheck` e `checkMesh`, e você registra o resultado dela no relatório.
3. **Modelo de forças** no contexto `aero`, por TDD, CA-11. `AeroForceModel` com `dynamic_pressure`, `downforce` e `drag` pela pressão dinâmica, área de referência e coeficiente do modo ativo. A troca de modo leva no máximo 0,4 s, com o tempo como constante com nome e o artigo C3.10.10 e C3.11.6 no teste. O `aero` continua sem conhecer disco, rede, NumPy de arquivo nem build123d.
4. **Pós-processamento**, pacote novo `neural_delta/cfd_results/`, e comando `neural-delta aero postprocess`.
   - Recebe a pasta local do resultado de um modo, já baixada pelo runbook. Não use `boto3`.
   - Registra o arquivo bruto no manifesto de dados, com a URL HTTPS do objeto no S3 como `url`.
   - Verifica a convergência do CA-05: resíduos abaixo de 1e-4 e coeficientes variando menos de 1% nas últimas 500 iterações. Gera um relatório em texto com os números.
   - Compara duas malhas para o CA-06, com diferença máxima de 5% nos coeficientes.
   - Confere o CA-10: o modo de reta tem menos arrasto e menos carga aerodinâmica.
   - Registra cada execução de CFD no MLflow, CA-12, com os campos da ADR 0010 mais `nd.geometry_version`, `nd.aero.mode`, `nd.cfd.mesh_cell_count` e `nd.cfd.openfoam_version`. A CFD não tem semente. Registre como resolveu o campo obrigatório `seed` e por quê.
5. **Exportação da cena**, comando `neural-delta aero scene --output <pasta>`.
   - Gera `scene.json` e um `.glb` por modo, no formato de `docs/contratos/aero-scene.schema.json`, sem nada fora do contrato.
   - O glb de cada modo leva o coeficiente de pressão por vértice no atributo `_PRESSURE_COEFFICIENT`. Os valores vêm da superfície da CFD, levados aos vértices do glb pelo vizinho mais próximo.
   - `force_curve` calculado pelo `AeroForceModel`, de 0 a 100 m/s, em passo constante com nome.
   - Linhas de corrente e esteira reduzidas para que todos os arquivos somem no máximo 10 MB, CA-14. O limite e a quantidade de linhas ficam em constantes com nome.
   - Teste que valida a saída contra o schema com `jsonschema` e confere o que o schema não expressa: três coordenadas por ponto, `rows` vezes `columns` valores na esteira e o hash de cada glb.
   - A saída final em `web/public/aero/` é gerada pela orquestradora depois da CFD real. Você não escreve em `web/`.
6. **Contratos de arquitetura** no `pyproject.toml`: `geometry` e `cfd_results` não são importados por `track`, `vehicle`, `aero` e `driving`, e `build123d`, `OCP` e `scipy` entram na lista proibida do domínio.

## Interface com a sessão cfd
Enquanto não houver resultado real, use a saída de exemplo que a sessão `cfd` grava em `cfd/sample-output/`, de um caso de malha grossa rodado localmente. Ela chega pela branch integrada. Até lá, monte nos testes uma saída sintética mínima no mesmo formato, gerada no próprio teste.

## Dependências permitidas
`build123d` 0.14.0, que traz o `cadquery-ocp-novtk`; `numpy`; `scipy`, só para o vizinho mais próximo; `pygltflib`, para escrever o glb com atributo próprio, se a exportação do build123d não aceitar atributo extra; `jsonschema`, que já existe no desenvolvimento. Qualquer outra, pare e consulte a orquestradora. Consulte o Context7 na versão que vai fixar antes de usar cada uma.

## Regras que valem aqui
- Seções 4, 8, 14, 19 e 20 do `AGENTS.md`. Sem comentário, sem docstring, sem número mágico, nomes do glossário.
- `pyright` strict, `ruff` com 120 colunas. Supressão por linha só onde a biblioteca não tem tipo, com o motivo no relatório. O build123d e o OCP podem precisar de stubs: veja o extra `stubs` do build123d antes de suprimir.
- Teste nunca escreve no `data/` real. Use `tmp_path`.
- Marcador `integration` para o que usa o MLflow com SQLite de verdade.

## Critérios de aceite cobertos
| Id | O que você entrega |
|---|---|
| CA-01 | Teste por limite, nos dois modos |
| CA-02 | Teste de hash repetido |
| CA-03 | Parte: sólido válido e STL fechado. A auto-interseção vem da sessão `cfd` |
| CA-05, CA-06, CA-10 | Verificações do pós-processamento, testadas com saída sintética. A execução real é da orquestradora |
| CA-11 | Testes do `AeroForceModel` |
| CA-12 | Teste de integração do registro da execução de CFD |
| CA-14 | Parte: teste da exportação contra o schema e do limite de 10 MB |

## Verificação
Em `sim/`:
```
uv sync --locked
uv run ruff check .
uv run ruff format --check .
uv run pyright
uv run pytest
```
E `docker build -t neural-delta-sim sim`, porque a imagem do compose passa a levar o build123d.

## Relatório
Feche em `docs/relatorio-0.2.0-sim.md` com: o que foi feito por pacote; versão fixada de cada dependência com a documentação consultada; cada critério com o comando e a saída; desvios e motivo; linhas prontas para `docs/referencias.md`; o que ficou em aberto.
