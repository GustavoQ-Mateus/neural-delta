# Relatório 0.3.0, sim

Spec: `docs/specs/spec-v0.3.0.md`
Branch: `feature/interlagos-sim`, a partir do commit `742571a`
Worktree: `.worktrees/interlagos-sim`
Verificado em: Windows 11, Python 3.14.10, uv 0.13.14, em 2026-12-23
Último commit de código: `1caa267`. A execução final com dado real usou o commit `9441686`, que só muda o modelo de ameaças, com a árvore limpa

## O que foi feito
- O manifesto de dados registra temporada, evento e sessão, e `web/public/track/` saiu do git.
- `track/track.py`: `Track` só com NumPy, com bordas, largura, distância, curvatura com sinal e projeção em segmento.
- `telemetry`: download com limites, leitura validada do OpenF1 e do racetrack-database, escolha da volta, alinhamento, volta de referência e exportação para a web.
- `aero/demand.py`: conta pura do diagnóstico. A leitura do `scene.json`, o relatório e o MLflow ficam em `cli/`.
- Comandos novos: `neural-delta data fetch interlagos-2026`, `neural-delta track export` e `neural-delta aero demand`.
- Modelo de ameaças com A-27 a A-31 e a extensão da A-08. Termo `AeroDemand` no glossário, com aprovação da orquestradora.
- Nenhuma dependência nova. `uv.lock` e `pyproject.toml` não mudaram.

Verificação do estado final, a partir de `sim/`:

| Comando | Resultado |
|---|---|
| `uv sync --locked` | `Checked 149 packages`, sem mudança no lock |
| `uv run ruff check .` | `All checks passed!` |
| `uv run ruff format --check .` | `99 files already formatted` |
| `uv run pyright` | `0 errors, 0 warnings, 0 informations` |
| `uv run pytest` | `427 passed, 1 warning`. Eram 311 antes da spec. O aviso é o `SADeprecationWarning` do `mlflow`, que já existia |

No CI do PR #11, em Linux, os 15 checks passaram no commit `da69ebd`. O `lint-test` da `sim` deu `427 passed, 15 warnings`, com os avisos a mais vindos de dependências, e o `imagem-sim` construiu e verificou a imagem Docker.

## Critérios de aceite
| Id | Resultado | Como foi verificado |
|---|---|---|
| CA-01 | Verificado | Dado real numa pasta vazia: 8 arquivos sem conta, manifesto válido no contrato, fonte, URL, licença, data e hash em todos, e temporada, evento e sessão nos 6 do OpenF1. Uma segunda execução do zero com o código final baixou os mesmos 8 hashes. Versão dos dados `3f8b68cb4394ff87b3cc7aeb4456be1737df5f192068f287fa9def5cc4479e6d`. Teste com servidor falso |
| CA-02 | Verificado | Com dado real, a segunda execução deu 8 `file_kept` e nenhum download. Testes: nenhuma requisição, e arquivo alterado recusado com o caminho antes de qualquer requisição |
| CA-03 | Verificado | Um caso por falha: tempo esgotado, 429, 500, 400, 404, lista vazia, corpo vazio, grande demais declarado e durante a leitura, resposta cortada, não JSON, campo ausente, valor fora da faixa, redirecionamento para outro host e CSV errado. Código de saída 7 com `code` por causa no log, sem arquivo nem entrada no manifesto |
| CA-04 | Verificado | Círculo de raio 100 m nos dois sentidos, larguras diferentes em cada lado: comprimento, curvatura e largura com até 0,5% |
| CA-05 | Verificado | Dado real: 4304,6 m, maior passo de 5,22 m, contando o de fechamento, 0 cruzamentos de borda, largura de 8,93 a 17,89 m |
| CA-06 | Verificado | Dado real: volta 13 do treino livre 2, 70,763 s, pneu macio, não anulada, setores 18,315 + 36,460 + 15,988 = 70,763. O início da volta seguinte fica 70,796 s depois, 33 ms além da duração. A linha de chegada cai a 0,6 m do primeiro ponto do racetrack-database. Teste com volta anulada mais rápida |
| CA-07 | Verificado | Dado real, escala 1: mediana de 2,58 m (limite 3) e percentil 95 de 6,58 m (limite 7). Teste com volta sintética: transformação conhecida recuperada com deslocamento de até 0,1 m, com rotações de 0,003, 0,4, pi - 0,05 e -2 rad |
| CA-08 | Verificado | Dado real: integral da velocidade 4232,9 m. Linha central 4304,6 m, diferença de -1,665%. Linha calculada 4233,1 m, diferença de -0,004% (limite 1%) |
| CA-09 | Verificado | Testes nos dois canais: 0,5 s não marca, 0,51 e 1,0 s marcam, acima de 1,0 s recusa. No dado real as maiores falhas são 0,88 s nos dados do carro e 0,82 s na posição |
| CA-10 | Verificado | Dado real, execução `aee2dd543a5b4d6cb92947db9f0e44c3` no MLflow, experimento `aero-demand`, com `nd.git_dirty` falso e o relatório como artefato. Tabela abaixo. Teste com caso calculado à mão: raio 100 m a 50 m/s, atrito 1,84411 e 120 kW na reta |
| CA-11 | Verificado só na parte da `sim` | `lap.json` real e sintético válidos no contrato, sem nome, número, sigla nem equipe, e sem posição do carro. A parte do Vitest é da `web` |
| CA-12 | Verificado | Teste de arquivo rastreado e de `git check-ignore` em `data/` e `web/public/track/`. `git ls-files data web/public/track` vazio depois da exportação real |
| CA-17 | Verificado | `import-linter` com os 3 contratos mantidos, e casos que quebram o contrato ao importar `scipy`, `torch`, `urllib` e `pathlib` em `track` |

