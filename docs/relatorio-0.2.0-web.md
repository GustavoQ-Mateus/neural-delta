# Relatório, web, spec 0.2.0

Sessão implementadora de `web/`, branch `feature/simulacao-aerodinamica-web`. Sem push e sem PR.

## Resumo
A página `/[locale]/aero/` está implementada e foi vista no navegador nos dois temas e nos dois idiomas. Com a cena real em `web/public/aero/` (commit `0422c9a`), o CA-14 passou, o CA-13 foi medido de novo com a máquina sem carga e os prints do CA-15 estão em `docs/midia/`. Resultado de cada um nas seções abaixo. Depois disso o enquadramento da câmera foi corrigido (seção "Enquadramento da câmera"); o CA-13 foi repetido sem carga e passa. A razão entre carga e arrasto está em "Cena real, o que se vê na tela".

## Atenção antes de tudo: o `.gitignore` da raiz escondia código
A regra `data/` da linha 7 do `.gitignore` da raiz ignorava `web/src/aero/data/`. Os oito arquivos do módulo de dados, com a validação do contrato, ficaram fora dos primeiros commits sem nenhum aviso, e o `git status` aparecia limpo. A branch commitada até `4a3533a` não compila sozinha.

Correção dentro do meu escopo: `!src/aero/data/` em `web/.gitignore` e o módulo commitado em `a3361ff`. O merge por squash apaga o intervalo quebrado.

Decisão da orquestradora: manter a regra `data/` do `.gitignore` da raiz e a negação `!src/aero/data/` em `web/.gitignore`. Nada muda na raiz.

Fica como cuidado para quem mexer em `sim/` e `cfd/`: conferir com `git status --ignored` se alguma pasta de código chamada `data`, `cache`, `runs`, `build`, `dist` ou `bin` está sendo ignorada sem aviso.

## O que foi feito, por arquivo

### Configuração
| Arquivo | O que mudou |
|---|---|
| `web/package.json`, `web/package-lock.json` | `three`, `@types/three`, `@react-three/fiber` e `ajv`, com versão fixa. Lockfile gerado no Node 26.14.0 |
| `web/next.config.ts` | `transpilePackages: ["three"]` |
| `web/.prettierignore` | Cópia do schema fora do Prettier, para continuar igual byte a byte ao contrato |
| `web/.gitignore` | Exceção para `src/aero/data/` |

### Dados, `web/src/aero/data/`
| Arquivo | O que faz |
|---|---|
| `aero-scene.schema.json` | Cópia do contrato. Nunca editada à mão |
| `scene-types.ts` | Tipos escritos à mão |
| `validate-scene.ts` | Ajv 2020-12 mais o que o schema não expressa: três coordenadas por razão de velocidade, `rows` vezes `columns` na esteira, faixas crescentes, mínimo de pressão até o máximo e velocidades crescentes no `force_curve` |
| `load-scene.ts` | Baixa `scene.json` e os glb, e separa os erros em ausente, inacessível, inválido e geometria |
| `contract.test.ts` | Cópia igual ao contrato e tipos iguais às propriedades do schema |
| `validate-scene.test.ts`, `load-scene.test.ts` | Casos válidos e inválidos, com os glb lidos pelo `GLTFLoader` real |
| `published-scene.test.ts` | CA-14 |

O `GLTFLoader` do three 0.187.0 passa atributo próprio para minúsculas: `_PRESSURE_COEFFICIENT` chega como `_pressure_coefficient`. Conferido no código instalado, em `addPrimitiveAttributes`.

### Fixture, `web/src/aero/fixtures/test-fixture-scene.ts`
Gerador da cena sintética, marcada como dado de teste no nome e na proveniência, com tudo em `origin: "illustration"`. Recusa gravar dentro de `web/public`.

```
node src/aero/fixtures/test-fixture-scene.ts <pasta-fora-do-repo> [--stress]
```
A versão `--stress` soma 9.536.122 bytes, perto do teto do CA-14.

### Regras puras, `web/src/aero/model/`
`force-curve.ts` (interpolação e faixa do controle), `mode-transition.ts` (avanço e suavização da troca), `color-bands.ts` (faixas de velocidade e de Cp), `streamline-segments.ts` (traços e opacidade das linhas), `camera-framing.ts` (enquadramento) e `arrow-layout.ts` (tamanho das setas e separação dos rótulos). Cada um com teste.

