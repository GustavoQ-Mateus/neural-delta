# Relatório 0.3.0, sim, voltas de comparação

Spec: `docs/specs/spec-v0.3.0.md`
Branch: `feature/interlagos-voltas`, a partir do commit `3e0a966`, com a `main` em `45c5948` incorporada
Worktree: `.worktrees/interlagos-voltas`
Verificado em: Windows 11, Python 3.14.10, uv 0.13.14, em 2026-12-23

## O que foi feito
- `data fetch interlagos-2026` baixa os dados do carro e a posição da melhor volta não anulada dos outros sete carros mais rápidos, em arquivos nomeados pela ordem do tempo, sem número de carro.
- As voltas de comparação usam o alinhamento e a linha de chegada da volta de referência, com limite de falha de 1,5 s nos dois canais. O da referência continua em 1,0 s.
- O tempo de cada ponto das voltas de comparação vem da velocidade medida, como no item 3 da spec. A posição serve só para o alinhamento e o instante de partida.
- `track export` escreve `session.json` ao lado do `lap.json`, com as voltas, os pneus, o clima e o melhor tempo de cada setor entre todos os carros.
- O log do comando traz, por volta de comparação, o alinhamento, o instante de partida, a discordância entre as duas estimativas dele, as amostras de posição que não avançam e o erro nas duas divisas de setor.
- Se uma volta de comparação é recusada, o `session.json` não é escrito, o antigo é removido, o log diz a posição na ordem e o motivo, o `lap.json` sai normalmente e o comando termina com código 5, ou 4 se faltar arquivo.
- Modelo de ameaças atualizado com os arquivos novos.

## Exportação com o dado real
Do commit `f0de739`, com a árvore limpa, código de saída 0 e nenhum aviso no log. Os dois arquivos têm a mesma proveniência, com o manifesto `2abc0827`. Ficam em `web/public/track/`, ignorados pelo git.

| Arquivo | Bytes | Limite do contrato | Conteúdo |
|---|---|---|---|
| `lap.json` | 110.066 | 1 MB | 431 amostras, idêntico ao da primeira entrega fora a proveniência |
| `session.json` | 381.963 | 2 MB | 8 voltas de 431 amostras nas mesmas distâncias, a última em 4294,6 m de 4304,6 m |

Os dois passam nos contratos. A volta A do `session.json` é igual à do `lap.json`, e o arquivo não tem nome, número, sigla nem equipe. Melhores setores da sessão: 18,205, 36,460 e 15,988 s. Contar ou não as voltas sem tempo total (21 têm setor) e as anuladas não muda o resultado nesta sessão. Clima, medianas: ar 20,0 °C, pista 34,6 °C, umidade 88,1%, vento 1,9 m/s.

## Medidas das oito voltas
| Volta | Tempo s | Mediana m | P95 m | Fora das bordas | Maior falha, carro s | Maior falha, posição s | Instante de partida s | Discordância das duas estimativas s | Erro em S1 s | Erro em S2 s | Pontos interpolados |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 70,763 | 2,58 | 6,58 | 8,2% | 0,88 | 0,82 | 0 | | | | 17 |
| B | 71,016 | 2,49 | 6,17 | 6,7% | 0,88 | 0,62 | -0,113 | 0,023 | +0,030 | +0,019 | 12 |
| C | 71,022 | 2,54 | 6,51 | 5,6% | 0,76 | 0,82 | -0,248 | 0,064 | +0,083 | -0,033 | 12 |
| D | 71,036 | 2,58 | 6,62 | 5,6% | 1,08 | 1,18 | -0,021 | 0,008 | +0,028 | -0,024 | 16 |
| E | 71,084 | 2,50 | 6,45 | 6,5% | 0,88 | 0,72 | -0,077 | 0,012 | +0,059 | -0,009 | 9 |
| F | 71,213 | 2,50 | 6,63 | 6,3% | 0,88 | 0,82 | -0,157 | 0,002 | +0,022 | -0,008 | 14 |
| G | 71,483 | 2,56 | 6,63 | 6,4% | 1,00 | 1,04 | -0,059 | 0,037 | +0,019 | -0,037 | 24 |
| H | 71,780 | 2,46 | 6,30 | 7,9% | 0,88 | 0,82 | -0,199 | 0,116 | +0,061 | -0,010 | 17 |