CA-13 a CA-16 são da `web`.

### Observações do alinhamento
- **8,2% das amostras de posição caem fora das bordas.** Não quer dizer carro fora da pista. A posição pública é uma linha fixa, igual para todos os pilotos (ADR 0012), que não segue o traçado nem a linha central. O percentil 95 de 6,58 m é maior que a meia largura em parte da pista.
- **Defasagem entre posição e dados do carro: não corrigida.**

| Medida | Defasagem | Resíduo |
|---|---|---|
| Distância projetada na linha central contra a integral da velocidade, que é a do comando | -0,05 s | 7,7 m |
| Comprimento da própria posição contra a integral, em roteiro descartável | -0,03 s | 4,3 m |

  Sinal negativo é posição adiantada em relação aos dados do carro. As duas são bem menores que o intervalo de amostragem, de 0,24 s, e o resíduo quase não muda entre -0,03 e 0 s (4,31 contra 4,35 m), então não se distingue de zero. A 332 km/h, 0,05 s são 4,6 m. O resíduo maior da primeira vem da geometria: a razão entre a linha central e o caminho do carro muda de curva para curva.
- **Distância:** nenhuma amostra de posição deixou de avançar, então não há regra para posição repetida. Se acontecer, a volta é recusada com o número de amostras e o instante.
- **Fechamento:** no instante final da volta a distância passa 1,11 m do comprimento da linha central.
- **Trechos com falha acima de 0,5 s na volta:** dados do carro em 1088 a 1161, 1886 a 1943 e 3200 a 3234 m. Posição em 1092 a 1148 e 1890 a 1946 m. São 17 das 431 amostras exportadas.

### Diagnóstico da aerodinâmica
Suposições, como saem no comando:
- Volta de 70,763 s, pneu macio, treino livre 2. Combustível, modo de motor e vácuo desconhecidos.
- Massa de 800 kg: 724 kg do artigo C4.1 e **76 kg supostos** para pneus e combustível, sem fonte consultada.
- Ar seco a 925,5 mbar e 20,0 °C, medianas da sessão: 1,0998 kg/m³.
- Geometria 1.0.2, área de referência 1,365188 m², CL·A de 0,392 m² no modo de curva nas curvas, e modo de reta na reta.
- Carro de referência com CL·A de 4,5 m², de Katz (2006).
- Curvatura da linha de curvatura mínima, calculada, e não do traçado do piloto, com média móvel de 21 m.
- Curva é um trecho da linha, de um só lado, com aceleração lateral de pelo menos 2 g por pelo menos 20 m. A numeração não é a oficial do circuito.
- Só a demanda lateral em pista plana. Ficam de fora frenagem, tração, inclinação e relevo.

`mu` é o atrito que o pneu precisaria ter. Distâncias em metros a partir da chegada. `mu` é o pico do trecho, e `lento` é o ponto de menor velocidade do mesmo trecho.

