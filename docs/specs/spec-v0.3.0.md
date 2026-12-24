# Spec v0.3.0, Interlagos real

Status: Entregue em 2026-12-23
Classificação: Agrupa, com a 0.5.0
Data: 2026-12-23

## Objetivo
Trazer Interlagos e uma volta real de 2026 para dentro do projeto. Quem roda os comandos baixa os dados, e a web mostra a pista em escala com a velocidade e os pedais da volta em cada ponto. A spec também mede, contra essa volta, se a aerodinâmica atual do carro serve para correr.

## O que a consulta às fontes mostrou
Consulta de 2026-12-23, com os dados baixados só numa pasta temporária.

| Tema | Resultado |
|---|---|
| Pista | O racetrack-database tem `tracks/SaoPaulo.csv`, com 862 pontos de linha central, largura à direita e à esquerda, a cada 5 m. São 4304,6 m, com largura de 8,9 a 17,9 m. O repositório não muda desde 2021 e avisa que a precisão varia |
| Linha calculada | O mesmo repositório traz `racelines/SaoPaulo.csv`, a linha de curvatura mínima, com 4233,1 m fechada. É cálculo, não é volta real |
| Telemetria pelo FastF1 | Exige assinatura F1TV desde outubro de 2026 |
| Telemetria pelo OpenF1 | Completa para as cinco sessões do evento, sem conta |
| Amostragem | Mediana de 0,24 s nos dados do carro, com falhas de até 0,88 s na volta escolhida. A 300 km/h, 0,88 s são 73 m |
| Canais | Velocidade, acelerador, freio só ligado ou desligado, marcha e RPM. Não há esterçamento, e o `drs` vem vazio em 2026 |
| Posição | Linha fixa igual para todos os pilotos. Não mostra o traçado, conforme a ADR 0012 |
| Sessões | Classificação toda com pneu de chuva ou intermediário. Corrida com chuva em parte. Os três treinos foram secos. Melhor volta seca de cada sessão: 71,717 s no treino 1, 70,763 s no treino 2, 71,622 s no treino 3 e 72,689 s na corrida |

**Consequência para o escopo.** O roadmap pedia o traçado real desenhado sobre a pista. Esse dado não existe em fonte pública. A spec entrega no lugar a velocidade e os pedais reais ao longo da pista, e mostra a linha de curvatura mínima com o rótulo de calculada.

## Escopo
1. **Download**, por `neural-delta data fetch interlagos-2026`.
   - Pista e linha calculada do racetrack-database, presas ao commit `e59595d1f3573b30d1ded6a08984935b957688e0`.
   - Do OpenF1, para a sessão 11406: voltas, pneus, clima e mensagens da direção de prova. Dados do carro e posição da volta de referência e da melhor volta dos outros sete carros mais rápidos da sessão, entre as não anuladas.
   - Arquivos gravados como vieram, em `data/raw/`, cada um com entrada no manifesto, incluindo temporada, evento e sessão quando se aplicam. Os arquivos da pista não têm nenhum dos três.
   - Arquivo já baixado, com hash igual ao do manifesto, não é baixado de novo. Hash diferente recusa e explica. `--force` baixa de novo.
   - Falha de rede, resposta vazia, grande demais ou fora do formato encerra com código próprio, sem arquivo pela metade nem entrada no manifesto.
2. **Pista no contexto `track`.** `Track` com linha central, bordas, largura, distância e curvatura, só com NumPy e sem I/O. A leitura do CSV fica no contexto `telemetry`.
3. **Volta de referência**, `ReferenceLap`, no contexto `telemetry`.
   - É a volta seca mais rápida do evento: treino livre 2, volta 13 do carro 12, 70,763 s, pneu macio. Não foi anulada pela direção de prova.
   - A fonte não informa combustível, modo de motor nem vácuo. A página diz numa frase o que é medido e o que não é, sem seção própria. A simulação deles fica para as próximas specs, conforme o roadmap.
   - A posição alinha a volta à pista por rotação e translação, com escala 1. A distância zero é a linha de chegada, dada pelo início da volta na cronometragem.
   - `distance` é a posição ao longo da linha central, como no glossário. Cada amostra é projetada na linha central, e a posição bruta alinhada nunca sai do contexto `telemetry`.
   - Velocidade interpolada de forma linear na distância. Falha acima de 0,5 s é marcada como interpolada, e acima de 1,0 s a volta é recusada.
   - **Voltas de comparação.** A melhor volta de cada um dos oito carros mais rápidos passa pelo mesmo alinhamento, que serve para conferir a volta e achar o instante de partida. Nelas o limite de falha é de 1,5 s, porque duas das oito têm falhas de 1,18 s e 1,04 s. Elas servem só para a tela, não são conjunto de avaliação. Nelas a recusa vale para os dois canais, e só a falha do canal de velocidade e pedais sai marcada como interpolada, porque a posição não altera nenhum valor exportado.
   - **Tempo por ponto nas voltas de comparação.** Vem da velocidade medida, e não da posição. Em cada distância da volta de referência, o tempo, a velocidade, os pedais e a marcha do outro carro são os do instante em que a integral da velocidade dele chega à mesma fração da volta. A conta supõe que os carros percorrem a mesma fração da volta em cada ponto, porque o traçado de cada um não é público. O instante de partida é a média entre o da passagem pela linha no começo e o da passagem no fim menos o tempo oficial, as duas pela posição. A volta de referência não muda.