### Cena, `web/src/aero/scene/`
Carro com Cp em faixas e isolinhas, linhas de corrente tracejadas com `LineSegments2`, plano da esteira, setas, rótulos HTML projetados sem renderizar o React a cada quadro, `OrbitControls` com teclado, redesenho após perda de contexto WebGL e a marca `aero-first-frame`.

### Tela
| Arquivo | O que faz |
|---|---|
| `web/src/aero/ui/*` | Estados de carregando, erro e sucesso, controles de modo e velocidade, forças, duas legendas, avisos de ilustração e estilos |
| `web/src/app/[locale]/aero/page.tsx` | Página estática |
| `web/src/app/[locale]/page.tsx` | Link para a aerodinâmica |
| `web/src/app/globals.css` | Tokens novos, nos dois temas |
| `web/messages/en.json`, `pt-BR.json` | Namespace `Aero` |

## Versões e documentação consultada
| Pacote | Versão | Consulta |
|---|---|---|
| `three` | 0.187.0 | Context7 `/mrdoob/three.js`: `GLTFLoader`, `OrbitControls`, `Line2` e `LineMaterial`. Código instalado em `node_modules` |
| `@types/three` | 0.187.0 | Pacote instalado |
| `@react-three/fiber` | 9.8.2 | Context7 `/pmndrs/react-three-fiber`: `Canvas`, `frameloop`, `invalidate`, `useFrame` |
| `ajv` | 8.20.0 | Context7 `/ajv-validator/ajv`: `Ajv2020` e a opção `formats` |
| `next-intl` | 4.17.1 | Context7 `/amannn/next-intl`: provider no servidor com um namespace só |

## Verificação
Os seis comandos no Node 26.14.0, na imagem `node:26.14.0-trixie-slim` fixada por digest, sobre um `git archive` do commit `914f1f3` com `web/` e `docs/contratos/`. Saída resumida:

| Comando | Resultado |
|---|---|
| `npm ci` | 414 pacotes. Avisos de peer do ESLint 10 com os plugins do `eslint-config-next` e de scripts de instalação, em pacotes que não foram adicionados aqui |
| `npm run lint` | sem apontamentos |
| `npx prettier --check .` | `All matched files use Prettier code style!` |
| `npx tsc --noEmit` | código 0 |
| `npm test` | 12 arquivos, 103 testes passaram, 5 pulados (os do CA-14, abaixo) |
| `npm run build` | 7 páginas estáticas, com `/en/aero` e `/pt-BR/aero` |

Uma rodada anterior, no commit `a3361ff`, falhou em `npm test`: o teste que gera a fixture pesada levou 5,26 s, acima do limite padrão de 5 s, com a máquina carregada. Ele leva de 0,4 a 0,6 s em condição normal. Recebeu limite próprio de 30 s em `914f1f3`.

Segunda rodada, com a cena real, sobre um `git archive` do commit `0422c9a` (`web/` e `docs/contratos/`), no mesmo contêiner `node:26.14.0-trixie-slim` fixado por digest:

| Comando | Resultado |
|---|---|
| `npm ci` | sem erro |
| `npm run lint` | sem apontamentos |
| `npx prettier --check .` | **falhou em `public/aero/scene.json`**. É arquivo gerado, que precisa ficar igual ao que o gerador escreve. Corrigido em `ced2d8f` com `public/aero/` no `web/.prettierignore`. Depois da correção, `All matched files use Prettier code style!`, conferido no Node 24.14.0 da máquina e não no contêiner |
| `npx tsc --noEmit` | código 0 |
| `npm test` | 12 arquivos, **108 testes passaram, nenhum pulado**, incluindo os 6 de `published-scene.test.ts` |
| `npm run build` | 7 páginas estáticas, com `/en/aero` e `/pt-BR/aero` |

Terceira rodada, depois do novo enquadramento, sobre o commit `cd8d5ba` no mesmo contêiner: lint sem apontamentos, `All matched files use Prettier code style!`, `tsc` com código 0, 12 arquivos e 114 testes passando e build com `/en/aero` e `/pt-BR/aero`. Na máquina, o Vitest falha em todos os arquivos se a pasta vier como `g:` minúsculo, que é como o hook `quick_check.py` a recebe nesta sessão; com `G:` passa.

O teste do contrato lê `docs/contratos/`, então precisa do repositório, e não roda dentro do contêiner `web` do compose, que só monta `web/`.