| # | De | Até | Pico em | km/h | Raio m | g | Carga N | mu | Ref. N | mu ref. | mu 11 m | mu 43 m | km/h lento | mu lento | mu ref. lento | Falha |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 268 | 384 | 290 | 190 | 113 | 2,50 | 599 | 2,32 | 6875 | 1,33 | 2,37 | 2,28 | 109 | 2,01 | 1,60 | |
| 2 | 434 | 493 | 465 | 159 | 48 | 4,16 | 421 | 3,94 | 4831 | 2,57 | 4,16 | 3,48 | 146 | 1,98 | 1,36 | |
| 3 | 533 | 760 | 640 | 245 | 113 | 4,17 | 996 | 3,70 | 11421 | 1,70 | 3,75 | 3,57 | 202 | 1,89 | 1,03 | |
| 4 | 1353 | 1485 | 1417 | 173 | 60 | 3,91 | 497 | 3,68 | 5696 | 2,26 | 3,83 | 3,41 | 162 | 2,31 | 1,49 | |
| 5 | 1527 | 1673 | 1568 | 237 | 157 | 2,82 | 936 | 2,52 | 10733 | 1,19 | 2,64 | 2,29 | 211 | 1,84 | 0,97 | |
| 6 | 1956 | 2221 | 2032 | 223 | 80 | 4,93 | 831 | 4,46 | 9532 | 2,23 | 4,85 | 4,03 | 208 | 2,83 | 1,50 | |
| 7 | 2283 | 2345 | 2326 | 113 | 35 | 2,82 | 211 | 2,75 | 2425 | 2,15 | 2,83 | 2,58 | 97 | 2,01 | 1,67 | |
| 8 | 2421 | 2499 | 2455 | 116 | 31 | 3,38 | 225 | 3,28 | 2582 | 2,54 | 3,37 | 3,00 | 111 | 2,56 | 2,02 | |
| 9 | 2651 | 2686 | 2665 | 203 | 134 | 2,42 | 685 | 2,22 | 7855 | 1,21 | 2,26 | 2,16 | 169 | 1,89 | 1,18 | |
| 10 | 2697 | 2779 | 2737 | 111 | 34 | 2,82 | 204 | 2,75 | 2338 | 2,17 | 2,85 | 2,53 | 88 | 1,97 | 1,69 | |
| 11 | 2890 | 3085 | 3015 | 240 | 97 | 4,69 | 959 | 4,18 | 10999 | 1,95 | 4,25 | 4,00 | 191 | 1,90 | 1,08 | |
| 12 | 3216 | 3281 | 3255 | 127 | 48 | 2,62 | 268 | 2,53 | 3074 | 1,88 | 2,55 | 2,40 | 116 | 1,95 | 1,51 | sim |
| 13 | 3580 | 3733 | 3667 | 286 | 223 | 2,89 | 1366 | 2,46 | 15664 | 0,97 | 2,55 | 2,31 | 273 | 1,73 | 0,71 | |

Maior `mu` da linha fora desses trechos: 1,95.

Reta: na maior velocidade medida, 332 km/h, arrasto de 4486 N e potência de arrasto de 414 kW.

**Sensibilidade à suavização da curvatura.** Com metade (11 m), o `mu` de pico muda de +0,02 a +0,39. Com o dobro (43 m), de -0,46 a -0,04. O maior efeito é nos trechos 2 e 6. As janelas efetivas são de 11, 21 e 43 m, porque a média usa um número ímpar de amostras de 1 m.

**Sensibilidade à posição da velocidade**, em roteiro descartável, deslocando a velocidade 10 m para cada lado, o que cobre a defasagem e o resíduo da projeção, e mantendo os mesmos 13 trechos. O `mu` de pico muda de -0,28 a +0,47. Os maiores aumentos são nos trechos 1, 7 e 10, com +0,47.

**Como ler.** O pico é uma estimativa pelo lado de cima. A linha calculada não é o traçado do piloto, e o ponto de maior exigência junta a curvatura dela com a velocidade de outro caminho. Isso aparece no `mu` de referência acima de 2 nas curvas lentas, que o carro real fez, e na diferença entre o pico e o ponto mais lento. Nada foi ajustado para os números parecerem melhores. A conclusão da spec não depende disso: nas curvas feitas acima de 220 km/h (trechos 3, 5, 6, 11 e 13), o carro do projeto pediria de 2,46 a 4,46, contra 0,97 a 2,23 com a carga de referência. Nas retas o arrasto é plausível.