4. **Diagnóstico da aerodinâmica**, por `neural-delta aero demand`. Só relata, não aprova nem reprova o carro.
   - Em cada curva: velocidade medida, aceleração lateral estimada pela curvatura da linha calculada, carga aerodinâmica do carro do projeto e o atrito que o pneu precisaria ter para acompanhar a volta real.
   - Coeficientes e área de referência lidos de `web/public/aero/scene.json`, que está no repositório. O resultado bruto da CFD não está.
   - Na reta: potência de arrasto na velocidade máxima medida.
   - Densidade do ar pela pressão e temperatura da sessão. Massa pelo artigo C4.1, com a parte suposta declarada.
   - Resultado registrado no MLflow.
5. **Exportação para a web**, por `neural-delta track export`, no contrato novo `docs/contratos/track-lap.schema.json`, em `web/public/track/lap.json`. O mesmo comando escreve `web/public/track/session.json`, no contrato `docs/contratos/session-laps.schema.json`, com as oito voltas, os pneus usados, o clima e o melhor tempo de cada setor entre todos os carros da sessão. Os dois derivam de dado de terceiro, então ficam fora do git.
6. **Página `/[locale]/track/`.** Segue o protótipo que o autor aprovou como referência em 2026-12-23. Com os dois arquivos, quatro partes ficam sempre na tela: título e tempo da volta em cima, menu de vistas à direita, faixa dos carros com o controle da volta embaixo, e as condições da pista. No celular, o menu fica embaixo e a faixa sobe para perto do mapa. A troca de idioma e o link para o início continuam na página.
   - **Vista Pista.** Pista em escala, vista de cima, em SVG, em cor neutra e com traço mais grosso que o real para ser legível. A forma e as distâncias ficam em escala. Curvas numeradas, carro como ponto, e ao lado o lugar da pista, a velocidade, a marcha, o acelerador, o freio, os setores e a tabela de voltas.
   - **Linhas finas ao lado da pista**, cada grupo com o próprio interruptor: setores, zonas de aerodinâmica ativa, detecção e ativação da ultrapassagem. Setor roxo é o mais rápido da sessão, e amarelo é setor em que outro carro foi mais rápido.
   - **Posição aproximada, escrita na página.** A fonte dá só o tempo de cada setor, então a divisa sai do tempo medido em cada distância. As zonas de aerodinâmica ativa e da ultrapassagem vêm da imprensa, que não dá os metros.
   - **Vista Tempos.** Tabela no formato de classificação, com posição, diferença, intervalo, volta, setores e as barras dos pneus usados. Escolher um piloto define com quem o primeiro é comparado.
   - **Vista Dados.** Velocidade, diferença de tempo, acelerador, freio e marcha pela distância, com os dois pilotos na mesma cor em toda a página. Clicar num lugar do gráfico leva os carros até lá, também no mapa da vista Pista. Passar o mouse só mostra o valor.
   - **Rodar a volta.** Só com clique, com pausa e com controle deslizante, também pelo teclado. Usa o tempo por ponto do `session.json`. O relógio para no tempo do primeiro, e a volta segue até o oitavo terminar. A faixa dos carros mostra a distância entre os oito como se todos começassem a volta juntos, e a página diz isso.
   - Linha de curvatura mínima opcional, desligada no início, com o rótulo de calculada.
   - Sem `session.json`, a página mostra só a volta de referência: mapa, gráficos e ponto escolhido por clique, teclado ou controle deslizante. Não há tabela, comparação, faixa dos carros, clima, relógio nem volta rodando, e as linhas dos setores ficam neutras. A página diz qual comando rodar.
   - A diferença de tempo é mostrada sem suavização, calculada pela velocidade medida. A página diz que ela é exata na chegada, é aproximada no meio da volta, e que nas curvas lentas uma diferença menor que 0,2 s pode não ser real.
   - Os nomes dos trechos, como S do Senna e Junção, são os nomes públicos dos lugares do autódromo.
   - Pilotos aparecem como Piloto A a Piloto H até o autor escolher os nomes fictícios.
   - Estados de carregando, erro, sucesso e dado ausente, que explica qual comando rodar.
   - Aviso de que a posição lateral real não é pública, e crédito às fontes.

