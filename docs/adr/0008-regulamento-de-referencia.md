# ADR 0008, regulamento de referência

Status: Aceita
Data: 2026-12-08

## Contexto
Massa, dimensões, potência, combustível, pneus, aerodinâmica ativa e regras de corrida vêm dos regulamentos publicados pela FIA. A física é validada contra a telemetria real, conforme a seção 20 do `AGENTS.md`, então o regulamento usado precisa ser o mesmo da temporada que gerou essa telemetria. O autor guarda os PDFs em `data/regulamentos/`, fora do git.

## Decisão
- **Regulamento do projeto: 2026**, a temporada com telemetria real para validar a física.
- **Parte técnica:** FIA 2026 F1 Regulations, Section C [Technical], Issue 21, de 19/10/2026.
- **Parte esportiva:** FIA 2026 F1 Regulations, Section B [Sporting], Issue 09, de 01/10/2026, usada a partir dos marcos de corrida.
- **Obsoleto:** o "2026 Formula 1 Technical Regulations, Issue 8", de 24/06/2024, não é usado.
- **2027 só para consulta:** Section B Issue 01, Section C Issue 04 e Section F Issue 01, todos de 19/10/2026. A adoção de 2027 vira uma spec própria, com ADR que substitui esta e lista o que muda entre as duas edições. Exemplo já visto na Section C de 2027: o limite de potência elétrica do ERS-K muda de 350 kW para 375 kW.
- Todo número tirado do regulamento entra em `docs/referencias.md` com seção, artigo, issue e data, e no código como constante com o nome do artigo.
- Todo experimento registra a edição do regulamento usada.
- O PDF nunca é copiado para o repositório.

## Alternativas descartadas
- **Regulamento de 2027.** Ainda não tem telemetria para validar a física.
- **Regulamento de 2022 a 2025.** Há telemetria, mas a aerodinâmica ativa e a parte elétrica de 2026 mudam o carro, e o projeto quer o carro atual.

## Consequências
- A física de 2026 é validada com as corridas de 2026.
- Quando 2027 for adotado, a validação é refeita com a telemetria de 2027.

## Referências
- FIA, regulamentos de Fórmula 1, https://www.fia.com/regulation/category/110
