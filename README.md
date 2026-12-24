**Português** | [English](README.en.md)

# Neural Delta

Simulador de corrida em que redes neurais pilotam carros com física real, aprendem o próprio traçado e simulam a próxima corrida para prever o resultado.

## Status
As specs 0.2.0 e 0.2.1 entregaram a simulação aerodinâmica: um carro de fórmula próprio construído dentro dos limites do regulamento de 2026, CFD na AWS nos dois modos da aerodinâmica ativa, um modelo de forças para a física e uma cena 3D no navegador. A spec 0.3.0 trouxe Interlagos e voltas reais de 2026, com uma página que mostra e compara essas voltas. Ainda não há rede neural, carro andando na pista nem corrida. O plano está em [`docs/roadmap.md`](docs/roadmap.md).

## Por que existe
Previsão de corrida costuma vir de estatística sobre quem larga na frente. O Neural Delta tenta o contrário: simular o fim de semana inteiro com física calibrada pela telemetria real e pilotos virtuais que aprenderam o estilo de cada piloto real, e depois conferir a previsão com a corrida de verdade.

## Simulação aerodinâmica
![O carro no modo de curva com a pressão na superfície, linhas do escoamento, esteira e setas das forças](docs/midia/aero-pt-BR-dark-desktop.png)

O carro é gerado por um script em Python e o ar em volta dele é calculado com o OpenFOAM numa máquina da AWS criada para a execução e destruída logo depois. O site mostra o resultado em 3D: a pressão na superfície, linhas do escoamento, a esteira atrás do carro e setas da carga aerodinâmica e do arrasto, trocando entre os dois modos da aerodinâmica ativa de 2026.

### O que o regulamento fixa e o que é interpretação nossa
O regulamento técnico de 2026 da FIA não desenha o carro. Ele define limites e volumes de referência, e cada equipe desenha a própria forma dentro deles ([ADR 0007](docs/adr/0007-geometria-do-carro.md)).

- **Fixado pelo regulamento:** sistema de coordenadas, largura máxima, altura do fundo, entre-eixos, posição do eixo dianteiro e do cockpit, os volumes da asa dianteira, da asa traseira e do assoalho, e as duas posições da aerodinâmica ativa, com transição de no máximo 400 ms.
- **Interpretação nossa:** o perfil e a incidência de cada elemento das asas, quanto o modo de reta reduz a incidência, a forma dos túneis do assoalho, das laterais, da cobertura do motor e das placas laterais, e a forma do pneu, tirada das medidas públicas dos pneus.
- **Simplificado:** corpo fechado sem entradas de arrefecimento, sem retrovisores, câmeras nem detalhes de suspensão, piloto e halo como formas simples, e rodas sólidas com a rotação como condição de contorno.

O carro não é a réplica de nenhum carro real.

### Resultados
RANS permanente com o modelo k-omega SST a 70 m/s, área de referência de 1,365188 m², geometria 1.0.2, 7000 iterações por execução. Os coeficientes são a média das últimas 6000 iterações de um solver permanente, não a média de um escoamento transiente, e a incerteza `2u` dessa média vem de médias de lotes.

| Modo | Malha | Células | Cd (2u) | Cl (2u) | Convergiu |
|---|---|---|---|---|---|
| Curva | fine | 5.892.130 | 0,741257 (0,001235) | -0,287375 (0,006692) | Sim |
| Curva | standard | 3.757.353 | 0,712861 (0,001206) | -0,331494 (0,005404) | Não, Cl não estacionário |
| Reta | standard | 3.761.446 | 0,702581 (0,001381) | -0,163468 (0,002408) | Sim |

O modo de reta tem menos arrasto e cerca de metade da carga aerodinâmica do modo de curva. Entre as duas malhas da curva, o Cd difere 3,8% e o Cl 6,0% do Cd da `fine`, então a malha ainda não é fina o bastante para o Cl. A cena do site usa a malha `fine` no modo de curva e a `standard` no modo de reta, então os dois modos vêm de malhas diferentes. Esses pontos em aberto estão no roadmap, para uma correção futura da CFD.

