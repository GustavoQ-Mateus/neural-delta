# Contributing

Thanks for your interest in Neural Delta. This is a personal portfolio project with one maintainer, so the scope of each version is decided in advance. Issues with bugs, questions and ideas are welcome in English or Portuguese.

The full rules live in [`AGENTS.md`](AGENTS.md), written in Portuguese. This page is the short version.

## How work happens
1. **Spec first.** Every change belongs to a specification in [`docs/specs/`](docs/specs/). No code is merged without an approved spec, and new scope becomes a new spec. Architecture decisions are recorded as ADRs in [`docs/adr/`](docs/adr/).
2. **Branch from `main`.** Use `feature/<short-name>`, `fix/<short-name>`, `docs/<short-name>` or `chore/<short-name>`. Never commit to `main` directly.
3. **Conventional Commits,** one line: `type(scope): description`, in the imperative, lowercase and without a final period. Types: feat, fix, refactor, test, docs, chore, build, ci, perf.
4. **Pull request** following the template, with the spec, what changed and how each acceptance criterion was verified. Merges are squash only.
5. **CI must be green:** lint, formatting, type checks, tests, architecture tests, CodeQL, gitleaks and Trivy.

## Running the checks
| Folder | Tools | Commands |
|---|---|---|
| `sim/` | Python 3.14 and uv | `uv sync --locked`, `uv run ruff check .`, `uv run ruff format --check .`, `uv run pyright`, `uv run pytest` |
| `web/` | Node.js 26.14.0 | `npm ci`, `npx eslint .`, `npx prettier --check .`, `npx tsc --noEmit`, `npx vitest run`, `npx next build` |

The local environment starts with `docker compose up`, as described in the [README](README.en.md).

## Ground rules
- Code, names, tests and log messages in English. Interface text in Brazilian Portuguese and English, always through the translation files.
- Every new dependency, technique, dataset or media comes with its public source in [`docs/referencias.md`](docs/referencias.md).
- No secrets, no real personal data and no downloaded data in the repository.
- Drivers, teams and championship use fictional names. No logo, name or visual identity of Formula 1, the FIA or any team. The project is unofficial and non-commercial.
- Security issues go through [`SECURITY.md`](SECURITY.md), never through a public issue.

By contributing you agree to follow the [Code of Conduct](CODE_OF_CONDUCT.md), and your contribution is licensed under the [MIT License](LICENSE).
