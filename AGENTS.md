# Neural Delta, regras de desenvolvimento

Simulador de corrida em que redes neurais pilotam carros com física real, aprendem o próprio traçado e simulam a próxima corrida para prever o resultado. Projeto open source de portfólio, licença MIT.

Este arquivo vale para qualquer agente de IA e para qualquer pessoa que contribua. Ele é a base comum dos projetos do autor. Cada projeto preenche os campos entre `< >`, apaga as seções de linguagem que não usa e acrescenta só o que for próprio dele.

Versão do padrão de projetos: `1.6.0`

Fontes da verdade, nesta ordem:
1. Critérios de aceite da spec aprovada em `docs/specs/`.
2. ADRs aceitas em `docs/adr/`.
3. Contratos em `docs/contratos/`.
4. Este arquivo.
5. O estilo já presente no código.

## 1. Como a IA trabalha aqui
- O autor é o desenvolvedor do projeto. A IA propõe, executa e revisa, mas quem decide escopo, arquitetura e trade-offs é o autor. Decisão relevante vira ADR aprovada por ele antes do código.
- Leia a spec ativa, as ADRs e o contrato antes de mexer em qualquer coisa. Sem spec aprovada, não há código.
- Pedido ambíguo, ou que contradiz a spec, o código ou uma ADR, para e pergunta. Nunca escolha sozinho e siga.
- Mudança não trivial começa com um plano curto: arquivos afetados, abordagem e como vai ser verificada.
- Faça só o que a spec pede. Nada de refatoração oportunista, generalização para o futuro, camada extra, configuração que ninguém pediu nem dependência nova sem justificativa na spec.
- Mudanças pequenas e revisáveis, uma unidade lógica por commit.
- Não invente API, flag, pacote ou comportamento de biblioteca. Confirme na documentação da versão em uso.
- Nunca declare pronto o que não foi verificado. Mostre a evidência, como a saída dos testes, o comando rodado ou o print da tela. O que não deu para verificar é dito explicitamente.
- Interface só é dada como pronta depois de vista no navegador, nos temas claro e escuro, e no aparelho real quando for mobile.
- Não leia, não imprima e não copie segredos, `.env`, chaves ou tokens.
- Não altere contrato, schema, pipeline de CI nem este arquivo sem pedido explícito. O README e a vitrine só mudam no fechamento de spec, conforme a seção 2, ou com pedido explícito. Encontrou algo desatualizado, avise.
- Em projeto com mais de uma sessão, a orquestradora abre na raiz, no checkout principal, onde só lê e revisa. O que ela escreve, como spec, ADR e handoff em `docs/handoff-*.md`, vai para uma worktree dela em `.worktrees/`. Ela não implementa. Cada sessão implementadora abre dentro da própria worktree, mexe só no seu escopo e fecha o trabalho em `docs/relatorio-*.md`. O ciclo completo está na seção 12.
- Grafo de código, como CodeGraph ou graphify, não entra no alicerce. A orquestradora propõe quando as sessões passam a gastar mais tempo achando código do que mudando, ou quando uma mudança quebra algo que ninguém sabia que dependia dela. Ele é gerado por comando, fica fora do git e nunca vale mais que o código, a spec e as ADRs.
- Obsidian é opcional e de uso do autor, abrindo a pasta `docs/`. Nenhuma regra ou decisão existe só nele.

## 2. Spec-Driven Development
Estrutura de `docs/`:

| Caminho | Conteúdo |
|---|---|
| `docs/produto/` | Visão curta, com o que o sistema faz, o núcleo e o que fica fora, e o glossário do domínio |
| `docs/arquitetura/` | C4 de contexto, contêineres e componentes, modelo de dados, requisitos não funcionais com números, fluxos e sequências |
| `docs/roadmap.md` | Ordem das specs, com o núcleo primeiro, o que cada uma faz funcionar e a maior dúvida de cada uma |
| `docs/adr/` | `NNNN-titulo.md`, com contexto, decisão, alternativas descartadas e consequências |
| `docs/specs/` | `spec-vX.Y.Z.md`, uma por versão |
| `docs/contratos/` | OpenAPI para HTTP, AsyncAPI para eventos e `.proto` para gRPC |
| `docs/seguranca/` | Modelo de ameaças STRIDE e checklist do OWASP ASVS |
| `docs/operacao/` | Runbook, SLOs e procedimento de subir e derrubar a nuvem |
| `docs/vitrine.md` | Ficha de divulgação do projeto, atualizada a cada spec entregue, base dos posts e do currículo |
| `docs/midia/` | Prints, GIFs e vídeos curtos usados no README e nos posts, cada um com no máximo 10 MB. Material bruto fica em `docs/midia/bruto/`, fora do git |
| `docs/modelos/` | Guia de planejamento e modelos de roadmap, spec, ADR, handoff e relatório |
| `docs/referencias.md` | Origem pública de cada tecnologia, técnica, modelo, dataset e mídia de terceiros, conforme a seção 17 |