- Um ajuste próprio por volta moveria os pontos no máximo 0,81 m e a mediana no máximo 0,11 m. Por isso vale o alinhamento da volta A.
- A volta H tem uma amostra de posição que anda 2,12 m para trás em 59,01 s, a 150 km/h. Ela é contada no log e não recusa a volta.
- Na volta A os pontos interpolados vêm das falhas dos dois canais. Nas outras, só das falhas do canal de velocidade e pedais.

### Diferença para a volta A
| Volta | Oficial s | No último ponto s | Maior diferença ao longo da volta s | Maior passo em 10 m s | Trocas de sinal |
|---|---|---|---|---|---|
| B | 0,253 | +0,255 | 0,376 | 0,050 | 3 |
| C | 0,259 | +0,260 | 0,263 | 0,052 | 8 |
| D | 0,273 | +0,273 | 0,296 | 0,035 | 2 |
| E | 0,321 | +0,319 | 0,319 | 0,033 | 7 |
| F | 0,450 | +0,450 | 0,450 | 0,032 | 1 |
| G | 0,720 | +0,713 | 0,713 | 0,055 | 4 |
| H | 1,017 | +1,013 | 1,013 | 0,023 | 1 |

Na linha de chegada a diferença é a oficial por construção.

## Como o tempo é calculado
As medidas desta seção e das duas seguintes saíram de roteiros descartáveis em `data/analysis/`, fora do git.

Três formas de calcular o tempo em cada distância, contra as diferenças oficiais nas duas divisas de setor (14 valores, 7 carros). Nesta comparação, a divisa de cada método fica na média das distâncias dos oito carros no instante oficial do setor.

| Método | Média s | RMS s | Máximo s | Maior passo em 10 m, s | Trocas de sinal, máximo |
|---|---|---|---|---|---|
| 1. Posição projetada, origem em cada carro | +0,059 | 0,111 | 0,274 | 0,285 | 38 |
| 2. Posição, instante de partida corrigido | +0,031 | 0,072 | 0,143 | 0,273 | 45 |
| 3. Velocidade sobre o eixo da volta A, instante corrigido | +0,015 | 0,039 | 0,083 | 0,055 | 8 |

- No método 1 há saliências nas curvas lentas, de até 0,99 s na volta C, que termina 0,26 s atrás. Elas acompanham a distância entre a posição do carro no instante de partida e a linha de chegada (correlação de +0,68 a +0,91 em três curvas). No método 3 a correlação fica entre -0,21 e -0,30, que com sete carros não se distingue de zero.
- A documentação do OpenF1 diz do início da volta: "This date is approximate". As medidas mostram erros de até 0,25 s.

### O método adotado
1. Alinhar e projetar a posição de cada volta como a da volta A, com a distância contada da linha de chegada de A.
2. Instante de partida do carro `i`: `t0 = (t(0) + t(L) - T) / 2`, em que `t(d)` é o instante, em relação ao `date_start`, em que a posição passa pela distância `d`, `L` é o comprimento da pista e `T` o tempo oficial. Para A, `t0 = 0`.
3. Integrar a velocidade do carro no tempo, de `t0` a `t0 + T`, o que dá `d_i(t)` e o total `S_i`.
4. Para cada distância `d` da grade, achar o instante `t_A(d)` da volta A pela posição, e a fração `s_A(d) / S_A` da volta que a integral da velocidade de A dá nesse instante.
5. O tempo do carro `i` em `d` é o instante em que `d_i` chega a `S_i * s_A(d) / S_A`. Velocidade, acelerador, freio e marcha dele saem desse mesmo instante.

**Suposição:** em cada lugar, todos percorreram a mesma fração da própria volta. O traçado de cada carro não é público.

