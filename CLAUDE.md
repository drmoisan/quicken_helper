@AGENTS.md

# CLAUDE.md

Claude-specific standing instructions for this repository. `AGENTS.md`, imported above, holds the guidance shared by every agent.

## Coverage Thresholds

These thresholds govern every Python coverage gate in this repository, including the CI step `Enforce Python coverage thresholds`, and the TypeScript Jest gate, where `jest.config.cjs` reads the same two lines and applies them to each production file under `desktop/`.

- Line coverage >= 85%
- Branch coverage >= 75%

These figures are the harness defaults. Issue #32 raised them from 64% line and 44% branch; the supporting run is the final-QA coverage evidence under `.dev/active/0032-coverage-threshold-increase/evidence/qa-gates/`. Thresholds are never met by excluding production files from measurement, and changed lines must not lose coverage.

## Compliance Reading Order

Read these files in order before changing code or tests:

1. `CLAUDE.md`
2. `.claude/rules/general-code-change.md`
3. `.claude/rules/general-unit-test.md`
4. `.claude/rules/python.md`
5. `.claude/rules/python-suppressions.md`
6. `.claude/rules/powershell.md`
7. `.claude/rules/tonality.md`

For TypeScript code under `desktop/` and its tests under `tests/desktop/`, `.claude/rules/typescript.md` and `.claude/rules/typescript-suppressions.md` also apply.

## Architecture

The application package is `quicken_helper/`:

- `controllers` — application workflows: loading, matching, and comparison sessions.
- `credentials` — the credential store interface, the Windows credential vault adapter, and the retailer password policy.
- `data_model` — the domain model, in four subpackages:
  - `interfaces` — protocols and enumerations.
  - `q_wrapper` — the Quicken (QIF) domain objects.
  - `qif_parsers_emitters` — QIF parsing and emitting.
  - `excel` — the Excel-side domain objects.
- `legacy` — earlier conversion utilities that are still in use, including the QDX probe CLI.
- `orders` — the retailer order model, order source adapters, order and match persistence, and matching of orders to loaded QIF transactions.
- `settings` — the per-user settings file: data-directory resolution, defaults, validation, and atomic updates.
- `sidecar` — the JSON-RPC 2.0 process that the desktop shell starts (`python -m quicken_helper.sidecar`); protocol under `contracts/sidecar-protocol/v1/`.
- `storage` — SQLAlchemy Core storage on SQLite or Postgres: exact-decimal money columns, per-package migrations, engine selection with a storage identity check, and the Postgres container helper.
- `utilities` — conversion, I/O, and logging helpers.

Tests are mirrored under `tests/` with the same package structure. `deploy/postgres/` holds the Compose file of the dedicated Postgres container that `quicken_helper.storage.postgres_container` starts.

The desktop front end is TypeScript under `desktop/`, in the layers of epic decision D6, with tests mirrored under `tests/desktop/`:

- `desktop/shared` — protocol types and pure helpers; imports no other layer and no Node or Electron module.
- `desktop/main` — the Electron main process; never imports the renderer.
- `desktop/preload` — the context bridge; imports only preload, shared, and Electron modules.
- `desktop/renderer` — the React application built with Vite; imports only renderer and shared modules and no Node module.

`.dependency-cruiser.cjs` enforces these layer rules.

## Toolchain

Run the toolchain in this order and restart from the first step when any step fails or rewrites a file:

1. Format: `poetry run black --check .` (use `poetry run black .` to apply formatting).
2. Lint: `poetry run ruff check --no-fix` (the configured `fix = true` applies to local `ruff check` runs without `--no-fix`).
3. Type check: `poetry run pyright` (strict mode; 0 errors required).
4. Test: `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest`, which runs `poetry run pytest -n auto` with the integration and golden lanes excluded. Add `--cov --cov-branch --cov-report=term-missing` for a coverage run.

Coverage runs write `artifacts/python/lcov.info` and `artifacts/python/coverage.json`; CI also writes `coverage.xml`.

In an agent worktree, run Poetry commands as `env -u VIRTUAL_ENV poetry ...`, as the execution-environment skill states.

The TypeScript toolchain runs from the root npm package (Node 22, `package.json`, `package-lock.json`) in this order, with the same restart rule:

1. Install: `npm ci`.
2. Format: `npm run format:check` (use `npm run format` to apply formatting).
3. Lint: `npm run lint`.
4. Type check: `npm run typecheck`.
5. Architecture boundaries: `npm run lint:arch`.
6. Test: `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest --coverage`, which runs `node run-jest.cjs` (CI runs `npm run test:unit:coverage`).
7. Build: `npm run build:renderer`.