Regras:
- Fluxo da spec: `Status: Draft`, o autor aprova e passa para `Aprovada`, vem o código, e ela fecha como `Entregue` com o changelog e o resultado da verificação de cada critério. O changelog é a seção `Changelog` da própria spec, e o projeto não tem `CHANGELOG.md` separado.
- Roadmap, spec, ADR, handoff e relatório seguem os modelos de `docs/modelos/`. Seção que não se aplica sai, em vez de ficar vazia.
- A spec 0.1.0 é sempre o alicerce, classificada como `Interno`: estrutura, ambiente que sobe com um comando, configuração, logs, testes de exemplo e de arquitetura, CI completo e a documentação de base. A estrutura é a da ADR 0001, com o teste que reprova quem quebra as dependências. Parte sem uso ainda fica prevista na ADR, e não vira pasta vazia. Funcionalidade de produto começa na 0.2.0.
- SemVer: MAJOR quebra contrato ou arquitetura, MINOR adiciona escopo compatível, PATCH corrige detalhe. Cada versão é um arquivo novo. Spec entregue nunca é reescrita.
- Critérios de aceite são dominantes. Código que diverge da spec é corrigido, ou a spec ganha versão nova antes. Nunca o contrário em silêncio.
- Toda spec traz, na medida do que ela toca: critérios de aceite testáveis, impacto em contrato e schema, impacto em segurança, o que observar em produção e como verificar.
- Contrato primeiro. Mudou rota, evento ou mensagem, muda o arquivo em `docs/contratos/` na mesma spec, antes do código. Tipos e clientes são gerados a partir do contrato sempre que a stack permitir.
- ADR aceita trava a decisão. Mudar exige ADR nova que substitua a anterior.
- Toda spec marca, no cabeçalho, a classificação de divulgação: `Post` quando entrega algo visível, `Agrupa` quando vira post junto com a próxima e `Interno` quando não vira post.
- Spec só fecha como `Entregue` com a documentação pública em dia:
  - `README.md` em português, que é o que o GitHub abre, e `README.en.md` em inglês, com a mesma estrutura e o seletor de idioma no topo, atualizados com o que a spec mudou.
  - `docs/vitrine.md` atualizado.
  - Mídias novas salvas em `docs/midia/`, nunca soltas na raiz.
- README e vitrine só afirmam o que existe no código. Número só entra se foi medido em teste, benchmark ou documento do repositório.

### Planejamento, antes da 0.1.0
Projeto novo passa por estes passos, nesta ordem, e o autor aprova cada um antes do próximo. O que cada passo responde está em `docs/modelos/planejamento.md`. O centro do planejamento é a arquitetura, que é o alicerce do sistema. O projeto é pessoal, para estudo, portfólio e uso próprio. Não passa por análise de mercado, público-alvo, concorrência nem modelo de negócio, a não ser que o autor peça.
1. **O que o sistema faz.** Uma visão curta, com o núcleo em uma frase, que é o que precisa funcionar para o sistema existir, e o que fica fora.
2. **Exigências técnicas.** Os números que pesam na arquitetura, como carga, tempo de resposta, volume de dados e custo, mais segurança e os limites da máquina.
3. **Domínio.** Contextos, o que cada um faz, quem depende de quem e o glossário.
4. **Arquitetura.** Opções comparadas pelos números do passo 2, com a escolhida na ADR 0001, conforme a seção 3.
5. **Desenho.** C4, modelo de dados, comunicação entre as partes, estrutura de pastas e modelo de ameaças.
6. **Roadmap.** Em `docs/roadmap.md`, com as regras abaixo.

Sem os seis aprovados, a 0.1.0 não começa. Prompt de planejamento acrescenta o que é próprio do projeto e nunca troca nem pula um passo.