`grep -rilE 'test.?fixture' web/out` não encontra nenhum arquivo: a fixture não vai para o site.

## Critérios de aceite

### CA-13, desempenho, cena real
Medido de novo em 2026-12-10, sobre o build de produção do commit `0422c9a` servido por um servidor estático local (`web/out`, sem compressão), no Chrome 158.0.8127.110 com perfil temporário e a GPU `Intel(R) UHD Graphics 630` (confirmada por `WEBGL_debug_renderer_info`). Cena real de 6.099.267 bytes, a de maior malha em curva (5.892.130 células) e a reta da malha standard.

**Máquina sem carga, conferida no início e antes de cada série:** uso de CPU entre 4% e 20%, nenhum contêiner de CFD (só o `buildx_buildkit_default`, parado), só o VS Code e os servidores MCP abertos. A RAM livre era de 3,2 GB de 15,9 GB, mais que os 0,6 GB da medição anterior, mas não é uma máquina vazia.

**Mesma ressalva de antes: a tela física é 1366x768 a 59 Hz.** O 1920x1080 vem da emulação de métricas do DevTools, com o canvas em 1560x983. O teto de quadros é o da tela, 59 a 60.

Método: scripts CDP que ficam fora do repositório. O fps vem de `requestAnimationFrame` por 10 s, com a média de quadros pelo tempo total e o percentil 99 do intervalo entre quadros. O tempo até interativo é a marca `aero-first-frame`, contada desde o início da navegação, com o cache desligado.

Tentativa descartada: a primeira série de 3 execuções teve uma com 24,7 fps e um único quadro parado por vários segundos, e a série seguinte travou no meio. Atribuo à janela do Chrome ter sido coberta por outra, o que suspende o `requestAnimationFrame`. Isso não foi confirmado. Reiniciei o Chrome com `--disable-backgrounding-occluded-windows`, `--disable-renderer-backgrounding`, `--disable-background-timer-throttling` e `--disable-features=CalculateNativeWinOcclusion` e refiz tudo. Os números abaixo são só da série válida, 10 execuções em dois lotes de 5.

| Situação | fps nas 10 execuções | p99 do quadro |
|---|---|---|
| Linhas animando | 59,8 em 8 execuções e 59,6 em 2 | 16,9 a 17,0 ms |
| Trocando de modo a cada 500 ms | 59,8 em 8 execuções, 59,6 em 1 e **56,9 em 1** | 16,9 a 17,1 ms em 9 execuções e **33,5 ms em 1** |

Com as linhas animando, o maior intervalo entre quadros foi de 17,1 ms em 8 execuções e de 33,5 e 46,9 ms nas outras 2, um quadro perdido em cada uma.

A execução com 56,9 fps na troca de modo teve 26 quadros acima de 25 ms (4,4% dos quadros) e o maior intervalo em 50,3 ms. Foi uma de 10, não se repetiu, e a troca a cada 500 ms é um teste mais duro que o uso real. O critério pede 60 quadros por segundo na cena, e a cena parada ou com as linhas animando ficou em 59,6 a 59,8, o teto da tela.

Tempo até o primeiro quadro da cena (marca `aero-first-frame`):

| Rede | Resultado |
|---|---|
| Local, sem limite, 10 execuções | de 0,48 a 0,70 s, mediana 0,50 s |
| 50 Mbit/s, sem latência e sem compressão, 17 execuções | de 2,32 a 2,63 s, mediana 2,53 s, **nenhuma passou de 3 s** |

A folga no pior caso é de 0,37 s. Só os 6,1 MB da cena levam cerca de 1 s a 50 Mbit/s, e o resto do tempo é JavaScript, leitura dos glb e o primeiro desenho.

**Resultado: CA-13 passa.** O 1920x1080 é emulado e a medição em tela 1080p de verdade continua por fazer.

Medição anterior, com a fixture. Ambiente: Chrome 158.0.8127.108 com perfil temporário, build de produção servido localmente, `Intel(R) UHD Graphics 630` confirmada por `WEBGL_debug_renderer_info`, fixture `--stress`.

**Ressalva: a tela física desta máquina é 1366x768, a 59 Hz.** O 1920x1080 foi obtido pela emulação de métricas do DevTools, com o canvas em 1560x983. Não é uma medição numa tela 1080p de verdade.

Quadros por segundo, três execuções de 10 s:

| Situação | fps | p99 do quadro |
|---|---|---|
| Linhas animando | 57,3, 59,8 e 59,7 | 20,5, 19,2 e 21,0 ms |
| Trocando de modo a cada 500 ms | 59,8, 59,4 e 59,5 | 19,4, 19,2 e 19,3 ms |

Tempo até o primeiro quadro da cena (marca `aero-first-frame`):

| Rede | Resultado |
|---|---|
| Local, sem limite | 0,89 a 1,18 s |
| 50 Mbit/s, sem compressão e sem latência, 17 execuções | mediana 2,40 s, de 2,28 a 3,14 s |

**Duas das 17 execuções passaram de 3 s (3,10 e 3,14 s).** A máquina estava carregada: logo depois, havia 0,6 GB de RAM livre de 15,9 GB, com uma CFD rodando em outro contêiner. Não dá para afirmar que o critério passa com folga. Testei um `preload` do `scene.json` e descartei, porque a mediana não mudou: o limite é a banda. Medir de novo com a cena real, com a máquina ociosa.

#### Série curta depois do novo enquadramento
2026-12-13, sobre o build com o novo enquadramento. A máquina **não estava sem carga**: Opera, Spotify e VS Code abertos, CPU entre 26% e 65%, 2,9 GB de RAM livre.

- fps, 5 execuções de 10 s: 59,7 a 59,8 com as linhas animando e também na troca de modo, p99 de 16,9 a 17,1 ms.
- Primeiro quadro sem limite de rede: 0,56 a 0,64 s.
- Primeiro quadro a 50 Mbit/s: **4 de 9 execuções passaram de 3 s** (3,05 a 3,08 s, mediana 3,00 s).
- Para separar código de carga, medi alternando o build anterior (`84cb710`) e o novo, 8 vezes cada: anterior de 2,44 a 3,09 s, novo de 2,47 a 3,13 s. Não há diferença atribuível à mudança.

Os fps continuam dentro do critério. O limite de 3 s **não se confirma nesta rodada**, por causa da carga; a última medição sem carga (2,32 a 2,63 s) é de antes do enquadramento. Vale repetir com a máquina ociosa.

#### Repetição sem carga, depois do novo enquadramento
2026-12-13, build de produção do código de `cd8d5ba`, com o autor tendo fechado os outros programas (só o VS Code aberto, Docker Desktop desligado). Mesma metodologia e a mesma tela física de 1366x768 com 1920x1080 emulado. Carga, medida no início e antes de cada série: CPU entre 10% e 35%, 5,6 a 6 GB de RAM livre, e como maiores consumidores os processos do VS Code e, entre as séries, o próprio Chrome da medição.

- Primeiro quadro a 50 Mbit/s, 17 execuções: **2,53 a 2,93 s, mediana 2,74 s, nenhuma acima de 3 s**.
- fps, 5 execuções de 10 s: 59,8 em todas, com as linhas animando e na troca de modo, p99 de 16,9 ms e maior intervalo de 17,4 ms.
- Primeiro quadro sem limite de rede: 0,50 a 0,53 s.

**Resultado: CA-13 passa.** A folga no tempo até interativo é pequena, 0,07 s no pior caso, menor que os 0,37 s da medição anterior ao enquadramento. A comparação alternada entre o build anterior e o novo não mostrou diferença, mas foi feita com carga; nada foi isolado sobre a origem dessa variação entre sessões.

#### Correções do code review