### Ancoragem nos setores, testada e descartada
Corrigir o eixo de cada volta para ela passar nas divisas exatamente nos próprios tempos oficiais. Conferido na divisa que ficou fora do ajuste, com as divisas tiradas da volta A:

| Divisa conferida | Sem ancoragem, RMS e máximo s | Linear por trechos | Contínua |
|---|---|---|---|
| S2, ancorando S1 e a chegada | 0,023 e 0,037 | 0,042 e 0,075 | 0,066 e 0,117 |
| S1, ancorando S2 e a chegada | 0,049 e 0,083 | 0,053 e 0,092 | 0,057 e 0,101 |

- A correção pedida era de até 9,5 m por trecho, com o mesmo sinal nas sete voltas, o que aponta para a referência comum.
- As divisas da própria volta A são conhecidas a cerca de 4 m: ela dá 1238,3 e 3180,9 m, e as médias dos oito carros vão de 1234,8 a 1239,4 m e de 3177,3 a 3182,1 m.
- Corrigir cada carro pelo próprio atraso entre os canais também foi testado: o ganho foi de 0,002 a 0,003 s no RMS.
- `i1_speed`, `i2_speed` e `st_speed` não servem de conferência. A documentação não diz onde ficam os pontos, e o `i2` fica em média 20 km/h acima da velocidade dos oito carros no instante do setor.

## Incerteza nas curvas lentas
Em 380, 2367 e 2777 m, o RMS de cada origem, perturbando o método adotado:

| Origem | Como foi estimada | RMS s |
|---|---|---|
| Atraso entre o canal de velocidade e a posição, de -0,01 a -0,13 s conforme o carro | Corrigindo cada carro pelo atraso medido | 0,09 a 0,12 |
| Instante de partida | Deslocando `t0` pela metade da discordância das duas estimativas | 0,05 a 0,07 |
| Amostragem | Usando só metade das amostras, o que exagera | até 0,09 |
| Trajetória diferente | Não dá para separar com este dado | |

Somando como estimativa: cerca de 0,11 s em 380 m e 0,15 s em 2367 e 2777 m, com carros isolados perto de 0,2 s. A conferência nas divisas não vale para as curvas lentas: as duas ficam em trecho rápido, a 313 e 225 km/h.

## Critérios de aceite
| Id | Resultado | Como foi verificado |
|---|---|---|
| CA-01, arquivos novos | Verificado | Dado real em pasta vazia, no commit `f0de739`: 22 arquivos baixados, iguais aos anteriores |
| CA-02, arquivos novos | Verificado | Com dado real no mesmo commit, a segunda execução manteve os 22, sem requisição. Teste de arquivo alterado recusado antes de qualquer requisição |
| CA-03, arquivos novos | Verificado | Um teste por falha num arquivo de outro carro, sem arquivo nem entrada no manifesto |
| CA-12, arquivos novos | Verificado | `git check-ignore` nos arquivos gerados e o teste que já existia |
| CA-19 | Verificado | Oito voltas reais baixadas e exportadas. Testes da marcação acima de 0,5 s e da recusa acima de 1,5 s, sem afetar a referência |
| CA-20 | Verificado na parte da `sim` | Teste do pytest e o arquivo real: contrato, ausência de identidade e melhor setor de todos os carros. A parte do Vitest é da `web` |
| CA-24 | Verificado | Dado real: maior erro nas divisas 0,083 s, contra o limite de 0,1. Volta sintética com frenagem de 45 m/s², 4 amostras por segundo, semente fixa e `date_start` errado em 0,2 s: maior erro 0,012 s, contra o limite de 0,05, e até 0,032 s em outras sete sementes |

## Verificação
No estado final da branch: `uv sync --locked`, `ruff check`, `ruff format --check`, `pyright` sem erros e `pytest` com 487 aprovados e 1 aviso. Depois de `f0de739` só mudaram testes e este relatório.