### Roadmap
- O núcleo vem primeiro. A 0.2.0 é a primeira fatia: algo pequeno do núcleo funcionando de ponta a ponta e passando pelas partes principais da arquitetura, com interface só para conferir o resultado. O que ainda não existe entra na forma mais simples que não finja resultado.
- Entre as partes do núcleo, vem antes a que ninguém sabe ainda se funciona. Dúvida que pode derrubar o núcleo ganha um teste curto antes da spec que depende dela.
- Aprofundar uma parte, como treinar modelo, somar variações ou dar acabamento visual, só depois de o núcleo funcionar inteiro, e a medição diz qual parte vem primeiro.
- Cada linha diz o que do núcleo a spec faz funcionar. A que não mexe no núcleo vem depois de ele funcionar inteiro.
- O post segue a spec, e o cronograma de divulgação nunca define a ordem.
- Escopo novo no meio da spec só entra se o autor aprovar sabendo o que atrasa. Sem isso, vira linha do roadmap.
- No fechamento de toda spec, a orquestradora compara o roadmap com o núcleo e com os resultados medidos, e mostra ao autor o que do núcleo já funciona, o que falta e o que muda na ordem. Teste que reprovou muda, no mesmo PR, todo item que dependia dele. A próxima spec só é escrita depois dessa revisão.

## 3. Arquitetura
- O estilo do projeto está na ADR 0001: monolito modular com portas e adaptadores, mais uma web estática que só lê arquivos com contrato.
- O estilo é escolhido no planejamento, a partir das exigências técnicas e do domínio, nunca por costume. Praticar um estilo ou uma tecnologia é motivo válido, desde que a ADR diga isso e mostre o que a escolha custa. A ADR compara pelo menos duas opções, uma delas a mais simples que atende.
- O ponto de partida é o monolito modular. Separar em outra aplicação pede um motivo escrito, como escala, linguagem, hardware, segurança ou entrega independente, ou o aprendizado declarado na ADR.
- A ADR 0001 é sempre a do estilo e traz os contextos, as regras de dependência, como as partes conversam, quem é dono de cada dado, a estrutura de pastas e o que fica para depois, com o sinal que faria rever a escolha. Projeto que já existe sem essa ADR ganha uma com o próximo número.
- Arquitetura é provada rodando. Comunicação entre aplicações que o núcleo precisa é exercitada na primeira fatia ou, se ela não couber ali, na primeira spec seguinte, antes de aprofundar qualquer um dos lados.
- Regra de dependência: o domínio não conhece framework, banco, fila, HTTP nem nuvem. Quem conhece tecnologia é a borda, por meio de portas e adaptadores.
- DDD tático só onde há regra de negócio de verdade. Agregados protegem invariantes, entidades têm identidade, objetos de valor são imutáveis e eventos de domínio contam o que aconteceu. Módulo que é só cadastro fica simples, sem cerimônia.
- CQRS, Event Sourcing, Saga e mensageria entram quando o problema pede e uma ADR justifica. Padrão sem necessidade é o canhão para matar formiga.
- Os contextos delimitados e a linguagem do domínio estão em `docs/produto/glossario.md`. Nomes de classes, tabelas, eventos e rotas vêm do glossário.
- Contexto conversa com contexto por evento ou por interface pública. Nunca lendo a tabela do outro.
- Estrutura de pastas por funcionalidade ou contexto, não por tipo técnico.
- As regras de dependência são verificadas por teste de arquitetura no CI.

### Desenho do sistema, perguntado ao autor
No planejamento, a sessão pergunta cada item abaixo ao autor, com recomendação, motivo e custo. A resposta vale por contexto e fica na ADR 0001. Item sem resposta não é decidido em silêncio, e "não se aplica" também é resposta, com o motivo.
1. **Divisão.** Monolito modular, serviços por contexto, orientado a eventos ou pipeline.
2. **Organização interna.** Hexagonal, Clean Architecture, fatias verticais ou camadas simples.
3. **Domínio.** DDD tático, com agregados e objetos de valor, funções puras de cálculo ou cadastro simples.
4. **Leitura e escrita.** Um modelo só, CQRS ou Event Sourcing.
5. **Comunicação.** Chamada direta, HTTP, gRPC, fila ou evento, e o que espera resposta e o que não espera.
6. **Dados.** Banco, dono de cada dado, limite da transação e consistência, com outbox ou Saga se a operação passa de um serviço.
7. **Falha e concorrência.** O que acontece quando cada parte cai, demora, repete ou recebe duas ordens ao mesmo tempo.
8. **Escala.** O que satura primeiro, como cresce e onde o cache compensa.
9. **Testes.** Onde entra TDD, onde entra integração real e onde entra teste de contrato.

