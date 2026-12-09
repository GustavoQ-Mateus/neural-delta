# ADR 0007, geometria do carro

Status: Aceita
Data: 2026-12-08

## Contexto
A CFD precisa de uma geometria fechada e limpa, e o vídeo precisa de um carro que pareça um carro de fórmula atual, sem pintura nem traço de equipe real, conforme a seção 20 do `AGENTS.md`. Modelos 3D de terceiros raramente são fechados o bastante para gerar malha, e cada um traria uma licença para conferir.

O regulamento técnico não desenha o carro. Ele define dimensões máximas e mínimas e **volumes de referência**, regiões do espaço onde cada peça tem de caber, dados por coordenadas no Apêndice C2. Cada equipe desenha a própria forma dentro desses limites.

## Decisão
Geometria própria, gerada por script em Python, o mais próxima possível de um carro de 2026, construída dentro dos limites da FIA 2026 Section C [Technical] Issue 21, de 19/10/2026, conforme a ADR 0008. O script tem versão, e cada geometria gerada tem hash.

### O que o regulamento fixa
| Item | Limite | Artigo |
|---|---|---|
| Sistema de coordenadas | X para trás, Y para a direita do piloto, Z para cima, em mm | C2.1 |
| Largura | Nenhuma parte além de 950 mm do plano de simetria, exceto pneus, rodas e peças presas às rodas | C2.3, largura |
| Altura do fundo | Nenhuma parte abaixo dos volumes do assoalho, exceto a prancha | C2.3, altura |
| Entre-eixos | No máximo 3400 mm | C2.3, entre-eixos |
| Posição do eixo dianteiro | Entre 0 e 150 mm atrás da frente da célula de sobrevivência | C2.3, posição da roda dianteira |
| Posição do cockpit | De 1830 a 2030 mm atrás da frente da célula de sobrevivência | C2.3, posição do cockpit |
| Asa dianteira | Perfis dentro de RV-FW-PROFILES | C3.10 e Apêndice C2, item 22 |
| Asa traseira | Perfis dentro de RV-RW-PROFILES, entre XR 165 e 630, Y até 575 e Z de 725 a 880, com o corte inferior definido | C3.11 e Apêndice C2, item 30 |
| Assoalho | Dentro dos volumes RV-FLOOR do Apêndice C2 | C3.5 e Apêndice C2 |
| Aerodinâmica ativa | Duas posições fixas, modo de curva e modo de reta. O modo de reta reduz a incidência dos flaps. Transição de no máximo 400 ms | C3.10.10 e C3.11.6 |
| Rodas | Medidas do aro | C10.7 |
| Massa mínima | 724 kg mais a massa nominal dos pneus, 726 kg na classificação | C4.1 |
| Distribuição de massa | Pelo menos 44% no eixo dianteiro e 54% no traseiro, sobre a massa mínima | C4.2 |

### O que fica livre, interpretação do projeto
- O perfil de cada elemento das asas, o número de elementos dentro do permitido e o ângulo de incidência.
- Quanto o modo de reta reduz a incidência. O regulamento exige só que reduza e que a redução seja sempre a mesma.
- A forma dos túneis do assoalho, das laterais, da cobertura do motor e das placas laterais das asas, dentro dos volumes.
- A forma do pneu. As medidas externas vêm do fornecedor, não da Section C, e entram por fonte pública citada.

### Simplificações assumidas
- Corpo fechado, sem entradas e saídas de arrefecimento.
- Sem retrovisores, câmeras, antenas nem detalhes de suspensão. Braços de suspensão como perfis simples.
- Piloto e halo como formas simples.
- Rodas sólidas, com a rotação representada na condição de contorno da CFD.

O README e a vitrine dizem que o carro é uma interpretação própria dentro dos limites do regulamento, não a réplica de um carro real, e listam o que é fixado e o que é livre.

## Alternativas descartadas
- **Modelo 3D licenciado de terceiros.** Malha raramente fechada, licença a conferir peça por peça e risco de traço de equipe real.
- **Volumes de referência como o próprio carro.** Daria um carro em forma de caixas, sem perfil de asa, e a CFD não mostraria nada parecido com a realidade.
- **CAD oficial dos volumes da FIA.** Disponível só para equipes, conforme o item 1.6 do Apêndice C2.

## Consequências
- Os números de carga aerodinâmica e arrasto valem para esta geometria. Comparação com carro real só como ordem de grandeza.
- A geometria pode melhorar em specs futuras, com nova versão e nova CFD.
- Um teste verifica que a geometria gerada respeita cada limite da tabela acima.

## Referências
- FIA 2026 F1 Regulations, Section C [Technical], Issue 21, 19/10/2026, artigos C2.1, C2.3, C3.5, C3.10, C3.11, C4.1, C4.2, C10.7 e Apêndice C2.