### Direção visual
- Fundo `#000000` com texto `#FFFFFF` no tema escuro, e o inverso no claro. Cinzas neutros, sem tom azulado. Nada de verde.
- O sistema é só preto, branco e cinza: botões, menu, seleção, controles, velocímetro e barras. Não há cor de destaque. Cor aparece só em dado: piloto, pneu, setor e zonas da pista.
- Sem painel com fundo próprio: as partes se separam por linhas finas. Borda de 8 px no que precisar dela.
- Fonte Saira, na largura normal, com licença OFL.
- Sem logo, nome, fonte nem identidade visual da Fórmula 1. A tela de dados da transmissão serve só de referência de organização.
- A visualização da rede neural entra nesta mesma interface na 0.5.0, quando existir rede.

## Fora do escopo
- Traçado real do piloto, pelo motivo da ADR 0012.
- Modelo físico do carro e do pneu, que são da 0.4.0.
- Corrigir a carga aerodinâmica do carro. Esta spec mede, e a correção pede ADR.
- Relevo da pista. A posição varia cerca de 43 m na vertical, e a ADR 0003 usa pista plana. Fica como risco da 0.4.0.
- Outras pistas, outras sessões e publicação do site.
- Visualização da rede neural, que entra na 0.5.0. Antes disso não há rede para mostrar.
- FastF1. O teste com a assinatura F1TV do autor fica para março de 2027, conforme a ADR 0012.
- Camadas bronze, prata e ouro com DuckDB e Polars. As voltas, os pneus e o clima das cinco sessões somam 1,9 MB, e a volta de referência tem menos de 100 KB. `data/raw/` com manifesto e NumPy bastam. A avaliação volta quando uma spec precisar consultar muitas sessões de uma vez, como na calibração do desgaste de pneu.

## Decisões
- ADR 0012, aceita com esta spec: OpenF1 no lugar do FastF1, e posição usada só para a distância. Nas voltas de comparação, a posição serve só para o alinhamento e o instante de partida.
- ADR 0001: a web lê arquivo com contrato, e o domínio não faz I/O.
- ADR 0010: a volta de referência é o conjunto de avaliação fixo. Ela não pode entrar no treino da 0.5.0, que vai imitar outras voltas.
- Identidade real não aparece na interface nem no contrato da web. O número do carro fica no código de download e no manifesto local.

### Mudanças em documentos já aprovados
Entram neste mesmo PR, depois da aprovação do autor.

| Documento | Mudança |
|---|---|
| `docs/roadmap.md`, 0.3.0 | Troca o FastF1 pelo OpenF1 e o traçado real pela velocidade e pelos pedais reais. Tira as camadas de dados da spec e põe a condição de volta |
| `docs/roadmap.md`, 0.4.0 | A validação segue a linha calculada, com a velocidade real. Acrescenta o benchmark do modelo físico na máquina atual do autor e a ADR sobre a carga aerodinâmica, decidida antes de qualquer treino |
| `docs/roadmap.md`, 0.5.0 | A imitação não tem esterçamento medido nem pressão de freio, e não usa a volta de referência |
| `docs/roadmap.md`, 0.6.0, e `docs/produto/visao.md` | O Marco 1 compara com o real o tempo de volta, os setores e a velocidade por distância. O traçado é comparado só com a linha calculada |
| `docs/roadmap.md`, itens sem ordem | Teste do FastF1 contra o OpenF1 a partir de março de 2027 |
| `docs/roadmap.md`, visual da cena | Linhas de corrente que terminam nas duas rodas traseiras, no modo de curva, já no resultado bruto da CFD |
| `docs/produto/glossario.md` | `MinimumCurvatureLine`, linha calculada que minimiza a curvatura. `Telemetry` sem DRS e com o limite da posição |
| `docs/arquitetura/c4.md` | OpenF1 como fonte da telemetria |
| `docs/referencias.md` | OpenF1, racetrack-database, OpenStreetMap e TracingInsights |