Toda spec com código traz a seção `Desenho`, aprovada junto com ela: módulos tocados, objetos do domínio e as regras que protegem, portas, fluxo com o caminho de falha e o que é feito em TDD. A implementadora segue o desenho. Se o código pedir outro, ela para e pergunta.

## 4. Código
- KISS e YAGNI acima de tudo. Resolva o problema atual, nunca o hipotético.
- Clean Code e SOLID na medida da necessidade.
- Sem comentários e sem docstrings. Nomes claros explicam o código, e trecho que pediria comentário vira função com nome. Exceções: comentário curto para algo genuinamente não óbvio, e anotações que geram documentação de API.
- Código, nomes, testes e mensagens de log em inglês. Texto de interface em português do Brasil e inglês, sempre por arquivo de tradução, nunca escrito no código.
- Retorno antecipado em vez de `if` aninhado, no máximo dois níveis.
- Funções curtas com uma responsabilidade.
- Sem número mágico. Limite de regra vem de constante com nome ou de configuração.
- Nomes descritivos, sem abreviação.
- Ordem dos membros: constantes, campos, construtor, propriedades, métodos públicos, métodos privados.
- Linha até cerca de 120 colunas. Passou disso, um argumento por linha.
- Sem linha em branco entre declarações do mesmo tipo em sequência. Linha em branco só separa blocos diferentes.
- Não alinhe colunas com espaços extras. Um espaço só entre os elementos, exceto o que o formatador alinha sozinho.
- Nunca use travessão em nada gerado, seja código, documento, commit ou texto de interface.
- Siga o estilo já presente no módulo. Não reformate código existente sem pedido.
- Erro é tratado onde há o que fazer com ele. Nunca engolir exceção nem fazer `catch` genérico sem relançar ou registrar.

## 5. Back-end e APIs
- REST com recursos no plural, verbos HTTP corretos e status codes corretos.
- Erros no formato Problem Details da RFC 9457, com um `code` estável. O cliente decide pelo `code`, nunca pela mensagem.
- Validação de entrada na borda, com schema. O domínio recebe dado já válido e continua garantindo as próprias invariantes.
- Operação que cria recurso, move dinheiro ou dispara efeito externo aceita `Idempotency-Key`.
- Listagem paginada por cursor, com limite máximo.
- Versão da API na rota. Mudança incompatível é MAJOR na spec.
- Toda chamada externa tem timeout. Retentativa só em operação idempotente, com backoff exponencial e jitter, e circuit breaker para dependência instável.
- Evento publicado junto com a mudança no banco usa o padrão outbox. Consumidor é idempotente e mensagem que falha repetidamente vai para a fila de mensagens mortas.
- Configuração por variável de ambiente, validada na subida. A aplicação não sobe com configuração inválida.
- Assíncrono de ponta a ponta no caminho de I/O. Tarefa em segundo plano tem dono e cancelamento explícito.

## 6. Banco de dados
- Schema muda só por migration nova e versionada. Migration aplicada nunca é editada.
- Tabelas e colunas em `snake_case`, tabelas no plural.
- Integridade no banco: chave primária, chave estrangeira, `not null`, `unique` e `check` onde a regra existe.
- Índice só com consulta que justifique, e consulta pesada com o plano de execução documentado na spec.
- Consultas sempre parametrizadas, sem `select *`, uma coluna por linha.
- SQL com palavras-chave em minúsculo e scripts idempotentes.
- Transações curtas. Nada de chamada de rede dentro de transação.
- Dinheiro em decimal ou em centavos inteiros, nunca em ponto flutuante. Data e hora em UTC com fuso.
- Dado pessoal identificado no modelo de dados, com regra de retenção e exclusão.
- Seed só para desenvolvimento e demonstração, atrás de flag.