## Desvios do handoff e decisões tomadas
- **Regra de curva.** O plano usava raio abaixo de 200 m. Isso escondia um trecho a 286 km/h, de raio 223 m, que pede 2,46, mais que curvas listadas. A regra passou a ser aceleração lateral de 2 g. Com raio de 200 m eram 11 trechos e sobrava 2,46 de fora. Com 1,5 g são 12 e sobra 1,46, mas os trechos 4 e 5 viram um só, e o 9 e o 10 também. Com 2 g são 13 e sobra 1,95. Com 2,5 g são 11 e sobra 2,53.
- **Coluna do ponto mais lento** no relatório do `aero demand`, além do que a spec pede.
- **Tipo de execução `analysis`** em `platform/experiments.py`, que aceita semente `none` como a CFD. Os outros campos da ADR 0010 continuam obrigatórios. `ActiveRun` ganhou `log_text`.
- **Códigos de saída.** 7 para falha de download. 4 para arquivo alterado, manifesto inválido ou dado não baixado. 5 para volta recusada, dado mal formado ou cena inválida.
- **Volta fixada.** A volta sai da regra e é conferida contra a volta 13 e 70,763 s, no download e de novo na leitura. Se a fonte mudar, o comando recusa e diz para qual volta o dado aponta.
- **Alinhamento em duas etapas.** Os 12 ângulos iniciais são avaliados com uma amostra em cada seis, e o melhor é ajustado com todas. Com dado real, a construção da volta caiu de 12,07 s para 1,62 s, com mediana e percentil 95 iguais até a sexta casa.
- **Linha de chegada** a menos de 1 cm de um vértice usa o vértice, para a distância continuar estritamente crescente depois de arredondada.
- **Intervalo de 2 s** vale para todas as requisições, inclusive as do GitHub, o que respeita os dois limites do OpenF1.
- **Arquivos de um download interrompido** que existem sem entrada no manifesto são baixados de novo.
- **Data local** por fuso fixo de -03:00. O endpoint de sessões não é baixado, porque a spec não o lista.
- **Amostras no `data/`.** Antes de escrever o código, baixei uma amostra para `data/probe/`, para ver o formato. Para repetir o CA-01 no estado final, usei `data/verify/`. As duas pastas foram apagadas.

## O que não foi verificado
- **CA-11 no Vitest** e CA-13 a CA-16, que são da `web`.
- **Volta reintegrada.** A sessão não tem mensagem de reintegração. A leitura foi escrita para um formato suposto, com `REINSTATED`, carro e volta, e testada só com ele. Se vier sem carro ou volta, a escolha para com erro.
- **`Retry-After`** do OpenF1 não é lido. A espera é a do backoff, e nenhum 429 apareceu.
- **Massa dos pneus.** Não procurei fonte pública para a massa nominal. Os 76 kg são suposição.
- A defasagem pelo comprimento da posição e a sensibilidade de 10 m foram medidas em roteiro fora do repositório, e não saem de nenhum comando.

## Linhas para `docs/referencias.md`
| Item | Onde é usado | Referência pública | Licença | Consultado em |
|---|---|---|---|---|
| SciPy 1.18.1, `optimize.least_squares` | Spec 0.3.0, alinhamento da posição com a pista em `sim/src/neural_delta/telemetry/alignment.py`. A página consultada é a da versão 1.18.0 | https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.least_squares.html | BSD-3-Clause | 2026-12-23 |
| Curvatura de Menger, pelo círculo que passa por três pontos | Spec 0.3.0, curvatura em `sim/src/neural_delta/track/track.py` | https://en.wikipedia.org/wiki/Menger_curvature | CC BY-SA 4.0 | 2026-12-23 |
| Constante específica do ar seco, 287,05 J/(kg·K) | Spec 0.3.0, densidade do ar em `sim/src/neural_delta/aero/demand.py`. A página dá 287,0500676 | https://en.wikipedia.org/wiki/Density_of_air | CC BY-SA 4.0 | 2026-12-23 |
| Gravidade padrão, 9,80665 m/s², valor exato do CODATA | Spec 0.3.0, peso e aceleração em g em `sim/src/neural_delta/aero/demand.py` | https://physics.nist.gov/cgi-bin/cuu/Value?gn | Publicação do NIST, só citação | 2026-12-23 |
| Katz (2006), CL·A de cerca de 4,5 m² | Linha já existente. Acrescentar o uso como carro de referência no `aero demand` da spec 0.3.0 | https://doi.org/10.1146/annurev.fluid.38.050304.092016 | Artigo publicado, só citação | 2026-12-23 |

## Pendências para o autor ou para a orquestradora
- **Spec:** a linha calculada mede 4233,1 m fechada, e a spec cita 4232,4 m. A orquestradora corrige.
- **CA-13:** o `lap.json` real está em `web/public/track/lap.json` desta worktree, fora do git. A `web` precisa dos comandos da `sim` na `main` para gerar o dela.
- **ADR da carga aerodinâmica, na 0.4.0:** a tabela acima é a base, com as ressalvas sobre o pico.
- **Contrato:** continua na 1.0.0, sem curvas numeradas nem tempo por amostra, como combinado.
- **`README` e vitrine** não foram tocados. Os três comandos novos precisam entrar no fechamento.