## Dependências novas
Na `sim`, nenhuma. O download usa a biblioteca padrão, e o alinhamento usa o SciPy, já presente e permitido fora do domínio.

Na `web`, por decisão do autor em 2026-12-23, para não manter gráfico e controle próprios:

| Biblioteca | Para quê | Licença |
|---|---|---|
| `recharts` 3.11.3 | Gráficos de velocidade, acelerador e freio, com o cursor ligado ao mapa | MIT |
| `@radix-ui/react-slider` 1.7.1 | Controle do ponto da volta | MIT |
| `@radix-ui/react-switch` 1.4.6 | Ligar e desligar as linhas do mapa | MIT |
| `lucide-react` 1.96.0 | Ícones | ISC |
| `@fontsource-variable/saira` 5.3.1 | Fonte da página, servida pelo próprio site | OFL-1.1 |

As quatro primeiras aceitam o React 19. Elas acrescentam JavaScript à página, então entram só na rota da pista, e o relatório traz o tamanho dela depois do build.

| Fonte de dados | Para quê | Licença |
|---|---|---|
| racetrack-database, TU Munique | Pista e linha calculada | LGPL-3.0, com linhas centrais derivadas do OpenStreetMap, que é ODbL e pede crédito |
| OpenF1 | Telemetria, voltas, pneus, clima e direção de prova | CC BY-NC-SA 4.0 |

## Decisões da aprovação
Tomadas pelo autor em 2026-12-23:
- A velocidade e os pedais reais ao longo da pista entram no lugar do traçado real, o que muda a comparação do Marco 1.
- OpenF1 como fonte, com teste do FastF1 a partir de março de 2027.
- A volta de referência é a de 70,763 s do treino livre 2.

Acrescentadas pelo autor em 2026-12-23, depois do protótipo da página:
- Sem post próprio. Sai no post da 0.5.0, junto com a 0.4.0.
- Bibliotecas de componentes para gráficos, controles e ícones.
- Pista em cor neutra, sem escala de calor nem velocidade fixa no mapa, porque o valor escrito parece um limite.
- Setores, aerodinâmica ativa e ultrapassagem marcados por linhas finas ao lado da pista, com roxo no setor mais rápido.
- Tabela de voltas e comparação entre os oito carros mais rápidos da sessão, com contrato e download próprios.
- A interface do protótipo é a referência, e pode mudar até a final.
- Combustível, energia, ultrapassagem e posição lateral serão simulados a partir da 0.4.0.

Acrescentada pelo autor em 2026-12-23, depois das medidas da `sim` com as oito voltas reais:
- O tempo por ponto das voltas de comparação vem da velocidade medida, no lugar da posição.

| Método | Maior erro contra o tempo oficial nas duas divisas de setor | Maior mudança da diferença entre pontos vizinhos, a cada 10 m |
|---|---|---|
| Posição projetada na linha central | 0,274 s | 0,29 s |
| Posição, com o instante de partida corrigido | 0,143 s | 0,27 s |
| Velocidade medida, com o instante de partida corrigido | 0,083 s | 0,055 s |

Prender cada volta também aos tempos oficiais dos setores foi testado e descartado. Conferido na divisa que ficou fora do ajuste, o erro médio quadrático subiu de 0,023 para 0,042 s na segunda divisa e de 0,049 para 0,053 s na primeira. As duas divisas ficam em trecho rápido, então elas não validam as curvas lentas. Ali a incerteza estimada é de 0,11 a 0,15 s, perto de 0,2 s em carros isolados, e a fonte pública não permite mais que isso.

## Critérios de aceite
Os critérios com dado real rodam na máquina do autor, com o resultado no changelog. O CI usa só dado sintético.