**Teste instável, corrigido.** `test_export_writes_the_web_file_in_the_repository_and_logs_the_quality` falhou uma vez numa rodada parcial. A causa, achada pela orquestradora: ele procurava o número do carro no evento de log inteiro, com o carimbo de hora, e os microssegundos contêm "77" em cerca de 1 a cada 22 execuções. O teste já estava assim na `main`. O teste da volta recusada tinha o mesmo defeito com "88". Os dois agora fixam um carimbo com os dois números, falharam com ele antes da correção e afirmam os campos e valores esperados sem o carimbo. Os outros testes de identidade só olham textos sem hora nem valor que mude entre execuções.

**Falha sem causa conhecida.** `test_every_log_line_is_json_and_carries_the_run_id_during_the_run`, do comando `smoke`, falhou numa execução da suíte completa porque o processo terminou sem escrever o identificador. O teste e o código dele são iguais aos da `main`. Não se repetiu em seis execuções do arquivo nem na suíte completa seguinte. O teste não mostrava o código de saída nem o log, e agora mostra, para a próxima falha trazer a causa.

## Revisão antes do PR
`/code-review medium` sobre `origin/main...HEAD`, com oito apontamentos.

| Apontamento | Destino |
|---|---|
| Volta incompleta de um carro fora dos oito recusava a sessão e o download | Corrigido, com teste |
| `--output` com o nome `session.json` fazia a sessão gravar por cima da volta | Corrigido, com teste |
| Falha de posição na passagem pela linha, fora da janela da volta, distorcia o instante de partida | Corrigido: falha acima de 1,5 s no ponto da passagem recusa a volta. Com teste |
| Valor nulo de clima que o `lap.json` não usa impedia a exportação dele | Corrigido, com teste |
| Volta incompleta de um carro de comparação saía no log como volta de referência | Corrigido: o log é `lap_selection_refused` e diz a posição na ordem |
| Relatório descrevia o método antigo | Corrigido neste documento |
| `session.json` antigo apagado antes de o `lap.json` ser escrito | Descartado: a ordem garante que ele nunca fique ao lado de um `lap.json` novo, mesmo com o processo interrompido, e o arquivo se recria com o comando |
| Uma amostra de posição que salta para a frente desloca o instante de partida sem recusar a volta | Não corrigido, por decisão da orquestradora. Ver os limites conhecidos |

## Linhas para `docs/referencias.md`
| Item | Onde | Link | Licença | Consulta |
|---|---|---|---|---|
| Distância percorrida pela integral da velocidade no tempo, técnica documentada no FastF1 (`Telemetry.add_distance` e `integrate_distance`), sem uso do código | Spec 0.3.0, tempo das voltas de comparação | https://docs.fastf1.dev/core.html | MIT | 2026-12-23 |
| Regra do trapézio composta | Spec 0.3.0, integral da velocidade | https://numpy.org/doc/stable/reference/generated/numpy.trapezoid.html | BSD-3-Clause | 2026-12-23 |

## Desvios
- Quando o `session.json` é recusado, o comando termina com código diferente de zero, mesmo com o `lap.json` escrito, para a falta do arquivo não passar despercebida.
- Na volta A a velocidade entre duas amostras é linear na distância, como na primeira entrega. Nas voltas de comparação ela é a do instante, linear no tempo.

## O que não foi verificado
- CI no Linux e imagem Docker, porque não houve push.
- A tela da `web` com o `session.json` real.

## Limites conhecidos
- **Salto de posição para a frente.** As amostras boas seguintes são descartadas como se não avançassem, e uma passagem pela linha pode ser interpolada até o ponto errado. O comando não recusa a volta. O log mostra a discordância entre as duas estimativas do instante de partida e a contagem de amostras descartadas. Não afeta o `session.json` gerado: de B a G não há amostra descartada, e a única de H está em 59 s, longe das duas passagens pela linha.
- Proposta para quando entrar outra sessão: recusar a volta quando as duas estimativas discordarem mais de 0,25 s. No dado atual a maior discordância é de 0,116 s. A regra não foi criada porque há um conjunto de dados só e as oito voltas foram conferidas.