## 7. Segurança
- Seguro por padrão. Recurso de demonstração, como CORS aberto, simulador ou usuário semeado, fica atrás de flag desligada.
- Autenticação por OIDC. Senha nunca é guardada pelo sistema.
- Autorização checada no servidor em cada operação e em cada recurso, negando por padrão. Esconder botão na tela não é autorização.
- Sessão do navegador em cookie `HttpOnly`, `Secure` e `SameSite`, com proteção contra CSRF.
- Headers de segurança, CORS restrito às origens conhecidas e rate limiting nas rotas públicas.
- Segredos só em variável de ambiente local ou no gerenciador de segredos da nuvem. Nunca no repositório, em log, em mensagem de erro, em comando, em print, em vídeo ou em imagem Docker. Configuração de dev só em `.env.example`, e exemplo de chave da AWS usa só o valor oficial de exemplo da documentação.
- Privilégio mínimo em IAM, em usuário de banco e em token de CI.
- Acesso humano à nuvem sem chave de longa duração. Nenhuma chave de acesso fica no `~/.aws/credentials`. O root da conta nunca tem chave de acesso e nunca é usado para desenvolver, rodar Terraform ou CLI. O autor entra por `aws login` com usuário IAM com MFA e sem chave, e cada projeto tem o próprio papel IAM de privilégio mínimo, assumido por um perfil com `role_arn`. Não existe perfil `default`, para nenhuma ferramenta usar credencial sem querer. O passo a passo está em `AWS_CONTA.md` do padrão.
- Todo script, módulo Terraform e CLI do projeto confere a identidade antes de agir, com `aws sts get-caller-identity`, e recusa root, conta diferente da esperada e papel que não é o do projeto.
- CI autentica na nuvem só por OIDC. A permissão `id-token: write` fica só no job de deploy, e a confiança do papel prende o `sub` ao repositório e a um environment protegido. Nunca `pull_request_target` com segredo, nunca `aws configure set` com segredo do GitHub e nunca chave da AWS cadastrada como segredo do repositório.
- Actions de terceiros fixadas por SHA, com a versão em comentário, e checkout com `persist-credentials: false`.
- Documentação pública, README, vitrine, prints e vídeos sem ID de conta, ARN com conta, nome de bucket que revele a conta, URL interna, IP ou endpoint de recurso.
- Barreiras contra vazamento, em camadas: os hooks do agente, o pre-commit e o pre-push com gitleaks em `.githooks/`, o `.gitignore` do modelo, a push protection do GitHub e o gitleaks do CI. Nenhuma camada é desligada para destravar trabalho. `--no-verify` e troca do `core.hooksPath` são proibidos.
- Credencial vazada, mesmo por um minuto, é revogada primeiro na nuvem. Só depois o histórico é limpo, porque o que foi enviado ao GitHub deve ser tratado como público.
- Upload com tipo e tamanho validados, guardado fora do servidor de aplicação e servido por URL assinada com prazo.
- Log sem segredo e sem dado pessoal.
- LGPD: só o dado necessário, com exportação e exclusão quando houver dado pessoal.
- Mudou a superfície de ataque, atualiza o modelo de ameaças na mesma spec.
- Dependências com versão fixada e lockfile commitado, atualizadas pelo Renovate.

## 8. Testes
- Mudança de comportamento vem com teste. Bug corrigido vem com o teste que o reproduz.
- Pirâmide: muitos testes de unidade no domínio, integração com Testcontainers contra o banco e a fila reais, poucos testes ponta a ponta no fluxo crítico.
- TDD em toda regra, cálculo ou decisão do domínio: o teste falha primeiro, vem o código mínimo que o faz passar e depois a refatoração. O relatório mostra o teste falhando antes e passando depois. Interface, infraestrutura e treino de modelo têm a verificação própria deles.
- Nome do teste no formato cenário e resultado, um comportamento por teste, com preparação, ação e verificação separadas por linha em branco.
- Não use mock no que não é seu. Integração com terceiro é testada pela porta, com um falso controlado.
- Testes de contrato entre serviços.
- Teste instável é bug. Corrige ou remove, nunca ignora.
- Cobertura é sinal, não meta. Teste de mutação no domínio mede se os testes pegam erro de verdade.
- Dados de teste sintéticos, gerados no próprio teste. Nunca dado real de pessoa.

## 9. Observabilidade e operação
- OpenTelemetry para logs, métricas e traces, com o id do trace em todo log.
- Logs estruturados em JSON, com nível correto e sem ruído.
- Métricas de taxa, erro e duração em toda rota e consumidor, e métricas de negócio onde fizer sentido.
- Health check de vida e de prontidão separados.
- Desligamento gracioso, terminando o trabalho em andamento.
- SLO definido para o fluxo principal, com alerta.
- Runbook em `docs/operacao/` para cada alerta.
- Backup automático do que não pode ser perdido, com a restauração testada e descrita no runbook.
- Entrega com volta à versão anterior em um comando. Migration compatível com a versão anterior do código durante a troca.

