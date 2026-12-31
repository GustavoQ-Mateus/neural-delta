# Referências públicas

Origem de cada tecnologia, técnica, algoritmo, modelo, dataset e mídia de terceiros usada no projeto, conforme a seção 17 do `AGENTS.md`. Uma linha entra junto com a spec ou a ADR que passa a usar o item, nunca depois.

| Item | Onde é usado | Referência pública | Licença | Consultado em |
|---|---|---|---|---|
| FIA 2026 F1 Regulations, Section C [Technical], Issue 21, 19/10/2026 | ADR 0007 e 0008. Art. C2.1, C2.3, C3.5, C3.10, C3.10.10, C3.11, C3.11.6, C4.1, C4.2, C5.2, C10.7 e Apêndice C2, itens 1.6, 22 e 30 | https://www.fia.com/regulation/category/110 | Direitos reservados da FIA. Só citação, PDF fora do repositório | 2026-12-08 |
| FIA 2026 F1 Regulations, Section B [Sporting], Issue 09, 01/10/2026 | ADR 0008, marcos de corrida. Roadmap, art. B7.1 e B7.2, asas ajustáveis e `Overtake` | https://www.fia.com/regulation/category/110 | Direitos reservados da FIA. Só citação | 2026-12-08 |
| FIA 2027 F1 Regulations, Section C [Technical], Issue 04, 19/10/2026 | ADR 0008, só consulta. Art. C5.2, limite do ERS-K | https://www.fia.com/regulation/category/110 | Direitos reservados da FIA. Só citação | 2026-12-08 |
| Arquitetura hexagonal, Alistair Cockburn | ADR 0001 | https://alistair.cockburn.us/hexagonal-architecture/ | Artigo público | 2026-12-08 |
| JSON Schema | ADR 0001, contratos de arquivo | https://json-schema.org/ | Especificação aberta | 2026-12-08 |
| OpenFOAM v2606 | ADR 0006 e 0009, CFD | https://doc.openfoam.com/2606/ | GPL-3.0 | 2026-12-08 |
| Modelo de turbulência k-ômega SST, Menter, AIAA Journal 32(8), 1994 | ADR 0006 | https://doi.org/10.2514/3.12149 | Artigo publicado | 2026-12-08 |
| Fórmula de Pacejka, Tire and Vehicle Dynamics, 3ª ed., 2012 | ADR 0003, modelo de pneu | https://doi.org/10.1016/C2010-0-68548-8 | Livro publicado | 2026-12-08 |
| Modelo de bicicleta dinâmico, Rajamani, Vehicle Dynamics and Control, 2ª ed., 2012 | ADR 0003 | https://doi.org/10.1007/978-1-4614-1433-9 | Livro publicado | 2026-12-08 |
| NumPy | ADR 0003 e 0004 | https://numpy.org/doc/stable/ | BSD-3-Clause | 2026-12-08 |
| Hypothesis | ADR 0003, testes por propriedade | https://hypothesis.readthedocs.io/ | MPL-2.0 | 2026-12-08 |
| Gymnasium | ADR 0002 e 0004 | https://gymnasium.farama.org/ | MIT | 2026-12-08 |
| FastF1 | ADR 0002 e 0012. Exige assinatura F1TV desde a 3.9.0. Teste previsto para março de 2027 | https://docs.fastf1.dev/ e https://github.com/theOehrly/Fast-F1/releases/tag/v3.9.0 | MIT | 2026-12-23 |
| OpenF1, API histórica | ADR 0012 e spec 0.3.0, telemetria, voltas, pneus, clima e direção de prova | https://openf1.org/ | CC BY-NC-SA 4.0 | 2026-12-23 |
| racetrack-database, TU Munique, commit `e59595d` | Spec 0.3.0, linha central, larguras e linha de curvatura mínima de Interlagos | https://github.com/TUMFTM/racetrack-database | LGPL-3.0 | 2026-12-23 |
| OpenStreetMap | Spec 0.3.0, origem das linhas centrais do racetrack-database | https://www.openstreetmap.org/copyright | ODbL, com crédito | 2026-12-23 |
| TracingInsights, telemetria de 2026 | ADR 0012, conferência da posição processada pelo FastF1. Só consulta | https://github.com/TracingInsights/2026 | Apache-2.0 | 2026-12-23 |
| Recharts 3.11.3 | Spec 0.3.0, gráficos da página da pista | https://recharts.github.io/ | MIT | 2026-12-23 |
| Radix Primitives, `@radix-ui/react-slider` 1.7.1 e `@radix-ui/react-switch` 1.4.6 | Spec 0.3.0, controles da página da pista | https://www.radix-ui.com/primitives | MIT | 2026-12-23 |
| Lucide, `lucide-react` 1.96.0 | Spec 0.3.0, ícones da página da pista | https://lucide.dev/ | ISC | 2026-12-23 |
| Saira 5.3.1, por `@fontsource-variable/saira` | Spec 0.3.0, fonte da página da pista | https://github.com/Omnibus-Type/Saira | OFL-1.1 | 2026-12-23 |
| PlanetF1, zonas de Interlagos em 2026 | Spec 0.3.0 e roadmap, zonas de aerodinâmica ativa e pontos da ultrapassagem, aproximados | https://www.planetf1.com/news/fia-brazilian-grand-prix-2026-interlagos | Matéria publicada, só citação | 2026-12-23 |
| Sportscape Magazine, mapa de Interlagos em 2026 | Mesmo uso, segunda fonte | https://www.sportscapemagazine.com/blog/2026-sao-paulo-gp-track-map-reveals-two-straight-mode-zones-at-interlagos | Matéria publicada, só citação | 2026-12-23 |
| Band, nomes das curvas de Interlagos | Spec 0.3.0, nomes dos trechos na página da pista | https://www.band.com.br/esportes/velocidade/voce-sabia-confira-os-nomes-e-das-cruvas-do-autodromo-de-interlagos | Matéria publicada, só citação | 2026-12-23 |
| SciPy 1.18.1, `optimize.least_squares` | Spec 0.3.0, alinhamento da posição com a pista em `sim/src/neural_delta/telemetry/alignment.py`. A página consultada é a da versão 1.18.0 | https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.least_squares.html | BSD-3-Clause | 2026-12-23 |
| Curvatura de Menger, pelo círculo que passa por três pontos | Spec 0.3.0, curvatura em `sim/src/neural_delta/track/track.py` | https://en.wikipedia.org/wiki/Menger_curvature | CC BY-SA 4.0 | 2026-12-23 |
| Constante específica do ar seco, 287,05 J/(kg·K) | Spec 0.3.0, densidade do ar em `sim/src/neural_delta/aero/demand.py`. A página dá 287,0500676 | https://en.wikipedia.org/wiki/Density_of_air | CC BY-SA 4.0 | 2026-12-23 |
| Gravidade padrão, 9,80665 m/s², valor exato do CODATA | Spec 0.3.0, peso e aceleração em g em `sim/src/neural_delta/aero/demand.py` | https://physics.nist.gov/cgi-bin/cuu/Value?gn | Publicação do NIST, só citação | 2026-12-23 |
| Distância percorrida pela integral da velocidade no tempo, técnica documentada no FastF1 (`Telemetry.add_distance` e `integrate_distance`), sem uso do código | Spec 0.3.0, tempo das voltas de comparação | https://docs.fastf1.dev/core.html | MIT | 2026-12-23 |
| Regra do trapézio composta | Spec 0.3.0, integral da velocidade | https://numpy.org/doc/stable/reference/generated/numpy.trapezoid.html | BSD-3-Clause | 2026-12-23 |
| three.js | ADR 0005 | https://threejs.org/docs/ | MIT | 2026-12-08 |
| Next.js 16.5.1, exportação estática | ADR 0005, `web/` | https://nextjs.org/docs/app/guides/static-exports | MIT | 2026-12-08 |
| GitHub Pages | ADR 0005, hospedagem | https://docs.github.com/pages | Termos do GitHub | 2026-12-08 |
| Amazon EC2 Spot | ADR 0009 | https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/using-spot-instances.html | Serviço pago da AWS | 2026-12-08 |
| AWS Budgets | ADR 0009, alerta de orçamento | https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-managing-costs.html | Serviço da AWS | 2026-12-08 |
| Terraform e provedor AWS | ADR 0009 | https://registry.terraform.io/providers/hashicorp/aws/latest/docs | Terraform BUSL-1.1, provedor MPL-2.0 | 2026-12-08 |
| AWS CLI `aws login` e política `SignInLocalDevelopmentAccess` | Runbook `docs/operacao/cfd-na-aws.md`, sessão temporária | https://docs.aws.amazon.com/cli/latest/userguide/cli-configure-sign-in.html e https://docs.aws.amazon.com/aws-managed-policy/latest/reference/SignInLocalDevelopmentAccess.html | Documentação da AWS | 2026-12-09 |
| Perfil da AWS CLI com `role_arn` e `source_profile` | `docs/operacao/cfd-na-aws.md`, perfil `neural-delta` que assume o papel do operador | https://docs.aws.amazon.com/cli/latest/userguide/cli-configure-role.html | Documentação da AWS | 2026-12-19 |
| `credential_process` da AWS CLI | `docs/operacao/cfd-na-aws.md`, perfil que entrega a sessão do `aws login` ao perfil do projeto | https://docs.aws.amazon.com/cli/latest/userguide/cli-configure-sourcing-external.html | Documentação da AWS | 2026-12-19 |
| Limite de permissões do IAM | `infra/bootstrap/operator.tf` e `infra/iam.tf`, limite do papel da instância | https://docs.aws.amazon.com/IAM/latest/UserGuide/access_policies_boundaries.html | Documentação da AWS | 2026-12-19 |
| Referência de autorização da EC2 e do IAM | `infra/bootstrap/operator.tf`, ações, recursos e chaves de condição do papel do operador | https://docs.aws.amazon.com/service-authorization/latest/reference/list_amazonec2.html e https://docs.aws.amazon.com/service-authorization/latest/reference/list_awsidentityandaccessmanagementiam.html | Documentação da AWS | 2026-12-19 |
| Condições personalizadas e simulação em testes do Terraform | `infra/storage.tf`, `infra/bootstrap/operator.tf` e `infra/tests/shutdown_behavior.tftest.hcl` | https://developer.hashicorp.com/terraform/language/expressions/custom-conditions e https://developer.hashicorp.com/terraform/language/tests/mocking | BUSL-1.1 | 2026-12-19 |
| TFLint | `.github/workflows/ci-terraform.yml` | https://github.com/terraform-linters/tflint | MPL-2.0 | 2026-12-19 |
| Gitleaks | `.githooks/`, `.github/workflows/seguranca.yml` | https://github.com/gitleaks/gitleaks | MIT | 2026-12-19 |
| Amazon EC2, comportamento de desligamento iniciado pela instância | `infra/compute.tf`, `instance_initiated_shutdown_behavior` | https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/Using_ChangingInstanceInitiatedShutdownBehavior.html | Documentação da AWS | 2026-12-09 |
| Amazon EC2 Spot, comportamento de interrupção | Relatório da spec 0.2.0, desligamento do spot | https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/interruption-behavior.html | Documentação da AWS | 2026-12-09 |
| Celik, Ghia, Roache e Freitas, Procedure for Estimation and Reporting of Uncertainty Due to Discretization in CFD Applications, com a política editorial do ASME Journal of Fluids Engineering | Spec 0.2.1 e relatório da cfd da 0.2.0, CA-05: três ordens de queda dos resíduos, erro de iteração uma ordem abaixo do de discretização, método de segunda ordem. Journal of Fluids Engineering 130(7), 078001, 2008, confirmado no Crossref | https://doi.org/10.1115/1.2960953 e https://qa12.asme.org/wwwasmeorg/media/ResourceFiles/Shop/Journals/JFENumAccuracy.pdf | Publicação da ASME, só citação | 2026-12-09 |
| Eça e Hoekstra, On the Influence of the Iterative Error in the Numerical Uncertainty of Ship Viscous Flow Calculations, 26th Symposium on Naval Hydrodynamics, Roma, 2006 | Relatório da spec 0.2.0, CA-05: erro de iteração 2 a 3 ordens abaixo do de discretização. Só o resumo foi lido | https://www.marin.nl/en/publications/on-the-influence-of-the-iterative-error-in-the-numerical-uncertainty-of-ship-viscous-flow-calculations | Publicação, só citação | 2026-12-09 |
| Flyvbjerg e Petersen, Error estimates on averages of correlated data, J. Chem. Phys. 91(1), 461-466, 1989 | Spec 0.2.1, CA-05, incerteza da média por médias de lotes em `sim/src/neural_delta/cfd_results/convergence.py`. Só os metadados foram confirmados, pelo Crossref | https://doi.org/10.1063/1.457480 | Publicação, só citação | 2026-12-09 |
| MLflow Tracking | ADR 0010 | https://mlflow.org/docs/latest/ml/tracking/ | Apache-2.0 | 2026-12-08 |
| SHA-256, FIPS 180-4 | ADR 0010, manifesto de dados | https://csrc.nist.gov/pubs/fips/180-4/upd1/final | Padrão público | 2026-12-08 |
| Python 3.14 | `sim/`, linguagem e imagem base | https://docs.python.org/3.14/ e https://hub.docker.com/_/python | PSF-2.0 | 2026-12-08 |
| uv e uv_build 0.13.13 | `sim/`, dependências, lockfile, build e imagem Docker | https://docs.astral.sh/uv/ | MIT ou Apache-2.0 | 2026-12-08 |
| ruff 0.17.6 | `sim/`, lint e formatação | https://docs.astral.sh/ruff/ | MIT | 2026-12-08 |
| pyright 1.1.414 | `sim/`, tipos em modo strict | https://github.com/microsoft/pyright/blob/1.1.414/docs/configuration.md | MIT | 2026-12-08 |
| pytest 9.2.0 | `sim/`, testes | https://docs.pytest.org/en/stable/ | MIT | 2026-12-08 |
| import-linter 2.17 | `sim/`, teste de arquitetura | https://github.com/import-linter/import-linter/tree/v2.17/docs | BSD-2-Clause | 2026-12-08 |
| Pydantic 2.14.4 | `platform`, validação da configuração e do manifesto | https://github.com/pydantic/pydantic/tree/v2.14.1/docs | MIT | 2026-12-08 |
| pydantic-settings 2.16.4 | `platform`, configuração por variável de ambiente | https://github.com/pydantic/pydantic-settings/blob/v2.16.2/docs/index.md | MIT | 2026-12-08 |
| structlog 26.1.0 | `platform`, logs em JSON | https://www.structlog.org/en/stable/ | MIT ou Apache-2.0 | 2026-12-08 |
| Typer 0.29.3 | `cli`, linha de comando | https://typer.tiangolo.com/ | MIT | 2026-12-08 |
| MLflow 3.18.0 | `platform`, experimentos, e serviço `mlflow` do compose | https://mlflow.org/docs/latest/ | Apache-2.0 | 2026-12-08 |
| jsonschema 4.26.0 | `sim/`, teste do manifesto contra o contrato | https://github.com/python-jsonschema/jsonschema/tree/v4.26.0/docs | MIT | 2026-12-08 |
| Git | Imagem do `sim`, leitura do commit | https://git-scm.com/docs | GPL-2.0 | 2026-12-08 |
| Método de Monte Carlo para estimar pi | `cli`, cálculo do `smoke` | Metropolis e Ulam, The Monte Carlo Method, JASA 44(247), 1949, https://doi.org/10.1080/01621459.1949.10483310 | Artigo publicado | 2026-12-08 |
| Node.js 26.14.0 LTS e imagem oficial `node` | `web/.nvmrc`, Dockerfile e CI | https://github.com/nodejs/Release e https://hub.docker.com/_/node | MIT | 2026-12-08 |
| React e React DOM 19.3.1 | `web/` | https://github.com/facebook/react | MIT | 2026-12-08 |
| next-intl 4.17.1 | `web/`, textos de interface | https://next-intl.dev/docs/routing/middleware | MIT | 2026-12-08 |
| TypeScript 6.0.3 | `web/` | https://www.typescriptlang.org/docs/ | Apache-2.0 | 2026-12-08 |
| ESLint 10.16.0 e eslint-config-next 16.5.1 | `web/`, lint | https://nextjs.org/docs/app/api-reference/config/eslint | MIT | 2026-12-08 |
| Regra `react/jsx-no-literals` | `web/eslint.config.mjs` | https://github.com/jsx-eslint/eslint-plugin-react/blob/master/docs/rules/jsx-no-literals.md | MIT | 2026-12-08 |
| Prettier 3.10.2 | `web/`, formatação | https://prettier.io/docs/ | MIT | 2026-12-08 |
| Vitest 5.1.2 | `web/`, testes | https://vitest.dev/ | MIT | 2026-12-08 |
| Tipos do DefinitelyTyped para Node e React | `web/` | https://github.com/DefinitelyTyped/DefinitelyTyped | MIT | 2026-12-08 |
| Docker Compose | `compose.yaml`, ambiente local com um comando | https://docs.docker.com/compose/ | Apache-2.0 | 2026-12-08 |
| actions/checkout v7.0.1 | `ci-python.yml` e `ci-typescript.yml` | https://github.com/actions/checkout | MIT | 2026-12-08 |
| astral-sh/setup-uv v10.4.2 | `ci-python.yml` | https://github.com/astral-sh/setup-uv | MIT | 2026-12-08 |
| actions/setup-node v7.2.0 | `ci-typescript.yml` | https://github.com/actions/setup-node | MIT | 2026-12-08 |
| CodeQL e github/codeql-action v4.39.7 | `seguranca.yml`, análise de Python, JavaScript e TypeScript e GitHub Actions | https://github.com/github/codeql-action e https://github.com/actions/starter-workflows/blob/main/code-scanning/codeql.yml | Ação MIT. Uso gratuito em repositório público, pelos termos do GitHub | 2026-12-08 |
| Contributor Covenant 3.0 | `CODE_OF_CONDUCT.md` | https://www.contributor-covenant.org/version/3/0/ | CC BY-SA 4.0 | 2026-12-08 |
| OpenSSF Scorecard e ossf/scorecard-action v2.6.0 | `scorecard.yml`, medição das práticas de segurança do repositório | https://github.com/ossf/scorecard-action | Apache-2.0 | 2026-12-08 |
| actions/upload-artifact v7.0.2 | `scorecard.yml`, guarda o SARIF da execução | https://github.com/actions/upload-artifact | MIT | 2026-12-08 |
| docker/setup-buildx-action v4.4.1 | `imagem.yml`, construção das imagens de `cfd/`, `sim/` e `web/` | https://github.com/docker/setup-buildx-action | Apache-2.0 | 2026-12-23 |
| Relato privado de vulnerabilidade do GitHub | `SECURITY.md` | https://docs.github.com/code-security/security-advisories/working-with-repository-security-advisories/configuring-private-vulnerability-reporting-for-a-repository | Termos do GitHub | 2026-12-08 |
| Formulários de issue do GitHub | `.github/ISSUE_TEMPLATE/` | https://docs.github.com/communities/using-templates-to-encourage-useful-issues-and-pull-requests/syntax-for-issue-forms | Termos do GitHub | 2026-12-08 |
| build123d 0.14.0 | Spec 0.2.0, gerador da geometria, `export_stl` e `export_gltf` | https://build123d.readthedocs.io/ e https://pypi.org/project/build123d/ | Apache-2.0 | 2026-12-08 |
| cadquery-ocp-novtk 8.0, OpenCascade para Python | Spec 0.2.0, núcleo geométrico do build123d | https://pypi.org/project/cadquery-ocp-novtk/ | Apache-2.0 | 2026-12-08 |
| @react-three/fiber 9.8.2 | Spec 0.2.0, cena 3D em `web/` | https://r3f.docs.pmnd.rs/getting-started/installation | MIT | 2026-12-08 |
| three 0.187.0 | Spec 0.2.0, cena 3D em `web/` | https://threejs.org/docs/ | MIT | 2026-12-08 |
| Katz, Aerodynamics of Race Cars, Annual Review of Fluid Mechanics 38, 2006 | Spec 0.2.0, faixa de referência dos coeficientes | https://doi.org/10.1146/annurev.fluid.38.050304.092016 | Artigo publicado | 2026-12-08 |
| Joslin e Brinklow, rear wing placement and underbody aerodynamic interactions, 2025 | Spec 0.2.0, faixa de referência dos coeficientes de monoposto por CFD | https://doi.org/10.1177/17543371251384445 | Artigo publicado | 2026-12-08 |
| Anúncio da FIA do regulamento de 2026, metas de carga aerodinâmica e arrasto | Spec 0.2.0, direção da comparação | https://fia.com/node/51855 | Direitos reservados da FIA. Só citação | 2026-12-08 |
| Amazon EC2 On-Demand e preço da c7a.8xlarge | ADR 0011 e spec 0.2.0, instância e custo | https://aws.amazon.com/ec2/pricing/on-demand/ e https://instances.vantage.sh/aws/ec2/c7a.8xlarge | Serviço pago da AWS | 2026-12-08 |
| Katz, Aerodynamics of Race Cars, Table 1, carga total típica de um carro de fórmula do tipo Indy a 200 mph, citando Page (2000) | Spec 0.2.0, CA-16, comparação da carga no README. Spec 0.3.0, carro de referência com CL·A de cerca de 4,5 m² no `aero demand` | https://doi.org/10.1146/annurev.fluid.38.050304.092016 | Artigo publicado, só citação | 2026-12-13 |
| Atualização da Formula 1 sobre o regulamento de 2026, carga cerca de 15 a 30% menor e arrasto até 40% menor | Spec 0.2.0, CA-16, ADR 0013 e spec 0.4.0, redução aplicada ao carro provisório, direção revisada depois do anúncio de 2024 | https://corp.formula1.com/f1-2026-regulations-terminology-update/ | Direitos reservados da Formula 1. Só citação | 2026-12-13 |
| pygltflib 1.16.5 | Spec 0.2.0, escrita do glb em `sim/src/neural_delta/geometry/gltf.py` | https://gitlab.com/dodgyville/pygltflib | MIT | 2026-12-08 |
| Especificação glTF 2.0 da Khronos | Spec 0.2.0, glb escrito pela `sim` e lido pela `web`, atributo próprio `_PRESSURE_COEFFICIENT` | https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html | Especificação com direitos da Khronos, reprodução condicionada | 2026-12-09 |
| Ordenadas dos aerofólios NACA de quatro dígitos, Ladson e outros, NASA TM-4741, 1996 | Spec 0.2.0, perfis das asas em `sim/src/neural_delta/geometry/wings.py` | https://ntrs.nasa.gov/citations/19970008124 | Obra do governo dos EUA | 2026-12-09 |
| Reduções dos pneus de 2026, 25 e 30 mm na largura e 15 e 10 mm no diâmetro | Spec 0.2.0, pneus de 280/705 mm e 375/710 mm em `sim/src/neural_delta/geometry/design.py`, valor final derivado e tratado como interpretação | https://press.pirelli.com/pirelli-reveals-2026-f1-tyres-a-fresh-logo-design-and-new-compounds/ e https://www.formula1.com/en/latest/article/the-beginners-guide-to-formula-1-tyres.61SvF0Kfg29UR2SPhakDqd | Citação de fato | 2026-12-08 |
| Diâmetro anterior do pneu de 720 mm | Spec 0.2.0, base da redução do diâmetro | https://www.autosport.com/f1/news/smaller-f1-tyres-similar-grip-pirellis-2026-challenge/10623937/ | Citação de fato | 2026-12-09 |
| Larguras anteriores do pneu de 305 e 405 mm | Spec 0.2.0, base da redução da largura | https://www.silverstone.co.uk/index.php/news/five-biggest-changes-coming-f1-2026-regulations | Citação de fato | 2026-12-09 |
| Möller e Trumbore, Fast, Minimum Storage Ray-Triangle Intersection, Journal of Graphics Tools 2(1), 21 a 28, 1997 | Spec 0.2.0, verificação de interseção em `sim/src/neural_delta/geometry/mesh.py`, confirmado no Crossref | https://doi.org/10.1080/10867651.1997.10487468 | Artigo, só o algoritmo | 2026-12-13 |
| SciPy 1.18.1, `spatial.cKDTree`, `sparse` e `sparse.csgraph` | Spec 0.2.0, `sim/src/neural_delta/geometry/proximity.py` e pressão por vizinho mais próximo em `cfd_results/scene_elements.py` | https://docs.scipy.org/doc/scipy/reference/generated/scipy.spatial.cKDTree.html | BSD-3-Clause | 2026-12-09 |
| jsonschema 4.26.0 | Spec 0.2.0, teste da cena contra o contrato em `sim/`, só em desenvolvimento | https://python-jsonschema.readthedocs.io/ | MIT | 2026-12-09 |
| Equação de arrasto e pressão dinâmica, NASA Glenn | Spec 0.2.0, forças proporcionais a q vezes área vezes coeficiente em `sim/src/neural_delta/aero/force_model.py` | https://www.grc.nasa.gov/www/k-12/VirtualAero/BottleRocket/airplane/drageq.html | Obra do governo dos EUA | 2026-12-09 |
| Imagem `opencfd/openfoam-run:2606` | Spec 0.2.0, base da CFD em `cfd/Dockerfile`, pacote OpenFOAM 2606.0~rc2 | https://hub.docker.com/r/opencfd/openfoam-run | GPL-3.0-or-later | 2026-12-08 |
| Tutorial `simpleFoam/motorBike` do OpenFOAM v2606 | Spec 0.2.0, ponto de partida de `cfd/case/`, que fica em GPL-3.0-or-later | https://doc.openfoam.com/2606/ | GPL-3.0-or-later | 2026-12-08 |
| AWS CLI 2 | Spec 0.2.0, `infra/nd_cloud/` e script da instância | https://docs.aws.amazon.com/cli/latest/ | Apache-2.0 | 2026-12-08 |
| Amazon Linux 2023 | Spec 0.2.0, AMI da instância em `infra/compute.tf` | https://docs.aws.amazon.com/linux/al2023/release-notes/relnotes.html | Termos da AWS | 2026-12-08 |
| Backend S3 do Terraform com `use_lockfile` | Spec 0.2.0, `infra/versions.tf` | https://developer.hashicorp.com/terraform/language/backend/s3 | BUSL-1.1 | 2026-12-08 |
| Histórico de preço spot e Price List API | Spec 0.2.0, estimativa de custo em `infra/nd_cloud/pricing.py` | https://docs.aws.amazon.com/cli/latest/reference/ec2/describe-spot-price-history.html e https://docs.aws.amazon.com/cli/latest/reference/pricing/get-products.html | Serviço da AWS | 2026-12-08 |
| Preço de IPv4 público e de volume gp3 | Spec 0.2.0, constantes de `infra/nd_cloud/pricing.py` | https://aws.amazon.com/blogs/aws/new-aws-public-ipv4-address-charge-public-ip-insights e https://aws.amazon.com/ebs/pricing | Serviço pago da AWS | 2026-12-08 |
| Preço da c7a.16xlarge sob demanda e spot | Spec 0.2.0, runbook e estimativa de custo | https://instances.vantage.sh/aws/ec2/c7a.16xlarge e https://www.doit.com/compute/spot/us-east-1/c7a.16xlarge | Serviço pago da AWS | 2026-12-09 |
| Campo `IncludeCredit` do AWS Budgets, padrão verdadeiro | Spec 0.2.0, `include_credit = false` em `infra/bootstrap/` | https://docs.aws.amazon.com/aws-cost-management/latest/APIReference/API_budgets_CostTypes.html | Serviço da AWS | 2026-12-09 |
| Service Quotas, comandos `get-service-quota`, `request-service-quota-increase` e `list-requested-service-quota-change-history` | Spec 0.2.0, runbook, antes de começar | https://docs.aws.amazon.com/cli/latest/reference/service-quotas/ | Apache-2.0 | 2026-12-09 |
| Fonte de dados `aws_ec2_instance_type` e comando `describe-instance-types` | Spec 0.2.0, núcleos da instância em `infra/compute.tf` e `infra/nd_cloud/pricing.py` | https://registry.terraform.io/providers/hashicorp/aws/latest/docs/data-sources/ec2_instance_type e https://docs.aws.amazon.com/cli/latest/reference/ec2/describe-instance-types.html | MPL-2.0 e Apache-2.0 | 2026-12-09 |
| Trivy 0.70.0 | Spec 0.2.0, verificação local de `cfd/` e `infra/`, e o job `vulnerabilidades` do CI | https://github.com/aquasecurity/trivy | Apache-2.0 | 2026-12-08 |
| hashicorp/setup-terraform v4.0.1 | Spec 0.2.0, job `infra-terraform` em `.github/workflows/ci-infra.yml` | https://github.com/hashicorp/setup-terraform | MPL-2.0 | 2026-12-12 |
| @types/three 0.187.0 | Spec 0.2.0, tipos do three em `web/` | https://github.com/DefinitelyTyped/DefinitelyTyped/tree/master/types/three | MIT | 2026-12-09 |
| Ajv 8.20.0 | Spec 0.2.0, validação do `scene.json` contra o contrato em `web/` | https://ajv.js.org/json-schema.html | MIT | 2026-12-09 |
| Interleaved gradient noise, Jimenez, SIGGRAPH 2014 | Spec 0.2.0, pontilhado da troca de geometria em `web/src/aero/scene/car-model.tsx`, só a fórmula | https://www.iryoku.com/next-generation-post-processing-in-call-of-duty-advanced-warfare/ | Sem licença declarada na página. Só a fórmula é usada | 2026-12-09 |
| `laptime-simulation`, TU Munique, `F1_Shanghai.ini` no commit `afa0aa7`, só os valores | ADR 0013 e spec 0.4.0, carga, arrasto, atrito do pneu e queda com a carga, divisão da carga, rolagem e transmissão | https://github.com/TUMFTM/laptime-simulation | LGPL-3.0 | 2026-12-29 |
| Limebeer, Perantoni e Rao, Optimal control of Formula One car energy recovery systems, 2014, apêndices A e B | ADR 0013 e spec 0.4.0, segundo pneu, altura do centro de massa e inércia de guinada | https://ora.ox.ac.uk/objects/uuid:db0437cc-0b4f-495d-96d5-524ea4bfda5e | Artigo publicado, só citação | 2026-12-29 |
| FIA, 2026 Formula 1 Power Unit, PU Technical Regulations, resumo público | Spec 0.4.0, potência de cerca de 400 kW do motor a combustão | https://fia.com/file/186874/download | Direitos reservados da FIA. Só citação | 2026-12-29 |
| Pirelli, mudanças da Fórmula 1 em 2026, e The Race, peso mínimo de 768 kg | Spec 0.4.0, massa total mínima com pneus. Lido só no resumo da busca | https://www.pirelli.com/global/en-ww/race/racingspot/formula-1/new-2026-f1-rules-187730/ e https://www.the-race.com/formula-1/f1-2026-minimum-weight-complaints-miss-the-point/ | Matérias publicadas, só citação | 2026-12-29 |
| Hypothesis 6.179.0 | Spec 0.4.0, testes por propriedade do modelo físico | https://hypothesis.readthedocs.io/ | MPL-2.0 | 2026-12-29 |
| gpuSimpleFoam | ADR 0014, só como alternativa descartada, sem uso no projeto | https://github.com/Kev96Xiao/gpuSimpleFoam | GPL-3.0 | 2026-12-31 |
| Python, `dataclasses` congeladas | ADR 0015 e spec 0.4.0, objetos do domínio | https://docs.python.org/3/library/dataclasses.html | PSF-2.0 | 2026-12-31 |
| GitHub Actions, executores hospedados | Spec 0.4.1, geometria oficial, `surfaceCheck` e ensaio de malha | https://docs.github.com/en/actions/reference/runners/github-hosted-runners | Serviço do GitHub, sem custo em repositório público | 2026-12-31 |
