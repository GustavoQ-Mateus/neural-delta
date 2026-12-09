[**English**](README.md) | [Português](README.pt-BR.md)

# Neural Delta

A racing simulator where neural networks drive cars with real physics, learn their own racing line and simulate the next race to predict its result.

## Status
Foundation delivered in spec 0.1.0. The repository has its structure, a local environment that starts with one command, validated configuration, structured logs, experiment tracking, a data manifest, architecture tests and CI. There is no physics, track or car yet. The next spec, 0.2.0, brings the aerodynamic simulation. The plan is in [`docs/roadmap.md`](docs/roadmap.md).

## Why it exists
Race predictions usually come from statistics about who starts in front. Neural Delta tries the opposite: simulate the whole weekend with physics calibrated by real telemetry and virtual drivers that learned each real driver's style, then check the prediction against the real race.

## Repository layout
| Folder | Content |
|---|---|
| `sim/` | Python package `neural_delta`, split by bounded context: `track`, `vehicle`, `aero`, `driving`, `learning` and `telemetry`, plus `platform` and the `neural-delta` command line |
| `web/` | Next.js site in TypeScript, exported as static files, in English and Brazilian Portuguese, with light and dark themes |
| `data/` | Downloaded data, manifest and experiment store. Never tracked by git |
| `docs/` | Product, architecture, ADRs, specs, contracts and security |

## Running locally
You need Docker with Compose.

```
cp .env.example .env
docker compose up
```

- Site: http://localhost:3000
- MLflow, the experiment tracker: http://localhost:5000

Record a first experiment run from the container:

```
docker compose run --rm sim experiment smoke --seed 7
```

The run shows up in MLflow with its seed, git commit, uncommitted change flag, data manifest hash, regulation edition, physics model version, parameters and environment versions. The command refuses to run when any of them is missing.

The containers run as user 1000. On a Linux host whose user has another id, the `mlflow` and `sim` services cannot write to `data/`.

## Development without Docker
| Folder | Tools | Checks |
|---|---|---|
| `sim/` | Python 3.14 and uv | `uv sync --locked`, `uv run ruff check .`, `uv run ruff format --check .`, `uv run pyright`, `uv run pytest` |
| `web/` | Node.js 26.14.0 | `npm ci`, `npx eslint .`, `npx prettier --check .`, `npx tsc --noEmit`, `npx vitest run`, `npx next build` |

From the repository root, with `.env` in place, the command line runs as `uv run --project sim neural-delta experiment smoke --seed 7`.

## Contributing
See [CONTRIBUTING.md](CONTRIBUTING.md) and the [Code of Conduct](CODE_OF_CONDUCT.md). Report vulnerabilities privately as described in [SECURITY.md](SECURITY.md).

## Disclaimer
Unofficial and non-commercial. Drivers, teams and championship use fictional names. Not affiliated with Formula 1, the FIA or any team. Public telemetry is downloaded by script on the user's machine and is never stored in this repository.

## License
MIT. Made by Gustavo Queiroz Mateus, [LinkedIn](https://www.linkedin.com/in/gustavo-queiroz-mateus-935255283/).