## 10. Front-end
- Componente funcional, um por arquivo, TypeScript estrito, sem `any`.
- Dados e chamadas de API em hooks ou módulos de dados, fora do JSX. Tipos do cliente gerados a partir do contrato.
- Todo estado de tela tratado: carregando, vazio, erro e sucesso.
- Acessibilidade WCAG 2.2 AA: navegação por teclado, foco visível, contraste e rótulos. Cor nunca é o único sinal de estado.
- Tokens de design em variáveis CSS. Nada de cor ou espaçamento solto.
- Texto de interface fala a língua de quem usa, não a da arquitetura.
- Sem cara de gerado por IA: sem gradiente roxo, glassmorphism decorativo, grade de cards genérica, emoji como ícone ou texto de marketing vazio. Cada elemento visual tem função.

## 11. Infraestrutura e nuvem
- Toda a nuvem em Terraform, com módulos, estado remoto, `plan` revisado no PR e tags de projeto em todos os recursos. O CI roda `fmt`, `validate` e `tflint` sem credencial, pelo `ci-terraform.yml`. `plan` e `apply` rodam na máquina do autor, com o papel do projeto.
- Estado remoto em bucket S3 criptografado, com bloqueio de acesso público, versionamento, trava por `use_lockfile` e política que só aceita TLS. O bootstrap do bucket usa estado local, que nunca entra no git. O `backend.hcl` real fica fora do git, e o repositório traz só o `backend.hcl.example`.
- Credencial nunca em bloco `provider`, em variável do Terraform ou em `user_data`. Variável e output com segredo levam `sensitive = true`, e segredo da aplicação vem do Secrets Manager ou do Parameter Store em tempo de execução.
- Máquina virtual com IMDSv2 obrigatório e limite de salto 1, disco criptografado, nenhuma porta de entrada aberta para a internet e acesso só pelo SSM Session Manager, sem par de chaves SSH.
- Papel de instância, de função e de tarefa com privilégio mínimo e recursos limitados pela tag do projeto. Nunca `AdministratorAccess` fora do usuário do autor.
- A nuvem sobe com `apply` só para demonstrar ou gravar e desce com `destroy` logo depois. Nada fica rodando. Depois do `destroy`, a listagem de recursos pela tag do projeto confirma que sobrou só o bucket de estado, e o resultado vai para o relatório da sessão.
- Alerta de orçamento da conta inteira e alerta por projeto, além do monitor de anomalia de custo. Gasto fora do esperado é tratado como possível vazamento de credencial.
- Desenvolvimento local sobe com um comando, por Docker Compose, com emuladores da nuvem como LocalStack e Azurite.
- Imagens Docker multi-stage, usuário não root e imagem base com versão fixada.
- Imagem construída e verificada pelo Trivy em todo PR, pelo `imagem.yml`. Este projeto não publica imagem. Quando publicar, o `publicar-imagem.yml` do padrão entra junto, com SBOM e assinatura.

## 12. Git e entrega
O mesmo rigor vale para projeto público e privado.

- `main` é a linha estável e protegida. O trabalho sai de `origin/main` numa branch com PR de volta para a `main`: `feature/<nome-curto>` para spec, `fix/<nome-curto>` para correção, `docs/<nome-curto>` para documentação e `chore/<nome-curto>` para manutenção. Nunca commit direto na `main` e nunca force push.
- Quem escreve trabalha na própria worktree e na própria branch, seja orquestradora, implementadora ou o autor. Nunca no checkout principal e nunca na pasta de outra sessão. Na raiz do repositório, `git worktree add .worktrees/<nome-curto> -b feature/<nome-curto> origin/main` cria as duas.
- O checkout principal fica na `main`, limpo, e serve para ler, revisar, rodar `git pull --ff-only` e criar worktrees. Ninguém edita nem troca de branch nele.
- Uma branch fica numa worktree só, e duas sessões nunca dividem a mesma worktree. O Git já recusa a mesma branch em duas worktrees, e essa trava não é contornada com `--force`.
- Ciclo de uma spec com várias sessões:
  1. A orquestradora cria a worktree `.worktrees/docs-<nome-curto>` do repositório, na branch `docs/<nome-curto>`, e escreve nela a spec, as ADRs e os handoffs. Aprovados pelo autor, eles entram na `main` por PR antes de qualquer código, porque é da `main` que as implementadoras partem.
  2. Com a spec na `main`, ela roda `git fetch` e cria uma worktree por implementadora, a partir de `origin/main`. O handoff informa a branch e a pasta, e o autor abre a sessão dentro dessa pasta.
  3. A implementadora faz commits na branch dela e escreve o relatório com a branch e a pasta. A orquestradora revisa sem trocar de branch, com `git diff origin/main...feature/<nome-curto>`. Ela confere o código contra o `Desenho` da spec: dependências no sentido certo, regra no domínio e não na borda, falha tratada e teste que reprova quando a regra é quebrada. Para provar o último, ela pede à implementadora a quebra proposital de pelo menos uma regra central, com a saída do teste reprovando. Desvio volta para a implementadora. Cada implementadora tem o próprio PR.
  4. Com todos os PRs na `main` e os critérios de aceite verificados, a orquestradora fecha a spec como `Entregue` num último PR de documentação.
