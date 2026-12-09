# Relatório, web, spec 0.2.0

Sessão implementadora de `web/`, branch `feature/simulacao-aerodinamica-web`. Sem push e sem PR.

## Resumo
A página `/[locale]/aero/` está implementada e foi vista no navegador nos dois temas e nos dois idiomas, com a fixture sintética. Ficam dependendo da cena real: a segunda medição do CA-13, os prints do CA-15 em `docs/midia/` e a parte do CA-14 que lê `web/public/aero/`.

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

O teste do contrato lê `docs/contratos/`, então precisa do repositório, e não roda dentro do contêiner `web` do compose, que só monta `web/`.

`grep -rilE 'test.?fixture' web/out` não encontra nenhum arquivo: a fixture não vai para o site.

## Critérios de aceite

### CA-13, desempenho, com a fixture
Ambiente: Chrome 158.0.8127.108 com perfil temporário, build de produção servido localmente, `Intel(R) UHD Graphics 630` confirmada por `WEBGL_debug_renderer_info`, fixture `--stress`.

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

### CA-14, tamanho e contrato
`published-scene.test.ts` confere o teto de 10.000.000 bytes de `web/public/aero/`, o contrato, que não é a fixture, o SHA-256 dos glb e o atributo de pressão. Enquanto `web/public/aero/scene.json` não existe, os cinco testes são pulados com aviso, e é essa a contagem `5 skipped`. **Só vale como cumprido depois que rodar com a cena real.** O que o schema não expressa já é testado na fixture.

### CA-15, temas, idiomas e teclado
Prints da fixture, fora do repositório, como combinado. A pasta é temporária e pode ser limpa numa reinicialização:

`C:\Users\gusta\AppData\Local\Temp\claude\s\787134904061\scratchpad\ca15\`

São `aero-{pt-BR,en}-{light,dark}-{desktop,phone}.png`, mais `keyboard-focus-mode.png` e `keyboard-focus-speed.png`. As oito combinações abriram com `lang` e título certos, sem erro no console.

Teclado, no build final:

| Passo | Resultado |
|---|---|
| Tab 1 a 6 | Início, idioma, vista 3D, Recentrar, modo, velocidade, todos com contorno de foco |
| End no controle de velocidade | 360 km/h |
| Shift+Tab e seta para a direita | Modo passa a Reta |
| Shift e setas na vista | A câmera gira |
| Tab e Enter | Recentrar acionado |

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
1. Gerar a cena real em `web/public/aero/`, rodar `npm test` (CA-14), medir o CA-13 de novo e tirar os prints do CA-15 para `docs/midia/`.
2. `data/` do `.gitignore` da raiz: decidido, fica como está, com a negação em `web/.gitignore`.
3. Cena real: o `force_curve` precisa começar em 0 e ter passo de até 5 m/s, como já repassado à sessão do `sim`. Convém `pressure_map.minimum` e `maximum` representarem a faixa que se quer ver, porque definem as faixas de cor.
4. Testar em celular de verdade.
5. Console: `THREE.Clock: This module has been deprecated`. Vem de dentro do `@react-three/fiber` 9.8.2 com o three 0.187.0, não do nosso código.
6. `/code-review` sobre o diff da branch antes do PR.
7. Cor da barra do navegador por tema (`theme-color`) não foi definida, por ser configuração do site todo.