| Id | Critério | Como verificar |
|---|---|---|
| CA-01 | Numa pasta `data/` vazia, `data fetch interlagos-2026` baixa todos os arquivos sem conta, com fonte, URL, licença, data e hash no manifesto, e com temporada, evento e sessão nos arquivos do OpenF1, válido contra o contrato | Comando com dado real e teste com servidor falso |
| CA-02 | Rodar de novo não faz nenhuma requisição. Arquivo alterado é recusado com o caminho no erro | Teste do pytest |
| CA-03 | Tempo esgotado, erro 429 ou 500, resposta vazia, grande demais ou malformada encerra com código próprio e não deixa arquivo nem entrada no manifesto | Teste do pytest, um caso por falha |
| CA-04 | O `Track` de um círculo de raio conhecido devolve comprimento, curvatura e largura com erro de até 0,5% | Teste do pytest |
| CA-05 | O `Track` de Interlagos tem de 4300 a 4310 m, fecha sem salto e mantém as bordas sem cruzamento | Comando com dado real, registrado no changelog |
| CA-06 | A volta de referência é a mais rápida do treino livre 2 entre as não anuladas, com pneu de pista seca, e a duração confere com a cronometragem | Comando com dado real, registrado no changelog, e teste com volta anulada mais rápida |
| CA-07 | No alinhamento, com escala 1, a posição fica a no máximo 3 m da linha central na mediana e 7 m no percentil 95. Uma rotação e translação conhecidas são recuperadas com erro de até 0,1 m | Comando com dado real e teste com volta sintética |
| CA-08 | A distância pela integral da velocidade e a diferença para a linha central e para a linha calculada são relatadas. A diferença para a linha calculada é de no máximo 1% | Comando com dado real, registrado no changelog |
| CA-09 | Falha acima de 0,5 s sai marcada como interpolada, e acima de 1,0 s a volta é recusada | Teste do pytest |
| CA-10 | `aero demand` relata cada curva e a reta, com as suposições escritas, e grava a execução no MLflow | Comando com dado real, com a tabela no changelog, e teste com caso calculado à mão |
| CA-11 | O arquivo da web passa no contrato e não tem nome, número, sigla nem equipe do piloto | Teste do pytest e do Vitest |
| CA-12 | Nenhum arquivo em `data/` ou `web/public/track/` está rastreado pelo git | Teste do pytest |
| CA-13 | A página mostra as vistas Pista, Tempos e Dados, com o mapa, a volta e os gráficos ligados, em português e inglês, claro e escuro, com o dado real | Prints no navegador, em desktop e celular. Print que for para `docs/midia/` leva os créditos visíveis e segue a licença das fontes, não a MIT |
| CA-14 | Sem o arquivo, a página explica qual comando rodar. Com arquivo inválido, mostra erro. O build passa nos dois casos | Vitest, navegador e CI |
| CA-15 | O ponto selecionado se move pelo teclado, com valor lido por leitor de tela, e nenhuma informação depende só da cor: o setor mais rápido tem marca escrita, no mapa e na tabela, e nos gráficos o segundo piloto tem linha tracejada, com os nomes na legenda. Sem violação na auditoria automática WCAG 2.2 AA | Auditoria e revisão manual |
| CA-16 | A linha calculada, a posição lateral ausente e os créditos aparecem escritos na página | Navegador e teste das chaves de tradução |
| CA-17 | `track` não importa I/O, rede nem SciPy | Teste de arquitetura |
| CA-18 | O mapa marca os três setores. Numa volta sintética, a divisa calculada fica a no máximo 20 m da divisa conhecida | Vitest e navegador |
| CA-19 | O download traz a melhor volta não anulada dos oito carros mais rápidos da sessão. Falha acima de 0,5 s sai marcada, e acima de 1,5 s a volta de comparação é recusada, sem afetar a volta de referência | Comando com dado real, registrado no changelog, e teste do pytest |
| CA-20 | `session.json` passa no contrato, não tem nome, número, sigla nem equipe, e o melhor tempo de cada setor considera todos os carros da sessão | Teste do pytest e do Vitest |
| CA-21 | A tabela mostra os oito em ordem, com os setores mais rápidos da sessão destacados. Escolher um piloto muda o mapa e os gráficos. No fim da volta, a diferença mostrada é igual à diferença dos tempos oficiais, em milésimos | Vitest e navegador |
| CA-22 | Com `session.json`, a volta só roda com clique, pausa e termina no tempo oficial, com até 0,1 s de diferença entre o relógio da tela e o tempo decorrido | Vitest e navegador |
| CA-23 | Sem `session.json`, ou com ele inválido ou de outro manifesto, a página continua com a volta de referência e diz o que falta | Vitest e navegador |
| CA-24 | Nas voltas de comparação, a diferença para a volta de referência nas duas divisas de setor fica a no máximo 0,1 s da oficial. A divisa é o ponto em que a volta de referência está no próprio tempo oficial de setor. Numa volta sintética sem ruído, com os dois carros na mesma trajetória, com quatro amostras por segundo e diferença conhecida, o erro em qualquer ponto é de no máximo 0,05 s | Comando com dado real, registrado no changelog, e teste do pytest |

A prévia desta spec já mediu, com roteiro descartável: alinhamento de 2,6 m na mediana e 6,5 m no percentil 95, e 4232,9 m pela integral da velocidade. Os limites do CA-07 e do CA-08 partem daí, e a implementação precisa repetir a medida.