### Comparado com um carro real
A nossa carga aerodinâmica fica longe da de um carro de fórmula real. Katz (2006, Tabela 1, citando Page 2000) dá cerca de 5000 lb de carga a 200 mph para um carro do tipo Indy num circuito misto, o que dá cerca de 4,5 m² de CL·A com o ar ao nível do mar. O nosso carro no modo de curva tem CL·A de 0,287 × 1,365 ≈ 0,39 m², cerca de 11 vezes menos, e uma razão entre carga e arrasto de 0,39. Causas possíveis são os perfis e incidências próprios das asas, o assoalho simplificado e o corpo fechado, mas a causa ainda não foi isolada. A validação física da aerodinâmica contra dado real está planejada para a spec 0.4.0.

Não há números absolutos oficiais de 2026. As metas públicas só dão a direção: a FIA anunciou em 2024 cerca de 30% menos carga aerodinâmica e 55% menos arrasto que o carro anterior, e uma atualização posterior da Fórmula 1 falou em cerca de 15 a 30% menos carga e até 40% menos arrasto. As fontes estão em [`docs/referencias.md`](docs/referencias.md).

### Como rodar
- **Ver a cena:** suba o site e abra http://localhost:3000/pt-BR/aero. A cena publicada fica em `web/public/aero/`.
- **Gerar a geometria:** `docker compose run --rm sim geometry build`. A geometria oficial é a gerada no contêiner, porque os arquivos diferem entre Windows e Linux.
- **Rodar a CFD na AWS:** siga o runbook [`docs/operacao/cfd-na-aws.md`](docs/operacao/cfd-na-aws.md). O `nd_cloud up` mostra o preço, a duração e o custo estimados e um teto antes de criar qualquer coisa, e o `nd_cloud leftovers` confere que nada ficou depois do `destroy`. As três execuções oficiais custaram cerca de US$ 12 antes dos créditos.
- **Pós-processar e exportar a cena:** `neural-delta aero postprocess --bucket-url <url> <pasta>...` confere a convergência e registra cada execução no MLflow, e `neural-delta aero scene --output <pasta> <pasta-do-modo>...` grava a cena do site.

## Interlagos com voltas reais
![Mapa de Interlagos com os setores, o painel da volta e a tabela dos oito carros mais rápidos da sessão](docs/midia/track-map-pt-BR-dark-desktop.png)

O projeto baixa a pista e a telemetria pública de um treino de 2026, alinha as voltas à pista e mostra no navegador a volta mais rápida em pista seca do fim de semana, de 1:10,763, ao lado das melhores voltas dos outros sete carros mais rápidos da mesma sessão. Os pilotos aparecem como Piloto A a Piloto H.

A página tem três vistas: **Pista**, com o mapa em escala, os setores e a volta rodando, **Tempos**, com a classificação e os pneus usados, e **Dados**, com velocidade, diferença de tempo, acelerador, freio e marcha pela distância. A interface é provisória, um protótipo, e o visual vai ser repensado.

### O que é medido e o que é calculado
- **Medido:** tempos de volta e de setor, velocidade, acelerador, freio ligado ou desligado, marcha, pneus e clima.
- **Calculado:** a diferença de tempo no meio da volta vem da velocidade medida. Ela é exata na chegada. Nas duas divisas de setor o maior erro contra o tempo oficial foi de 0,083 s, e nas curvas lentas uma diferença menor que 0,2 s pode não ser real.
- **Aproximado:** a divisa dos setores no mapa e as zonas de aerodinâmica ativa e de ultrapassagem, que a imprensa descreve sem dar os metros.
- **Não existe em fonte pública:** a posição lateral do carro na pista. Por isso o carro anda pelo meio da pista, e a linha opcional do mapa é a de curvatura mínima, calculada, e não o traçado de um piloto ([ADR 0012](docs/adr/0012-fonte-da-telemetria.md)).

### O carro do projeto acompanharia essa volta?
Ainda não. Nos trechos de curva em que o ponto mais exigente foi feito acima de 220 km/h, o carro do projeto pediria do pneu um atrito de 2,46 a 4,46, contra 0,97 a 2,23 com a carga de um carro de fórmula real. É uma estimativa pelo lado de cima, porque usa a curvatura da linha calculada e uma massa suposta de 800 kg. Na reta, a 332 km/h, o arrasto pede 414 kW, o que é plausível. A correção da carga é decidida na spec 0.4.0, antes de qualquer rede treinar.

### Como rodar
Os dados não vêm no repositório. Com Python 3.14, uv e o `.env` no lugar, a partir da raiz:

```
uv run --project sim neural-delta data fetch interlagos-2026
uv run --project sim neural-delta track export
```