- O apontamento de que a textura da esteira (61x38) falharia no WebGL não se confirmou: no navegador o envio sai com `UNPACK_ALIGNMENT` 1 (padrão do `DataTexture` do three) e sem erro, e as isolinhas aparecem. O mesmo envio com alinhamento 4 dá `INVALID_OPERATION`. Sem mudança no código.
- Cada `glb` agora é conferido contra o `sha256` de `scene.json` antes de ser lido (`a0ea0f7`). O digest leva de 7,4 a 8,3 ms por carro. Série alternada a 50 Mbit/s, 10 execuções de cada build, máquina sem carga: antes de 2,17 a 2,53 s (mediana 2,22 s), depois de 2,17 a 2,66 s (mediana 2,27 s), nenhuma acima de 3 s. A diferença fica dentro da variação entre execuções.
- Repetição sobre o build de `a0ea0f7`, sem Docker, mas com Opera, Spotify e Discord abertos além do VS Code (CPU entre 18% e 56% antes das séries): primeiro quadro a 50 Mbit/s, 17 execuções, de 2,45 a 3,13 s, mediana 2,75 s, **2 acima de 3 s**. Fps sem limite de rede, 5 execuções de 10 s: de 59,7 a 59,8, p99 de até 17 ms, primeiro quadro de 0,52 a 0,56 s.
- Alternada com o build anterior ao hash nas mesmas condições, 12 execuções de cada: com hash mediana 2,78 s (1 acima de 3 s), sem hash mediana 2,80 s (nenhuma). O hash não explica o tempo maior. O limite de 3 s **não se confirma com essa carga**; a única série desta versão com a máquina sem carga (10 execuções) ficou em até 2,66 s. Falta uma série de 15 ou mais só com o VS Code aberto.
- Série final sobre o build de `a0ea0f7`, sem Docker. Carga antes: CPU entre 9% e 27%, 6,8 GB livres, sem processo pesado além de uma atualização em segundo plano do sistema; Spotify e Discord fechados, Opera e Edge ainda com processos abertos, sem uso relevante de CPU. Primeiro quadro a 50 Mbit/s, 20 execuções: **de 2,14 a 2,33 s, mediana 2,20 s, nenhuma acima de 3 s**. Fps sem limite de rede, 5 execuções de 10 s: 59,8 parado em todas e de 59,7 a 59,8 trocando de modo, p99 de 16,9 ms. **CA-13 passa**; a rodada anterior acima de 3 s foi com Opera, Spotify e Discord em uso, e o 1920x1080 segue emulado.
- Verificação de `web/` na máquina (Node 24.14.0, não o 26.14.0 do projeto): lint, prettier, `tsc`, 115 testes e build sem falha. A rodada em contêiner foi interrompida (código 4) e não foi repetida.
- `crypto.subtle` só existe em contexto seguro: publicado em HTTP sem TLS (fora de `localhost`), a cena falharia como erro de geometria.

### CA-14, tamanho e contrato
`published-scene.test.ts` confere o teto de 10.000.000 bytes de `web/public/aero/`, o contrato, que não é a fixture, o SHA-256 dos glb e o atributo de pressão.

**Resultado: CA-14 passa, com a cena real.** Os 6 testes do arquivo rodaram sem pular, primeiro no Node 24.14.0 da máquina e depois no contêiner Node 26.14.0, dentro dos 108 testes da suíte. Os três arquivos somam 6.099.267 bytes (`CORNER_MODE.glb` 2.775.760, `STRAIGHT_MODE.glb` 2.926.156 e `scene.json` 397.351), 61% do teto. Commitados em `0422c9a`, depois dos testes passarem.

### CA-15, temas, idiomas e teclado
Prints com a cena real, em `docs/midia/` (commit `cd8d5ba`): `aero-{pt-BR,en}-{light,dark}-{desktop,phone}.png`, desktop em 1920x1080 e celular em 390x844 emulado, mais `keyboard-focus-mode.png` e `keyboard-focus-speed.png`, em 1366x768. As oito combinações abriram com `lang` e título certos e sem erro nem aviso no console, fora o `THREE.Clock` já conhecido.

**Resultado: CA-15 passa**, com a ressalva de que o celular é emulado. Os prints foram vistos um a um nos temas claro e escuro, nos dois idiomas.

Teclado, no build de produção com a cena real (mesmo roteiro da fixture, resultado igual):

| Passo | Resultado |
|---|---|
| Tab 1 a 6 | Início, idioma, vista 3D, Recentrar, modo, velocidade, todos com contorno de foco |
| End no controle de velocidade | 360 km/h |
| Shift+Tab e seta para a direita | Modo passa a Reta |
| Shift e setas na vista | A câmera gira |
| Tab e Enter | Recentrar acionado |

### Cena real, o que se vê na tela
Visto nos dez prints, nos dois modos (a reta só pelo teclado, em `keyboard-focus-mode.png`).