## Prévia do diagnóstico da aerodinâmica
O carro atual tem CL·A de 0,39 m² no modo de curva. Carro de fórmula real de referência, em Katz (2006), tem cerca de 4,5 m². Conta feita com densidade de 1,10 kg/m³ e massa suposta de 800 kg.

| Velocidade | Carga do carro do projeto | Carga com CL·A de 4,5 m² | Peso |
|---|---|---|---|
| 150 km/h | 374 N | 4296 N | 7848 N |
| 250 km/h | 1040 N | 11934 N | 7848 N |
| 300 km/h | 1497 N | 17185 N | 7848 N |

- **Curvas: não serve ainda.** Nas quatro curvas feitas entre 228 e 250 km/h na volta real, o carro do projeto pediria do pneu um atrito de 2,3 a 4,4. Com a carga de referência, pediria de 1,0 a 2,2. É estimativa, porque usa a curvatura da linha calculada, e não o traçado do piloto.
- **Retas: plausível.** O arrasto pede cerca de 414 kW a 332 km/h, a velocidade máxima medida.

O CA-10 refaz essa conta no código, com teste. A correção, por geometria nova com CFD ou por calibração, é decidida em ADR na 0.4.0. Nenhuma rede treina antes disso, porque aprenderia a pilotar um carro sem carga.

## Impacto em contrato e schema
- Novo: `docs/contratos/track-lap.schema.json`, versão 1.0.0, escrito neste PR antes do código. Traz a proveniência, os créditos, as bordas, a linha central, a linha calculada e, por ponto da volta, distância, velocidade, acelerador, freio, marcha e se foi interpolado. Distância em metros e velocidade em m/s.
- Novo: `docs/contratos/session-laps.schema.json`, versão 1.0.0, com as oito voltas, os pneus, o clima e os melhores setores. Fica separado para o contrato da volta de referência continuar na 1.0.0. Cada ponto traz também o tempo desde o início da volta.
- `data-manifest.schema.json` não muda. Já tem temporada, evento e sessão, e o código passa a preenchê-los.

## Impacto em segurança
Atualiza `docs/seguranca/modelo-de-ameacas.md`, na fronteira de dados públicos baixados por script:
- **Adulteração do dado na origem:** HTTPS, commit fixo da pista, validação de formato e faixa de valores e hash no manifesto.
- **Resposta que esgota a máquina:** tempo limite, teto de tamanho e no máximo três tentativas, com espera crescente.
- **Desvio para outro endereço:** só os dois hosts previstos, sem seguir redirecionamento para fora deles.
- **Abuso do serviço de terceiro:** respeita 3 requisições por segundo e 30 por minuto. Cliente com nome genérico, sem dado do autor.
- **Dado de terceiro publicado:** `.gitignore` e o CA-12.

Nenhuma credencial nova.

## O que observar
- Log por arquivo baixado, com fonte, tamanho e hash, e log de cada tentativa repetida.
- No alinhamento: erro mediano, percentil 95 e fração de pontos fora das bordas.
- Mudança de formato do OpenF1 aparece como erro de validação com o campo no log.

## Divisão do trabalho
| Escopo | Branch | Worktree | Depende de |
|---|---|---|---|
| `sim`: download, pista, volta, diagnóstico e exportação | `feature/interlagos-sim` | `.worktrees/interlagos-sim` | Esta spec e o contrato na `main` |
| `sim`, segunda entrega: voltas de comparação e `session.json` | `feature/interlagos-voltas` | `.worktrees/interlagos-voltas` | A primeira entrega e esta mudança na `main` |
| `web`: página da pista | `feature/interlagos-web` | `.worktrees/interlagos-web` | O contrato na `main`. Começa com dado sintético, e o CA-13 espera a exportação da `sim` |

## Ações do autor
- Rodar o download e a exportação na própria máquina para o CA-13, ou autorizar a sessão a rodar.

## Changelog

Entregue em cinco PRs: #11 e #13 com o código da `sim`, #14 com a página, e #10 e #12 com as mudanças desta spec aprovadas pelo autor durante a implementação. Verificação completa em `docs/relatorio-0.3.0-sim.md`, `docs/relatorio-0.3.0-sim-voltas.md` e `docs/relatorio-0.3.0-web.md`.

**A interface é provisória.** O autor viu a página com o dado real em 2026-12-23 e a aprovou só como protótipo, porque ela parece um painel de monitoramento. O visual vai ser repensado antes da 0.5.0, conforme o roadmap.

### Resultado de cada critério
Todos passam. Dado real rodado na máquina do autor em 2026-12-23.

