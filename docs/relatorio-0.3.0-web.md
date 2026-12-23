# Relatório 0.3.0, web

Spec: `docs/specs/spec-v0.3.0.md`
Branch: `feature/interlagos-web`, a partir do commit `90ddd64` (último merge de `origin/main`)
Worktree: `.worktrees/interlagos-web`
Verificado em: Windows 11, Node 26.15.0 (o projeto fixa 26.14.0), Edge sem tela

Estado: verificado com o dado real. O autor viu a página e a aprovou como **interface provisória, de protótipo**: achou que parece um painel de monitoramento, e o visual vai ser repensado depois. O visual não mudou por causa disso.

Dado real: `lap.json` e `session.json` gerados nesta worktree em 2026-12-23, com `data fetch interlagos-2026`, que manteve os 22 arquivos sem baixar nada, e `track export` com a árvore limpa no commit `96c5b8f`. O cache foi copiado da worktree da `sim`. Nada disso está no git.

## O que foi feito
- Cópia dos contratos `track-lap` e `session-laps`, tipos, validação e carga em `web/src/track/data/`, com teste que compara as cópias com os originais.
- Volta, pista e sessão sintéticas geradas por código para os testes.
- Página `/[locale]/track/` com as vistas Pista, Tempos e Dados, estados de carregando, dado ausente, erro e sucesso, e link na página inicial.
- Pista: mapa em SVG com setores, aerodinâmica ativa, ultrapassagem e linha calculada, painel ao vivo, tabela, faixa dos carros, controle do ponto e relógio da volta.
- Tempos: classificação dos oito com diferença, intervalo, volta, setores e sequência de pneus.
- Dados: velocidade, diferença de tempo, acelerador, freio e marcha por distância, com o cursor ligado ao mapa. O Recharts só é baixado quando a vista abre.
- Textos em português e inglês, temas claro e escuro, ajustes de celular.
- Aviso da diferença de tempo, com a redação da spec (PR #12): exata na chegada, calculada pela velocidade medida e aproximada no meio da volta, e menor que 0,2 s nas curvas lentas pode não ser real. Fica na nota das três vistas, só com `session.json`. Conferido nas três vistas, no desktop e em 390 px, nos dois idiomas. A conta pela velocidade é da `sim`: o contrato não muda e a web só lê o tempo por ponto.

## Critérios de aceite
| Id | Resultado | Como foi verificado |
|---|---|---|
| CA-11 (Vitest) | Verificado | `published-lap.test.ts` valida o `lap.json` real no contrato, que não tem campo de piloto nem equipe. Sem o arquivo, o teste é pulado |
| CA-13 | Verificado | Navegador com o dado real: três vistas, pt-BR e en, claro e escuro, desktop e 390 px emulado. Mapa, tabela de oito, sete linhas de gráfico e as duas faixas de freio. Prints em `docs/midia/track-*.png`, com os créditos legíveis |
| CA-14 | Verificado | Testes de carga, navegador com arquivo ausente e inválido, e `next build` com e sem `lap.json` |
| CA-15 | Verificado, sem leitor de tela real | Com o dado real: Home, setas, Page Up e End no controle do ponto, com `aria-valuetext`; estrela e "melhor da sessão" nos setores roxos, no mapa e na tabela; segundo piloto tracejado e legenda com nomes. No celular, nenhum foco fica atrás do menu fixo (conferido com sessão sintética, em 390x844, 320x640 e 390x600). axe WCAG 2.2 AA sem violação em 30 combinações de vista, tema, aparelho, idioma e sem sessão |
| CA-16 | Verificado | Navegador e `messages.test.ts`, que cobra as mesmas chaves nos dois idiomas |
| CA-18 | Verificado | Vitest com volta sintética (divisa a no máximo 20 m) e três setores no mapa |
| CA-20 | Verificado na parte da web | `published-session.test.ts` valida o `session.json` real no contrato, que não aceita campo de nome, número de carro, sigla nem equipe. O melhor tempo de cada setor do arquivo é igual ao mínimo dos 21 carros do dado bruto (18,205, 36,460 e 15,988), conferido por script. O teste do pytest é da `sim` |
| CA-21 | Verificado | Com o dado real, a tabela mostra os oito em ordem, com S1 roxo do Piloto F e S2 e S3 do Piloto A. Escolher cada um de B a H muda a legenda, os gráficos e a diferença, que no fim da volta é igual à oficial em milésimos: +0,253, +0,259, +0,273, +0,321, +0,450, +0,720 e +1,017 s. A mudança no mapa foi conferida com a sessão sintética |
| CA-22 | Verificado | Com o dado real: parada até o clique, pausa segura o relógio, termina em 1:10,763 e o botão vira "De novo". Maior diferença entre o relógio e o tempo decorrido: 0,043 s, em 13 medidas ao longo de 65 s |
| CA-23 | Verificado | Vitest e navegador com a volta real: sem sessão, sessão inválida, de outro manifesto e erro 500 mostram a volta de referência e o que falta. Download que não responde desiste em 15 s, por teste de unidade |

## Verificação final
- `npm ci`, `npx eslint .`, `npx prettier --check .`, `npx tsc --noEmit` e `npx next build` sem erro.
- `npx vitest run` com `lap.json` e `session.json`: 37 arquivos, 345 testes. Sem eles, 3 arquivos e 14 testes são pulados.

## `/code-review` em nível medium
Sobre `origin/main...HEAD`. Nenhum achado de segurança, 10 achados no total.

| Achado | Destino |
|---|---|
| O mapa não encolhia quando a janela diminuía, e o botão Rodar saía da tela | Corrigido. Reproduzido no navegador antes: 698 px de mapa em vez de 466 |
| Um `session.json` que nunca responde deixava a página em "Carregando" | Corrigido: cada download desiste em 15 s, e a volta de referência aparece |
| Com fonte maior, o gráfico de freio e o cursor saíam de posição entre si | Corrigido: os recuos vêm das mesmas constantes, em px |
| No último ponto, o resumo falado do freio dizia sempre "Solto" | Corrigido |
| Letras de carros muito atrás saíam pela esquerda da faixa | Corrigido. Na conferência apareceu outro defeito, não apontado pela revisão: com o texto em 200% as letras se sobrepunham, também corrigido |
| O relógio podia passar do tempo oficial e voltar no último quadro | Corrigido |
| Fator 100 repetido sem nome | Corrigido |
| A página manda rodar `track export`, que nesta branch não gera o `session.json` | Descartado aqui: a exportação é da `sim`, na `feature/interlagos-voltas`. O PR da web precisa entrar depois dela, senão o comando mostrado não cria o arquivo |
| Depois de arrastar o controle até o fim, Rodar não recomeça do zero | Descartado: é o que a spec descreve, o relógio para no tempo do primeiro e a volta segue até o oitavo, e o botão vira "De novo". Recomeçar direto é uma mudança pequena, se o autor preferir |
| Os tipos do cliente são escritos à mão, e o `AGENTS.md` pede gerados do contrato | Descartado: os testes de contrato comparam as propriedades e as enumerações, um gerador seria dependência nova fora da spec, e a `aero` faz o mesmo. A orquestradora aceitou como exceção e registra no fechamento da spec |

Depois da revisão, na conferência final, apareceu um defeito que ela não apontou: o relógio arredondava e o cronômetro do setor cortava, e durante o S1 os dois podiam diferir em 0,1 s. Agora usam a mesma regra, sem diferença em 1.499 quadros medidos. O `/code-review` rodou antes das correções, então os commits de correção não passaram por ele.

## Desempenho
Tamanho do que o navegador baixa:

| Momento | Gzip | Sem compressão |
|---|---|---|
| Rota da Pista antes de Tempos e Dados | 256 KB | 833 KB |
| Rota da Pista agora | 261 KB | 850 KB |
| A mais, só ao abrir Dados pela primeira vez (3 arquivos) | 126 KB | 441 KB |

Quadros por segundo com o dado real e a volta rodando, em viewport de 390 px, navegador sem tela numa máquina forte. Não é medida de aparelho.

| Condição | Pista | Tempos | Dados |
|---|---|---|---|
| Sem limite de CPU | 240 | 240 | 240 |
| CPU 4 vezes mais lenta | 225, p95 4,4 ms | 231, p95 4,3 ms | 238, p95 4,3 ms |
| CPU 6 vezes mais lenta | 187, p95 12,4 ms | 232, p95 4,3 ms | 187, p95 12,4 ms |

Mesmo com 6 vezes, no máximo 4 quadros em 562 passaram de 16,7 ms. Nada foi otimizado.

## Vista Dados com o dado real
Diferença de cada piloto contra o A, a cada 10 m. Positivo é o A na frente.

| Piloto | Menor | Maior | No fim |
|---|---|---|---|
| B | -0,105 s | +0,376 s | +0,253 s |
| C | -0,183 s | +0,263 s | +0,259 s |
| D | -0,180 s | +0,296 s | +0,273 s |
| E | -0,187 s | +0,321 s | +0,321 s |
| F | -0,242 s | +0,450 s | +0,450 s |
| G | -0,137 s | +0,720 s | +0,720 s |
| H | -0,091 s | +1,017 s | +1,017 s |

- A linha não treme: a maior mudança entre pontos vizinhos é de 0,055 s. Há picos curtos, como o do B, que vai de +0,125 s aos 2397 m a +0,376 s aos 2477 m e volta a +0,284 s aos 2557 m.
- A escala do gráfico muda com o piloto, de 0,4 a 1,2 s. O desenho de dois pilotos não se compara sem ler o eixo.
- Cada volta tem 3 ou 4 trechos interpolados, de 20 a 90 m. Os mais curtos viram riscos de poucos pixels nos gráficos pequenos, e a legenda não diz de qual dos dois pilotos é o trecho.
- Os pneus têm 4 ou 5 trechos por piloto. No celular, os dois primeiros do D, com voltas curtas, se encostam. As letras continuam legíveis, e a marca da melhor volta fica apertada entre duas delas sem cobri-las. A legenda só mostra os compostos usados na sessão.

## Skills de design
| Skill | O que guiou ou mudou |
|---|---|
| `taste-skill` e `impeccable` (`shape`) | Desenho da primeira versão da tela, depois substituída pelo protótipo aprovado, que passou a ser a referência |
| `dataviz` | Gráficos: um eixo por gráfico, legenda, segundo piloto tracejado além da cor, dica no ponteiro e resumo para leitor de tela |
| `emil-design-eng` | Resposta ao toque nos botões, abas e linhas, transição curta de cor, e os gráficos já carregados voltam sem o aviso de carregando |
| `break-ui` | Vinte trechos de uma volta, volta 78, piloto 36% mais lento, clima extremo, dois pilotos empatados e letra em 200%. Achou dois defeitos, corrigidos: a marca da melhor volta saía do eixo dos pneus quando o número da volta passava do último trecho, e a escala da diferença quebrava o rótulo em duas linhas com diferença de dois dígitos |
| `mobile-native` | `viewport-fit=cover`, áreas seguras, `theme-color` por tema, botões sem seleção de texto e efeito de ponteiro só em mouse |
| `animation-performance` | Nenhuma mudança. O que anima por quadro escreve direto no elemento, e os gráficos não são refeitos |
| `improve-animations` | Nenhuma mudança. Sem `transition: all`, gráficos sem animação, durações de 140 a 200 ms e movimento reduzido respeitado |
| `animate` | Não usada, porque nenhum movimento novo entrou |

`impeccable polish` não foi rodada, porque o visual está aprovado e congelado.

## `impeccable audit` e `critique`
Feitos nas três vistas, com o visual congelado: só entrou correção de acessibilidade, estado, texto ou alinhamento. O `critique` pede dois subagentes isolados. Ninguém pediu subagentes nesta sessão, então as duas avaliações foram feitas nela mesma, o que é o modo reduzido da skill. O detector automático não apontou nada, e a nota do `critique` não foi gravada em `.impeccable/`, para não criar arquivo fora do escopo.

| `audit`, dimensão | Nota de 0 a 4 | Principal ponto |
|---|---|---|
| Acessibilidade | 3 | Faixa de trecho interpolado com pouco contraste |
| Desempenho | 3 | A Pista pesa mais com a CPU muito limitada |
| Temas | 4 | Cores só por variável, claro e escuro |
| Responsivo | 3 | Sem prova em aparelho |
| Integridade | 4 | Detector sem achado |

O `critique` foi feito sobre capturas das três vistas, no desktop e no celular, nos dois temas. Quem avaliou foi quem construiu, então as notas tendem a ser generosas.

| Heurística de Nielsen | Nota de 0 a 4 | Observação |
|---|---|---|
| 1. Estado visível | 3 | Vista ativa marcada, relógio, setores enchendo e o botão que vira "Pausar" e "De novo". No celular, ao apertar Rodar na Pista, velocidade e setores ficam abaixo da dobra |
| 2. Linguagem do mundo real | 3 | Fala a língua do esporte, com "Quem está na frente" e os gráficos explicados em uma linha. "Dif.", "Interv." e "trecho interpolado" pedem repertório |
| 3. Controle do usuário | 3 | Rodar, pausar, arrastar, clicar no mapa e na tabela, ligar e desligar camadas. Na vista Dados não dá para trocar o piloto comparado |
| 4. Consistência | 3 | Cabeçalho, faixa, rodapé e cor de cada piloto iguais nas três vistas. Na Pista a coluna "Dif." mostra o tempo de volta do líder, e em Tempos mostra "Líder" |
| 5. Prevenção de erro | Não se aplica | Os controles não produzem estado inválido e não há ação destrutiva |
| 6. Reconhecer em vez de lembrar | 2 | O controle de distância não tem rótulo visível, e o "100 m atrás" da faixa, logo acima, pode ser lido como o rótulo dele. Nada diz que as linhas da tabela e o mapa são clicáveis |
| 7. Flexibilidade | 3 | Setas, Home e End nos controles e Esc na dica. Não há atalho de teclado para rodar fora do botão em foco |
| 8. Desenho enxuto | 3 | Cor só nos dados e nenhum cartão. O texto de notas tem 4 linhas no desktop e passa de 15 no celular, repetido nas três vistas |
| 9. Recuperação de erro | 3 | Cada falha diz o que houve e o que fazer, com o comando ou o botão de recarregar |
| 10. Ajuda | 3 | Legendas junto dos gráficos e dos pneus. A explicação do roxo e do amarelo fica no fim da página, longe dos setores |
| Total | 26 de 36 | |

Medido: foco visível em todos os controles, nenhum corte nem rolagem lateral com o espaçamento de texto da WCAG 1.4.12 em 1366, 390 e 320 px, texto e linhas dos pilotos com contraste suficiente nos dois temas, e alvos de toque de pelo menos 24 px. O ponto do controle deslizante tem 20 px, dentro de uma área clicável de 44 px de altura.

Corrigido:
- A dica dos gráficos cobria as linhas e não fechava pelo teclado (WCAG 1.4.13). Agora fecha com Esc e volta ao mover o ponteiro. Sem teste de unidade, porque o projeto não tem ambiente de DOM no Vitest: verificado no navegador, nos quatro gráficos de linha.
- O eixo de números da vista Tempos não dizia que são voltas da sessão. A legenda agora diz.
- No celular, "Macio" sobrava sozinho na segunda linha do cabeçalho. As linhas agora se equilibram.
- No rodapé, "Dados:" e "Projeto não oficial." ficavam 4 px acima da linha de base dos links.

## Ideias para outra spec, não implementadas
- Trocar o piloto comparado sem sair da vista Dados, ou dizer na legenda onde se troca.
- Encurtar ou recolher o texto de notas no celular, que passa de 15 linhas.
- Rótulo visível no controle de distância, e separar dele o "100 m atrás" da faixa.
- Uma indicação de que as linhas da tabela e o mapa são clicáveis.
- Explicar o roxo e o amarelo junto dos setores.
- Título só para leitor de tela na vista Tempos, que hoje tem apenas o título da página. Não é falha de critério.

## Desvios do handoff e decisões tomadas
- Tempos usa duas linhas por piloto até 56rem, porque em 768 px os trechos curtos se atropelavam.
- No celular, Tempos esconde diferença, intervalo e setores, como no protótipo.
- O protótipo não tinha pneu intermediário nem de chuva: entraram em ciano e azul, com as letras I e W.
- O segundo piloto é tracejado, como pede a spec, e as linhas são retas entre amostras, em vez da curva suave do protótipo.
- A escala de velocidade sai do dado.
- A diferença de tempo aparece sem suavizar, como a spec pede.
- Com a nota maior, a janela de 1366x768 rola 10 px nos dois idiomas. É só a margem de baixo: todo o texto fica visível sem rolar.
- O amarelo do tema claro é o `#e0a800` do protótipo, com um contorno escuro que ele não tinha, para o setor aparecer no fundo branco.
- No celular a ordem do documento muda para o teclado seguir a ordem visual.

## Limites conhecidos
- Vinte trechos de uma volta cada se sobrepõem na barra de pneus e podem encobrir a marca da melhor volta.
- A faixa de trecho interpolado tem contraste de 1,31:1 no claro e 1,35:1 no escuro. O handoff pede aparência própria, e a WCAG 1.4.11 pede 3:1 para o que é preciso ver. Fica para o redesenho da interface resolver. Uma opção é manter o cinza e pôr uma linha fina de 3:1 nas bordas da faixa e na amostra da legenda.
- Carro mais de 100 m atrás fica parado na ponta esquerda da faixa, como no protótipo.
- `viewport-fit` e `theme-color` entraram só na página da pista. A página inicial e a `aero` não foram mexidas.

## O que não foi verificado
- Aparelho de verdade: toque, área segura, barra do navegador e efeito de ponteiro. O celular foi visto só em emulação.
- Leitor de tela, Safari e Firefox.
- Documentação pelo Context7, que não está autenticado. As APIs foram conferidas no código dos pacotes instalados.

## Pendências para o autor ou para a orquestradora
- Levar ao README que os prints com dado real, em `docs/midia/track-*.png`, seguem a licença das fontes, não a MIT: OpenF1 (CC BY-NC-SA 4.0), racetrack-database (LGPL-3.0) e OpenStreetMap (ODbL 1.0).
- Testar a página num celular e registrar o que aparecer.
- Repensar o visual da página, a pedido do autor, numa spec futura.
