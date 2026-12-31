# ADR 0006, CFD e modelo de forças aerodinâmicas

Status: Aceita, com substituição parcial proposta na ADR 0013, na origem dos coeficientes usados pela corrida até o carro próprio
Data: 2026-12-08

## Contexto
A 0.2.0 mostra o ar passando por um carro de fórmula, com linhas de corrente, mapa de pressão, carga aerodinâmica, arrasto e esteira. A seção 20 do `AGENTS.md` exige física validada, e o prompt de planejamento proíbe linha de corrente desenhada à mão apresentada como cálculo. Depois, a simulação de corrida precisa das forças a cada passo, o que não pode depender de uma CFD em tempo real.

São duas coisas diferentes:
- **CFD.** Cálculo pesado do escoamento, fora do tempo real, uma vez por geometria e por configuração.
- **Modelo de forças.** Cálculo leve que transforma os coeficientes da CFD em força a cada instante, pela velocidade.

## Decisão
**CFD própria no OpenFOAM**, sobre a geometria da ADR 0007:
- escoamento incompressível e permanente, com o solver `simpleFoam` e turbulência RANS k-ômega SST, partindo do tutorial motorBike da distribuição;
- malha gerada por `snappyHexMesh` em volta do STL do carro;
- chão móvel na velocidade do carro e rodas com velocidade de rotação na parede, para o assoalho e as rodas não serem tratados como num túnel parado;
- duas configurações por geometria, o **modo de curva** e o **modo de reta** da aerodinâmica ativa do regulamento de 2026;
- coeficientes de sustentação e arrasto pelo objeto de função `forceCoeffs`, e linhas de corrente e pressão de superfície exportadas para o pós-processamento em Python;
- roda em CPU, paralelizado por MPI com `decomposePar` e `mpirun`, na infraestrutura da ADR 0009.

**Modelo de forças** no contexto `aero`: carga aerodinâmica e arrasto iguais à pressão dinâmica vezes a área de referência vezes o coeficiente do modo ativo. A troca de modo respeita o tempo máximo de transição do regulamento. Efeitos de altura do carro, ar sujo e vácuo ficam para specs futuras.

A validação compara os coeficientes calculados com a faixa publicada para carros de fórmula da mesma época, citada em `docs/referencias.md`, além dos critérios de convergência e de independência de malha dos requisitos não funcionais. A diferença entre a geometria própria e um carro real é dita no README.

## Alternativas descartadas
- **Datasets públicos da família DrivAer, como DrivAerNet++ e DrivAerML.** São carros de passeio, não monopostos. Usá-los daria um vídeo com o ar passando por um sedã, ou exigiria colocar sobre o carro de fórmula linhas de corrente de outro carro, o que seria fingir física.
- **Linhas de corrente desenhadas à mão.** Só podem aparecer marcadas como ilustração. Não sustentam números.
- **CFD transiente, como LES ou DES.** Captura melhor a esteira, mas custa dezenas de vezes mais. Pode entrar em spec futura, para o ar sujo, se a medição justificar.
- **Solver comercial**, como Ansys Fluent ou Star-CCM+. A licença não permite um projeto aberto reproduzível.

## Consequências
- Cada geometria e cada modo custam uma execução na nuvem, com custo estimado antes.
- O resultado da CFD é dado gerado, guardado fora do git com hash no manifesto.
- O modelo de forças é pequeno e testável, e é a única parte aerodinâmica que a corrida usa.

## Referências
- OpenFOAM, documentação v2606, https://doc.openfoam.com/2606/
- OpenFOAM, `forceCoeffs`, https://doc.openfoam.com/2606/tools/post-processing/function-objects/forces/forceCoeffs
- OpenFOAM, modelo k-ômega SST, https://doc.openfoam.com/2606/tools/processing/models/turbulence
- Florian R. Menter, Two-equation eddy-viscosity turbulence models for engineering applications, AIAA Journal 32(8), 1994.
- Regulamento técnico de 2026, artigos C3.10.10 e C3.11.6, conforme a ADR 0008.