Jest coverage runs write `artifacts/typescript/coverage` (`coverage-summary.json`, `lcov.info`).

The Windows packaging build is `poetry install --with packaging`, then `npm run package`, which runs `build:desktop`, `package:sidecar` (PyInstaller, into `artifacts/desktop-build/sidecar/`), and `package:desktop` (electron-builder with `electron-builder.yml`, into `artifacts/desktop-build/electron/win-unpacked/`). It is not a toolchain stage; CI runs it in `Desktop packaging smoke`.

## Trunk and CI

- `main` is the trunk. Pull requests target `main`.
- Workflow `CI` (`.github/workflows/ci.yml`) produces nine checks: `Workflow lint`, `quality-checks7 / Python 3.13 static`, `quality-checks7 / Code Quality & Tests (3.13)`, `desktop / TypeScript toolchain`, `Desktop packaging smoke`, `Privacy scan`, `Postgres integration (Linux)`, `CI full run`, and `CI Required Gate`.
  - `Workflow lint` runs actionlint, the commit-SHA pin check for every action reference, and the schema check of `.github/dependabot.yml`.
  - `quality-checks7 / Python 3.13 static` runs on a Linux runner: `poetry check --lock`, Black, Ruff, and Pyright.
  - `quality-checks7 / Code Quality & Tests (3.13)` runs on a Windows runner, because the application targets Windows: pytest with coverage and the coverage threshold step. Pyright is pinned to the Windows platform in `pyproject.toml` so that the Linux static job reports the same results.
  - `desktop / TypeScript toolchain` (job `typescript-checks`) runs on a Windows runner: `npm ci`, `format:check`, `lint`, `typecheck`, `lint:arch`, a step that requires the committed boundary-violation fixture to be rejected by `renderer-no-node-builtins`, `test:unit:coverage`, `build:renderer`, and the upload of `artifacts/typescript/coverage`.
  - `Desktop packaging smoke` (job `desktop-package-smoke`) runs on a Windows runner: `poetry install --only main,packaging`, `npm ci`, `npm run package`, a handshake with the frozen sidecar that requires `protocol_version` `1.0` and exit code 0, and a check that the unpacked build contains `resources/sidecar/quicken-helper-sidecar.exe`.
  - `Privacy scan` (job `privacy-scan`) runs on a Linux runner with the Python standard library only: `scripts/privacy/check_private_data.py` in range mode over the pull request's own commits on pull requests, and in tree mode on every event. Owner patterns come from the repository secret `PRIVACY_DENY_PATTERNS`; accepted findings in push-down files are listed in `config/privacy-baseline.json`.
  - `Postgres integration (Linux)` (job `postgres-integration`) runs on a Linux runner with a `postgres:16` service container that uses trust authentication: `poetry install --with dev` and `pytest -m integration` over `tests/storage`, with a password-free `QUICKEN_HELPER_TEST_POSTGRES_URL` and no coverage.
  - `CI full run` requires the seven jobs above (including `typescript-checks` and `desktop-package-smoke`); `CI Required Gate` fails unless every other job, including `typescript-checks` and `desktop-package-smoke`, succeeds.
- The test job contains the step `Enforce Python coverage thresholds`. The step reads `## Coverage Thresholds` of this file and requires the exact forms `- Line coverage >= NN%` and `- Branch coverage >= NN%` at the start of a line; a missing line, or a total of `artifacts/python/coverage.json` below its threshold, fails the step. `jest.config.cjs` reads the same threshold lines, fails when either is missing, and applies them to each file under `desktop/`. Neither the workflow nor the Jest configuration holds another copy of the thresholds.
- `.github/dependabot.yml` groups every ecosystem, including `npm`, in one weekly pull request into `main`; semver-major updates of `typescript` and `eslint` are ignored. It takes effect only when the file is on the default branch; `docs/developer-tooling.md` describes the activation step and the limits.

## Repository Hygiene

- `artifacts/` is untracked, except `artifacts/claude-customizations/`, which holds the push-down records.
- Paths listed in `.push-down-manifest.json` (including `AGENTS.md`) are maintained by the harness push-down and are not edited by hand.
- Generated outputs (`.coverage`, `coverage.xml`, `htmlcov/`, `.pytest_cache/`, and the Pyright logs) are ignored and are not committed.
