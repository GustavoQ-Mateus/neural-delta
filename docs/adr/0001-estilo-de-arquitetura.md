# ADR 0001, estilo de arquitetura

Status: Aceita, com substituição parcial proposta na ADR 0015, na lista de contextos e nos tipos de `telemetry`
Data: 2026-12-08

## Contexto
O Neural Delta tem regra de negócio de verdade na física do carro, no modelo de pneu, no modelo de forças aerodinâmicas e na pilotagem. Essa regra precisa ser testada sem rede, disco nem nuvem, rodar milhões de passos no treino e continuar a mesma quando for vista no navegador. O projeto tem um autor só e roda numa máquina local, com picos de cálculo na nuvem. Não há usuário concorrente, banco transacional nem API pública até o Marco 1.

## Decisão
Monólito modular em Python para a simulação, com portas e adaptadores na borda, mais uma aplicação web estática separada que só lê arquivos gerados.

- O pacote `neural_delta` é dividido por contexto delimitado, conforme o glossário: `track`, `vehicle`, `aero`, `driving`, `learning` e `telemetry`.
- `track`, `vehicle`, `aero` e `driving` formam o domínio. Não importam nada de I/O, rede, MLflow, nuvem nem bibliotecas de aprendizado de máquina.
- `learning` depende do domínio e das bibliotecas de treino. `telemetry` é adaptador de dados externos e entrega ao domínio só tipos do domínio.
- A linha de comando é a borda. Ela lê configuração, chama os contextos, grava em `data/` e registra experimentos.
- A web conversa com a simulação por arquivos com contrato em JSON Schema, guardados em `docs/contratos/`. Não há servidor.
- A CFD e a infraestrutura ficam em pastas próprias, fora do pacote Python.

Estrutura do repositório:

| Pasta | Conteúdo |
|---|---|
| `sim/` | Projeto Python, com `src/neural_delta/<contexto>` e os testes |
| `web/` | Projeto Next.js com TypeScript e three.js |
| `cfd/` | Caso do OpenFOAM e o Dockerfile que o roda |
| `infra/` | Terraform da AWS |
| `data/` | Dados baixados e resultados, fora do git |
| `docs/` | Produto, arquitetura, ADRs, specs, contratos, operação |

A regra de dependência é verificada por teste de arquitetura no CI.

## Alternativas descartadas
- **Microsserviços.** Não há escala, time nem implantação independente que justifique. Só traria rede e implantação no caminho do cálculo.
- **API HTTP entre simulação e web.** A web só mostra resultados prontos. Um servidor seria custo e superfície de ataque sem função.
- **Pastas por tipo técnico**, como `models/` e `services/`. Contraria a seção 3 do `AGENTS.md` e espalha um contexto por várias pastas.

## Consequências
- O domínio é testável em unidade, rápido e determinístico.
- O site pode ser hospedado como estático, sem custo.
- Mudar o formato de um arquivo lido pela web é mudança de contrato, com versão.
- Se algum dia houver previsão sob demanda ou replay ao vivo, entra uma ADR nova com a borda HTTP.

## Referências
- Alistair Cockburn, Hexagonal Architecture, https://alistair.cockburn.us/hexagonal-architecture/
- JSON Schema, https://json-schema.org/