**Bate com o contrato:**
- Forças em newtons conferem com os coeficientes do `scene.json`. Curva a 252 km/h: carga de 1.177 N e arrasto de 3.037 N, e `0,287375 x 0,5 x 1,225 x 1,365188 x 70^2` dá 1.177 N. Reta a 360 km/h: 1.367 N e 5.875 N.
- Escala de Cp: a curva tem mínimo de -4,96 e máximo de 1,03, então a legenda mostra quatro faixas. A reta tem mínimo de -5,11 e mostra uma quinta, "abaixo de -5". Quase tudo no carro cai em -1 a 1 (cinza), com sucção forte só nas rodas e em pontos da asa dianteira. Nenhuma região acima de 1 aparece nos prints, coerente com o máximo de 1,03.
- Linhas de corrente: entram pela esquerda, contornam o carro e se desorganizam atrás dele. O sentido bate com o da seta de arrasto e com a posição da esteira.
- Esteira: o plano atrás do carro mostra um contorno com isolinhas no formato da traseira do carro.

**O que parece fora do esperado, para a orquestradora e o autor decidirem, sem mudar código aqui:**
1. **Razão entre carga e arrasto baixa.** A curva dá Cl -0,287 e Cd 0,741, ou seja, 0,39 N de carga para cada N de arrasto. Para um carro de fórmula, com asas e assoalho, esperava-se uma razão bem maior. A web só desenha o que o contrato traz, e as contas dela conferem, então a pergunta é se o resultado da CFD (malha, modelo de turbulência, regime permanente) é o que se quer mostrar. Se for, convém o README não sugerir que a carga é a de um carro real.
2. **Enquadramento no celular e no desktop.** Corrigido, ver "Enquadramento da câmera".

### Enquadramento da câmera
Pedido do autor depois dos primeiros prints com a cena real.

**Causa:**
- `scene-extents.ts` reservava a maior seta possível (2,2 m) acima do teto para a carga, que nesta cena rende cerca de 0,85 m. Daí o vazio no alto.
- As linhas de corrente (até z = 2,23) e a seta de arrasto no máximo (até z = -6,24) ficavam fora da caixa enquadrada, o zoom de 0,94 aproximava além do ajuste e o alvo era o centro da caixa, não o centro do que aparece.
- O chão, com 4,4 m de largura, não entrava no cálculo.
- Nos rótulos, `separateLabels` empilhava na vertical mesmo os que estavam lado a lado. No máximo de velocidade, "Esteira" empurrava "Arrasto" para cima da ponta da seta.

**Correção:** o cálculo enquadra o conteúdo real, centrado na projeção, com o chão do tamanho do conteúdo, e só empilha rótulos que se cruzam na horizontal. O ângulo foi escolhido pelo autor, arrastando a cena: tela larga com azimute -1 e elevação 13, tela estreita (proporção da vista abaixo de 1,2) com azimute 91 e elevação -4. Distância e alvo continuam calculados. A tecla C, só em desenvolvimento, imprime o ângulo atual; o build de produção não a contém.

**Conferido** em 1920x1080, 1366x768, 390x844, 320x640 e 844x390, com velocidade máxima nos tamanhos extras, sem rolagem lateral. Os dez prints de `docs/midia/` foram refeitos (commit `cd8d5ba`).

**O que fica do ângulo escolhido:**
- Na tela estreita o carro é visto de frente e a seta de arrasto aponta para a câmera, então aparece como um disco. O valor continua no rótulo e no painel.
- A vista quase quadrada do celular deixa vazio acima e abaixo, porque a cena de frente é mais larga que alta.

### Outras conferências no navegador

| Caso | Resultado |
|---|---|
| Movimento reduzido | Linhas paradas, troca de modo instantânea, rótulos nas mesmas posições do modo animado |
| Velocidade zero | Forças 0 N, sem setas, linhas paradas |
| Forças de 12 milhões de N, carga negativa, faixa de velocidade de 1 km/h | Sem estouro. A negativa inverte a seta e avisa |
| Faixa de Cp enorme ou minúscula | Legenda cobre toda cor pintada |
| Cena ausente, inválida, HTML no lugar do JSON, glb quebrado ou ausente, sem rede | Mensagem própria e botão de tentar de novo, que funciona |
| Sem WebGL 2 | Aviso no lugar da vista, painel funcionando |
| Contexto WebGL perdido e restaurado | Cena redesenhada |
| 390 e 320 px, retrato e paisagem, toque emulado | Sem rolagem lateral. Arrastar para cima rola a página, para o lado gira |
| Zoom de 200% | Sem rolagem lateral |

**Não testado em aparelho real.** O toque foi emulado no Chrome. Safari no iOS e Chrome no Android ficam por conferir.