- Em projeto de uma sessão só, a spec aprovada e o código podem ir na mesma worktree e no mesmo PR.
- Quando uma implementadora depende da mudança de outra, a mudança chega pela `main`, com merge do PR e `git merge origin/main` na worktree. Nunca por arquivo copiado de uma pasta para outra.
- Worktrees rodando ao mesmo tempo usam portas e `COMPOSE_PROJECT_NAME` próprios, para os containers de uma não derrubarem os da outra. Arquivo fora do Git, como o `.env`, não vai para a worktree nova, e quem copia é o autor, porque a IA não lê segredo.
- Depois do merge do PR, a worktree sai com `git worktree remove .worktrees/<nome-curto>` e `git worktree prune`. Ao copiar o projeto para outra máquina, rode `git worktree repair`.
- Todo trabalho entra por PR, mesmo com uma pessoa só no projeto. O PR é o registro do que mudou, por que mudou e como foi verificado.
- Merge só por squash, com o título do PR em Conventional Commits. A branch é apagada depois do merge.
- CI obrigatório no PR: build, lint, formatação, testes de unidade e de integração, teste de arquitetura, CodeQL, gitleaks e Trivy. Falhou um, não faz merge.
- Proteção da `main` configurada com `scripts/configurar-repo.sh <dono>/<repositorio>`, que exige PR, checks verdes, conversas resolvidas e histórico linear, e proíbe force push e apagar a branch.
- O corpo do PR segue `.github/pull_request_template.md`, com a spec, a descrição, o que foi feito e a verificação de cada critério de aceite.
- Dependências atualizadas pelo Renovate, com `renovate.json` na raiz. Atualização menor vem agrupada toda segunda, major vem em PR próprio e alerta de vulnerabilidade vem na hora. PR do Renovate passa pelo mesmo CI e é revisado como qualquer outro. O PR automático do Dependabot fica desligado, para não duplicar o do Renovate.
- Spec entregue gera tag e release. Depois do merge do PR de fechamento, o autor cria a tag no commit da `main`, ou autoriza a orquestradora a criar, com `git tag -a vX.Y.Z -m "vX.Y.Z" origin/main` e `git push origin vX.Y.Z`. O `release.yml` cria a release no GitHub com a seção `Changelog` da spec, e falha se ela não estiver como `Entregue`.
- Conta do GitHub: `GustavoQ-Mateus`. Confira com `gh auth status` antes de push ou PR, porque a máquina tem uma segunda conta logada. O hook de início de sessão lê a conta desta linha.

## 13. Commits
- Conventional Commits em uma linha: `tipo(escopo): descrição`.
- Tipos: feat, fix, refactor, test, docs, chore, build, ci, perf.
- Escopos: definidos no planejamento, um por módulo.
- Descrição no imperativo, minúscula e sem ponto final.
- Um commit por unidade lógica de mudança.
- Nunca incluir `Co-Authored-By` de IA, a linha "Generated with" nem qualquer referência a Claude, Anthropic, Codex ou OpenAI, seja em commit, PR, código ou documento.

## 14. Regras por linguagem


Python
- `ruff check` e `ruff format` limpos, `pyright` em modo strict, type hints em toda assinatura.
- `snake_case` para funções, variáveis e módulos, `PascalCase` para classes, `UPPER_SNAKE_CASE` para constantes.
- DTO como `dataclass(frozen=True, slots=True)` ou modelo Pydantic na borda.
- Dependências com `uv` e lockfile. Trabalho pesado de CPU fora do event loop.

Go
- `gofmt` e `go vet` limpos, `golangci-lint` sem avisos.
- Pacotes por domínio em `internal/<dominio>`, infraestrutura em `internal/platform`.
- `context.Context` como primeiro parâmetro em todo I/O. Goroutine sempre com dono e cancelamento.
- Erro embrulhado com contexto via `%w`, nunca ignorado.

TypeScript
- `strict` ligado, ESLint e Prettier limpos.
- Arquivos em `kebab-case`, componentes e tipos em `PascalCase`, hooks `useAlgo`, constantes de módulo em `UPPER_SNAKE_CASE`.
- Funções puras de dados testadas com Vitest.