| Id | Resultado | Evidência |
|---|---|---|
| CA-01 | Passa | 22 arquivos baixados numa pasta vazia, sem conta, com o manifesto válido no contrato. Teste com servidor falso |
| CA-02 | Passa | A segunda execução manteve os 22 arquivos sem nenhuma requisição. Teste de arquivo alterado recusado com o caminho |
| CA-03 | Passa | Um teste por falha, com código de saída 7, sem arquivo nem entrada no manifesto |
| CA-04 | Passa | Círculo de raio 100 m nos dois sentidos, com comprimento, curvatura e largura dentro de 0,5% |
| CA-05 | Passa | 4304,6 m, maior passo de 5,22 m contando o fechamento, nenhum cruzamento de borda, largura de 8,93 a 17,89 m |
| CA-06 | Passa | Volta 13 do treino livre 2, 70,763 s, pneu macio, não anulada. Setores de 18,315, 36,460 e 15,988 s, que somam 70,763. Teste com volta anulada mais rápida |
| CA-07 | Passa | Mediana de 2,58 m e percentil 95 de 6,58 m, com escala 1. Transformação conhecida recuperada com até 0,1 m |
| CA-08 | Passa | Integral da velocidade de 4232,9 m. Diferença de -1,665% para a linha central, de 4304,6 m, e de -0,004% para a linha calculada, de 4233,1 m |
| CA-09 | Passa | Testes nos dois canais. No dado real, as maiores falhas são de 0,88 s nos dados do carro e 0,82 s na posição |
| CA-10 | Passa | Execução `aee2dd543a5b4d6cb92947db9f0e44c3` no MLflow local, com a tabela abaixo. Teste com caso calculado à mão |
| CA-11 | Passa | `lap.json` real válido no contrato, sem nome, número, sigla nem equipe, no pytest e no Vitest |
| CA-12 | Passa | Teste do pytest e `git ls-files` vazio nas duas pastas depois da exportação real |
| CA-13 | Passa, com o celular emulado | Três vistas com o dado real, em português e inglês, claro e escuro, desktop e 390 px. Prints em `docs/midia/track-*.png`, com os créditos visíveis |
| CA-14 | Passa | Vitest, navegador com arquivo ausente e inválido, e build com e sem o arquivo |
| CA-15 | Passa, sem leitor de tela real | Teclado com `aria-valuetext`, marca escrita no setor mais rápido e segundo piloto tracejado. Auditoria automática WCAG 2.2 AA sem violação em 30 combinações. O contraste da faixa de trecho interpolado, que a auditoria não mede, está nos limites conhecidos |
| CA-16 | Passa | Navegador e teste das chaves de tradução |
| CA-17 | Passa | `import-linter`, com casos que quebram o contrato ao importar I/O, rede e SciPy |
| CA-18 | Passa | Três setores no mapa e divisa a no máximo 20 m na volta sintética |
| CA-19 | Passa | Oito voltas reais baixadas e exportadas. Testes da marcação acima de 0,5 s e da recusa acima de 1,5 s, sem afetar a referência |
| CA-20 | Passa | `session.json` real válido no contrato, sem identidade. Melhores setores de 18,205, 36,460 e 15,988 s, iguais aos dos 21 carros do dado bruto |
| CA-21 | Passa | Oito em ordem, com os setores destacados. No fim da volta, a diferença bate em milésimos com a oficial: +0,253, +0,259, +0,273, +0,321, +0,450, +0,720 e +1,017 s. A mudança no mapa ao trocar de piloto foi conferida com a sessão sintética |
| CA-22 | Passa | Só roda com clique, pausa e termina em 1:10,763. Maior diferença entre o relógio e o tempo decorrido de 0,043 s |
| CA-23 | Passa | Vitest e navegador sem sessão, com sessão inválida, de outro manifesto e com erro do servidor |
| CA-24 | Passa | Erro de até 0,083 s nas divisas, contra 0,1 s. Na volta sintética, até 0,012 s, contra 0,05 s |

Testes: 487 na `sim` e 345 na `web`. No CI, 14 dos 345 são pulados, porque leem o dado real que não está no git.

### Diagnóstico da aerodinâmica, CA-10
Suposições: massa de 800 kg, sendo 724 kg do artigo C4.1 e 76 kg supostos para pneus e combustível, ar seco a 925,5 mbar e 20,0 °C, com 1,0998 kg/m³, CL·A de 0,392 m² no modo de curva e de 4,5 m² no carro de referência, de Katz (2006). A curvatura é a da linha calculada, com média móvel de 21 m, em pista plana. Curva é um trecho de um só lado com pelo menos 2 g laterais por pelo menos 20 m, e a numeração não é a oficial do circuito.