## Skills por decisão
| Skill | Decisão |
|---|---|
| `taste-skill`, estilo de tela de aplicação `achromatic-ledger` | Interface sem cor, cor só nos dados. Cena grande com painel lateral. Paleta e fonte do projeto mantidas |
| `impeccable`, `shape` | Estrutura da tela, ordem do painel e estados |
| `impeccable`, `audit` e `polish` | Forças anunciadas a leitor de tela, roda do mouse rolando a página no layout empilhado, textos de ajuda por tipo de entrada |
| `emil-design-eng` | Resposta ao toque no botão e no modo, troca de modo sem animar o próprio controle, redesenho após perda de contexto |
| `break-ui` | Setas cortadas no topo, faixas abertas na legenda de Cp, validação da faixa de pressão |
| `mobile-native` | `touch-action` por layout, sem destaque de toque, altura da vista no retrato, ajuda por toque |
| `animate` | Troca de modo pelo tempo do contrato com suavização, tudo parado em movimento reduzido |
| `animation-performance` | Nada passa pelo estado do React a cada quadro, rótulos por `transform`, `dpr` até 1,5 |

Do `impeccable`, li os arquivos de referência direto. O binário do detector não foi baixado nem executado, então a auditoria foi manual, em um contexto só. O `critique`, que pede dois subagentes, não foi rodado.

## Desvios e escolhas
1. Os números do painel mudam na hora. Setas, geometria e linhas fazem a transição pelo `mode_transition_seconds`.
2. A troca de modo anima também por teclado, porque a spec pede.
3. A escala de velocidade tem quatro faixas, com o ar lento mais destacado nos dois temas. O segundo sinal é o comprimento do traço.
4. A posição das setas no carro é esquemática, e a tela diz isso. As duas usam a mesma escala.
5. O movimento das linhas é 25 vezes mais lento que o real, e a legenda diz isso.
6. O controle de velocidade vai só até as pontas comuns dos `force_curve`.
7. Acréscimos não pedidos: botão Recentrar, ajuda de teclado, marca `aero-first-frame`.
8. A legenda de Cp mostra só as faixas dentro de `minimum` e `maximum`, com a primeira e a última abertas. Valor fora da faixa recebe a cor da ponta.
9. No celular, arrastar na vertical rola a página em vez de inclinar a câmera.

## Linhas para `docs/referencias.md`
`three` 0.187.0 e `@react-three/fiber` 9.8.2 já estão lá.

```
| @types/three 0.187.0 | Spec 0.2.0, tipos do three em `web/` | https://github.com/DefinitelyTyped/DefinitelyTyped/tree/master/types/three | MIT | 2026-12-09 |
| Ajv 8.20.0 | Spec 0.2.0, validação do `scene.json` contra o contrato em `web/` | https://ajv.js.org/json-schema.html | MIT | 2026-12-09 |
| glTF 2.0, especificação da Khronos | Spec 0.2.0, leitura do carro e escrita do glb de teste, atributo próprio `_PRESSURE_COEFFICIENT` | https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html | Especificação com direitos da Khronos, reprodução condicionada | 2026-12-09 |
| Interleaved gradient noise, Jimenez, SIGGRAPH 2014 | Spec 0.2.0, pontilhado da troca de geometria em `car-model.tsx` | https://www.iryoku.com/next-generation-post-processing-in-call-of-duty-advanced-warfare/ | Sem licença declarada na página. Só a fórmula é usada | 2026-12-09 |
```

## Em aberto
1. Feito: cena real publicada, CA-14, CA-13 e CA-15 medidos com ela. Falta medir o CA-13 numa tela 1080p de verdade.
2. `data/` do `.gitignore` da raiz: decidido, fica como está, com a negação em `web/.gitignore`.
3. Enquadramento corrigido, ver "Enquadramento da câmera". Cena real: o `force_curve` tem 21 pontos de 0 a 100 m/s, passo de 5 m/s, como pedido. `pressure_map.minimum` e `maximum` vêm do resultado e definem as faixas de cor.
4. Testar em celular de verdade.
5. Razão entre carga e arrasto: fica com a orquestradora, o README dirá que a carga não é a de um carro real. O tempo até interativo foi repetido sem carga e passa.
6. Console: `THREE.Clock: This module has been deprecated`. Vem de dentro do `@react-three/fiber` 9.8.2 com o three 0.187.0, não do nosso código.
7. `/code-review` sobre o diff da branch antes do PR.
8. Cor da barra do navegador por tema (`theme-color`) não foi definida, por ser configuração do site todo.