## 15. Verificação
Antes de commitar, a partir de cada pasta:
- Definidos na spec que criar cada parte.

Antes de abrir PR, no estado final da branch, depois de `git merge origin/main`:
- A verificação completa acima.
- Os testes ponta a ponta.
- O fluxo real descrito na spec, com o resultado de cada critério de aceite registrado no changelog da spec. Falhou um critério, não abre PR.

## 16. Comunicação
- Responder sempre em português do Brasil.

## 17. Origem pública e independência
Todo projeto do autor é escrito do zero, só com conhecimento público. Nada vem de empregador ou cliente do autor, atual ou anterior.
- Toda tecnologia, técnica, algoritmo, modelo, dataset e mídia de terceiros entra com a origem registrada em `docs/referencias.md`: o que é, onde foi usada no projeto, link da documentação, especificação, artigo ou repositório, licença e data da consulta. Sem referência pública, não entra.
- Toda ADR justifica a decisão por um requisito deste projeto e cita a referência pública que a sustenta. Decisão cuja única justificativa seria "era assim em outro lugar" é refeita a partir do problema deste projeto.
- A arquitetura nasce dos requisitos deste projeto. Nunca reproduz, nem de memória, a arquitetura, a cadeia de serviços, os fluxos, as configurações, os parâmetros ou o roadmap de sistemas de empregadores ou clientes do autor.
- Nenhum código, documento, dado, print, vídeo, credencial ou configuração de empregador ou cliente entra no repositório, nem como exemplo.
- README, vitrine, commits, issues e posts falam só deste projeto. Nunca citam empregador, emprego anterior ou frases como "já fiz isso no trabalho".
- Mídia publicada é própria, sintética ou de licença livre que permita o uso, com placas de veículo e rostos borrados.
- Dúvida sobre a origem de uma ideia, para e pergunta ao autor antes de seguir.

## 18. Desempenho e escala
- Medir antes de otimizar. Otimização entra com o benchmark de antes e depois registrado na spec.
- Fluxo crítico tem orçamento de desempenho na spec, como latência p99, quadros por segundo ou tempo de treino, verificado em teste.
- Cache só onde uma medição justifique, com chave, prazo de expiração e invalidação definidos. Cache nunca é a fonte da verdade.
- Serviço sem estado guardado na memória local, para escalar horizontalmente. O estado fica no banco, na fila ou no cache compartilhado.
- Limite explícito em tudo que cresce, como fila, lote, upload, memória e concorrência.
- Capacidade só é afirmada depois de teste de carga no fluxo crítico.

## 19. Dados, experimentos e modelos
Vale para projeto com aprendizado de máquina, simulação ou pipeline de dados.
- Experimento reproduzível. Semente, versão do código, versão dos dados, hiperparâmetros e ambiente ficam registrados no rastreador de experimentos, como o MLflow.
- Dataset versionado, por DVC ou por manifesto com hash. O conjunto de avaliação é fixo e nunca entra no treino.
- O primeiro modelo é o mais simples que serve, já com o caminho inteiro de dados, treino, avaliação e uso funcionando. Modelo mais sofisticado só entra depois disso, e uma mudança por vez, para a medição mostrar o que cada uma trouxe.
- Modelo só é promovido com a métrica comparada à versão anterior e a um baseline simples, registrada na spec.
- Modelo publicado com ficha, contendo dados de treino, métricas, limitações e licença.
- Artefato pesado, como dataset, checkpoint, modelo exportado e vídeo bruto, fica fora do git, com script que baixa ou gera quando fizer parte do projeto. O pre-commit recusa arquivo acima de 10 MB.
- Treino longo salva checkpoint e retoma depois de interrupção, para rodar em máquina gratuita ou de tempo limitado.
- Resultado de modelo ou simulação só é divulgado junto com a métrica e o método que o produziram.

## 20. Próprio deste projeto
- Pilotos, equipes e campeonato têm nomes fictícios, cada um ligado por dentro ao dado real que o alimenta. Nada de logo, nome ou identidade visual da Fórmula 1, da FIA ou das equipes. O README avisa que o projeto é não oficial e sem fins comerciais.
- Dados reais vêm de fontes públicas, como FastF1 e OpenF1, baixados por script na máquina de quem roda. Dado baixado nunca entra no repositório.
- A física é validada contra o real. Modelo físico novo vem com o teste que compara o resultado simulado com o dado medido, e o README só afirma o que esse teste mostrou.
- Treino e simulação são reproduzíveis, com semente fixa registrada em cada experimento.