`Atrito` é o que o pneu precisaria ter no pico do trecho, com a carga do carro do projeto e com a de referência. As duas últimas colunas são o ponto mais lento do trecho, com o carro do projeto.

| # | Trecho, m | km/h | Raio, m | g | Carga, N | Atrito | Carga de referência, N | Atrito de referência | km/h no mais lento | Atrito no mais lento |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 268 a 384 | 190 | 113 | 2,50 | 599 | 2,32 | 6875 | 1,33 | 2,01 | 1,60 |
| 2 | 434 a 493 | 159 | 48 | 4,16 | 421 | 3,94 | 4831 | 2,57 | 1,98 | 1,36 |
| 3 | 533 a 760 | 245 | 113 | 4,17 | 996 | 3,70 | 11421 | 1,70 | 1,89 | 1,03 |
| 4 | 1353 a 1485 | 173 | 60 | 3,91 | 497 | 3,68 | 5696 | 2,26 | 2,31 | 1,49 |
| 5 | 1527 a 1673 | 237 | 157 | 2,82 | 936 | 2,52 | 10733 | 1,19 | 1,84 | 0,97 |
| 6 | 1956 a 2221 | 223 | 80 | 4,93 | 831 | 4,46 | 9532 | 2,23 | 2,83 | 1,50 |
| 7 | 2283 a 2345 | 113 | 35 | 2,82 | 211 | 2,75 | 2425 | 2,15 | 2,01 | 1,67 |
| 8 | 2421 a 2499 | 116 | 31 | 3,38 | 225 | 3,28 | 2582 | 2,54 | 2,56 | 2,02 |
| 9 | 2651 a 2686 | 203 | 134 | 2,42 | 685 | 2,22 | 7855 | 1,21 | 1,89 | 1,18 |
| 10 | 2697 a 2779 | 111 | 34 | 2,82 | 204 | 2,75 | 2338 | 2,17 | 1,97 | 1,69 |
| 11 | 2890 a 3085 | 240 | 97 | 4,69 | 959 | 4,18 | 10999 | 1,95 | 1,90 | 1,08 |
| 12 | 3216 a 3281 | 127 | 48 | 2,62 | 268 | 2,53 | 3074 | 1,88 | 1,95 | 1,51 |
| 13 | 3580 a 3733 | 286 | 223 | 2,89 | 1366 | 2,46 | 15664 | 0,97 | 1,73 | 0,71 |

Na reta, a 332 km/h, o arrasto é de 4486 N e pede 414 kW.

- **Curvas rápidas: o carro ainda não serve.** Nos trechos com pico acima de 220 km/h, os de número 3, 5, 6, 11 e 13, ele pediria um atrito de 2,46 a 4,46, contra 0,97 a 2,23 com a carga de referência.
- **Reta: plausível.**
- **O pico é uma estimativa pelo lado de cima.** A linha calculada não é o traçado do piloto. Isso aparece no atrito de referência acima de 2 em curvas que o carro real fez. A sensibilidade à suavização e à posição está no relatório da `sim`.

### Exceção aceita pela orquestradora na revisão
- Os tipos do cliente da `web` são escritos à mão, e o `AGENTS.md` pede tipos gerados do contrato. Testes comparam as propriedades e as enumerações com os contratos. Um gerador seria dependência nova fora desta spec, e a página da aerodinâmica já fazia o mesmo.

### Limites conhecidos
- A diferença de tempo no meio da volta é aproximada. Nas curvas lentas a incerteza estimada é de 0,11 a 0,15 s, perto de 0,2 s em carros isolados, e a página diz isso.
- Uma amostra de posição que salta para a frente desloca o instante de partida sem recusar a volta. As oito voltas exportadas foram conferidas e não têm o problema. A regra de recusa fica para a spec que trouxer outra sessão.
- A faixa de trecho interpolado tem contraste de 1,31:1 no claro e 1,35:1 no escuro, abaixo dos 3:1 da WCAG 1.4.11. Fica para o redesenho.

### Não verificado
- Celular de verdade, leitor de tela, Safari e Firefox.
- Os comandos novos pelo Docker Compose. Eles rodaram com dado real pelo `uv`, no Windows, e a imagem da `sim` foi construída e verificada no CI.
- A causa de uma falha isolada do teste do log do `smoke`, que não se repetiu. O teste agora mostra o código de saída e o log, para a próxima falha trazer a causa.