O primeiro comando baixa 22 arquivos do OpenF1 e do racetrack-database, sem conta, e grava cada um no manifesto com o hash. O segundo escreve `lap.json` e `session.json` em `web/public/track/`, fora do git. Depois, suba o site e abra http://localhost:3000/pt-BR/track. Sem esses arquivos, a página diz qual comando rodar.

O diagnóstico da aerodinâmica roda com `uv run --project sim neural-delta aero demand` e fica registrado no MLflow.

## Estrutura do repositório
| Pasta | Conteúdo |
|---|---|
| `sim/` | Pacote Python `neural_delta`, dividido por contexto delimitado: `track`, `vehicle`, `aero`, `driving`, `learning` e `telemetry`, mais `platform` e a linha de comando `neural-delta` |
| `cfd/` | Caso do OpenFOAM e o executor que gera a malha, resolve e empacota o resultado dentro da máquina na nuvem |
| `infra/` | Terraform da execução na AWS e a linha de comando `nd_cloud`, que estima, sobe, acompanha e confere a nuvem |
| `web/` | Site em Next.js com TypeScript, exportado como arquivos estáticos, em inglês e português do Brasil, com temas claro e escuro |
| `data/` | Dados baixados, manifesto e registro de experimentos. Nunca rastreado pelo git |
| `docs/` | Produto, arquitetura, ADRs, specs, contratos e segurança |

## Como rodar
Precisa do Docker com o Compose.

```
cp .env.example .env
docker compose up
```

- Site: http://localhost:3000
- MLflow, o registro de experimentos: http://localhost:5000

Para registrar uma primeira execução pelo contêiner:

```
docker compose run --rm sim experiment smoke --seed 7
```

A execução aparece no MLflow com a semente, o commit do git, a indicação de alteração não commitada, o hash do manifesto de dados, a edição do regulamento, a versão do modelo físico, os parâmetros e as versões do ambiente. O comando se recusa a rodar quando falta qualquer um deles.

Os contêineres rodam com o usuário 1000. Num host Linux em que o usuário tem outro id, os serviços `mlflow` e `sim` não conseguem escrever em `data/`.

## Desenvolvimento sem Docker
| Pasta | Ferramentas | Verificação |
|---|---|---|
| `sim/` | Python 3.14 e uv | `uv sync --locked`, `uv run ruff check .`, `uv run ruff format --check .`, `uv run pyright`, `uv run pytest` |
| `cfd/` e `infra/` | Python 3.14 e uv | `uv sync --locked`, `uv run ruff check .`, `uv run ruff format --check .`, `uv run pyright`, `uv run pytest`, mais `terraform fmt -check`, `terraform validate` e `terraform test` em `infra/` |
| `web/` | Node.js 26.14.0 | `npm ci`, `npx eslint .`, `npx prettier --check .`, `npx tsc --noEmit`, `npx vitest run`, `npx next build` |

Na raiz do repositório, com o `.env` no lugar, a linha de comando roda como `uv run --project sim neural-delta experiment smoke --seed 7`.

## Como contribuir
Veja o [CONTRIBUTING.md](CONTRIBUTING.md) e o [Código de Conduta](CODE_OF_CONDUCT.md), ambos em inglês. Vulnerabilidades são relatadas em privado, como descreve o [SECURITY.md](SECURITY.md).

## Aviso
Projeto não oficial e sem fins comerciais. Pilotos, equipes e campeonato usam nomes fictícios. Sem vínculo com a Fórmula 1, a FIA ou qualquer equipe. A telemetria pública é baixada por script na máquina de quem roda e nunca fica guardada neste repositório. Os prints da página da pista mostram esse dado e seguem a licença das fontes, descrita abaixo.

## Licença
MIT, exceto o caso de CFD em `cfd/case/`, derivado do tutorial motorBike do OpenFOAM e licenciado sob GPL-3.0-or-later. A CFD roda num pacote release candidate do OpenFOAM v2606.

Os prints `docs/midia/track-*.png` também não são MIT. Eles mostram dados do [OpenF1](https://openf1.org/) (CC BY-NC-SA 4.0), do [racetrack-database](https://github.com/TUMFTM/racetrack-database) da TU Munique (LGPL-3.0) e do [OpenStreetMap](https://www.openstreetmap.org/copyright) (ODbL 1.0), e seguem essas licenças.

Feito por Gustavo Queiroz Mateus, [LinkedIn](https://www.linkedin.com/in/gustavo-queiroz-mateus-935255283/).
