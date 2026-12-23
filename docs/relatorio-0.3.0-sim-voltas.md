# Relatório 0.3.0, sim, voltas de comparação

Spec: `docs/specs/spec-v0.3.0.md`
Branch: `feature/interlagos-voltas`, a partir do commit `3e0a966`
Worktree: `.worktrees/interlagos-voltas`
Verificado em: Windows 11, Python 3.14.10, uv 0.13.14, em 2026-12-23

**Parcial.** A origem do tempo por ponto está em decisão com o autor. Até lá o código usa a posição, que é o que a spec descreve.

## O que foi feito
- `data fetch interlagos-2026` baixa os dados do carro e a posição da melhor volta não anulada dos outros sete carros mais rápidos, em arquivos nomeados pela ordem do tempo, sem número de carro.
- As voltas de comparação usam o alinhamento e a linha de chegada da volta de referência, com limite de falha de 1,5 s nos dois canais. O da referência continua em 1,0 s.
- `track export` escreve `session.json` ao lado do `lap.json`, com as voltas, os pneus, o clima e o melhor tempo de cada setor entre todos os carros.
- Se uma volta de comparação é recusada, o `session.json` não é escrito, o antigo é removido, o log diz a posição na ordem e o motivo, o `lap.json` sai normalmente e o comando termina com código 5, ou 4 se faltar arquivo.
- Modelo de ameaças atualizado com os arquivos novos.

## Medidas das oito voltas
Dado real, baixado em 2026-12-23: 8 arquivos da primeira entrega mantidos e 14 novos. O `lap.json` gerado pelo código novo é idêntico ao da primeira entrega, fora a proveniência.

Deslocamento é onde a posição do carro está, no instante de partida da cronometragem, em relação à linha de chegada da volta A.

| Volta | Tempo s | Mediana m | P95 m | Fora das bordas | Maior falha, carro s | Maior falha, posição s | Deslocamento m |
|---|---|---|---|---|---|---|---|
| A | 70,763 | 2,58 | 6,58 | 8,2% | 0,88 | 0,82 | 0 |
| B | 71,016 | 2,49 | 6,17 | 6,7% | 0,88 | 0,62 | +13,7 |
| C | 71,022 | 2,54 | 6,51 | 5,6% | 0,76 | 0,82 | +24,2 |
| D | 71,036 | 2,58 | 6,62 | 5,6% | 1,08 | 1,18 | +1,5 |
| E | 71,084 | 2,50 | 6,45 | 6,5% | 0,88 | 0,72 | +6,2 |
| F | 71,213 | 2,50 | 6,63 | 6,3% | 0,88 | 0,82 | +13,5 |
| G | 71,483 | 2,56 | 6,63 | 6,4% | 1,00 | 1,04 | +3,5 |
| H | 71,780 | 2,46 | 6,30 | 7,9% | 0,88 | 0,82 | +15,9 |

- Um ajuste próprio por volta moveria os pontos no máximo 0,81 m e a mediana no máximo 0,11 m. Por isso vale o alinhamento da volta A.
- **A volta H é recusada pelo código atual:** uma amostra de posição anda 2,12 m para trás em 59,01 s, a 150 km/h. Os números dela na tabela e nas comparações abaixo vêm de um roteiro que descarta essa amostra. Com o dado real, hoje, o `session.json` não sai.
- Melhores setores da sessão: 18,205, 36,460 e 15,988 s. Contar ou não as voltas sem tempo total (21 têm setor) e as anuladas não muda o resultado nesta sessão.
- Clima, medianas: ar 20,0 °C, pista 34,6 °C, umidade 88,1%, vento 1,9 m/s.
- Com a amostra da volta H tolerada, o documento das oito voltas passa no contrato, tem 382 KB, a volta A é igual à do `lap.json` e não há nome, número nem equipe.

## Diferença de tempo entre os carros
Três formas de calcular o tempo em cada distância, contra as diferenças oficiais nas duas divisas de setor (14 valores, 7 carros). A divisa de cada método fica na média das distâncias dos oito carros no instante oficial do setor.

| Método | Média s | RMS s | Máximo s | Maior passo em 10 m, s | Trocas de sinal, máximo |
|---|---|---|---|---|---|
| 1. Posição, origem em cada carro (código atual) | +0,059 | 0,111 | 0,274 | 0,285 | 38 |
| 2. Posição, instante de partida corrigido | +0,031 | 0,072 | 0,143 | 0,273 | 45 |
| 3. Velocidade sobre o eixo da volta A, instante corrigido | +0,015 | 0,039 | 0,083 | 0,055 | 8 |

- No método 1 há saliências nas curvas lentas, de até 0,99 s na volta C, que termina 0,26 s atrás. Elas acompanham o deslocamento da tabela (correlação de +0,68 a +0,91 em três curvas). No método 3 a correlação fica entre -0,21 e -0,30, que com sete carros não se distingue de zero.
- A leitura disso é que o instante de início da volta na fonte erra até uns 0,25 s. É uma hipótese que os números sustentam, e não um fato confirmado pela fonte.
- **Incerteza que sobra.** No método 3, a saliência média nas três curvas mais lentas é de 0,09 a 0,14 s, e a maior de 0,24 s. Abaixo disso a diferença numa curva lenta não quer dizer nada.

### Como repetir o método 3
1. Alinhar e projetar cada volta como a volta A, com a distância contada da linha de chegada de A.
2. Instante de partida do carro `i`: `t0 = (t(0) + t(L) - T) / 2`, em que `t(d)` é o instante, em relação ao `date_start`, em que a posição passa pela distância `d`, `L` é o comprimento da pista e `T` o tempo oficial. Para A, `t0 = 0`.
3. Integrar a velocidade do carro no tempo, de `t0` a `t0 + T`, o que dá `d_i(t)` e o total `S_i`.
4. Para cada distância `d` da grade, achar o instante `t_A(d)` da volta A pela posição, e o percurso `s_A(d)` que a integral da velocidade de A dá nesse instante.
5. O tempo do carro `i` em `d` é o instante em que `d_i` chega a `s_A(d) * S_i / S_A`. Velocidade, acelerador, freio e marcha dele saem desse mesmo instante.

**Suposição:** em cada lugar, todos percorreram a mesma fração da própria volta.

## Critérios de aceite
| Id | Resultado | Como foi verificado |
|---|---|---|
| CA-01, arquivos novos | Verificado | Dado real em pasta vazia: 22 arquivos baixados, iguais aos anteriores, e a segunda execução manteve os 22 |
| CA-02, arquivos novos | Verificado | Testes: segunda execução sem requisição e arquivo alterado recusado antes de qualquer requisição |
| CA-03, arquivos novos | Verificado | Um teste por falha num arquivo de outro carro, sem arquivo nem entrada no manifesto |
| CA-12, arquivos novos | Verificado | `data/` e `web/public/track/` ignorados pelo git, com o teste que já existia |
| CA-19 | Parcial | Download das oito voltas com dado real e testes do limite de 1,5 s, sem afetar a referência. A volta H ainda é recusada |
| CA-20 | Verificado só com dado sintético, na parte da `sim` | Contrato, ausência de identidade e melhor setor de todos os carros. A parte do Vitest é da `web` |

## O que não foi verificado
- Exportação do `session.json` com o dado real, porque a volta H é recusada.
- CI no Linux e imagem Docker.

## Pendências para o autor ou para a orquestradora
- Fonte do tempo por ponto. A opção 3 muda o item 3 da spec, que manda usar a mesma projeção na linha central.
- O código de saída quando o `session.json` é recusado é diferente de zero, para a falta do arquivo não passar despercebida.
