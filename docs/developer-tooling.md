# Developer Tooling

This document summarizes the core developer tooling for `quicken_helper`: what it is for, and the basic commands you should run during everyday development.

The coverage thresholds, the policy reading order, and the CI check names are stated in [CLAUDE.md](../CLAUDE.md) at the repository root.

All commands below assume you are in the project root and have run:

- `poetry install --with dev,lint` – create the managed `.venv` with runtime, dev, and lint dependencies.
- `poetry run pre-commit install` – install local git hooks that mirror CI behavior.

You can either activate the Poetry virtualenv (`poetry shell`) or prefix commands with `poetry run`.

Logging: importing the package no longer configures logging, so the tests and the toolchain need no `logs/` directory. The sidecar entry point (`python -m quicken_helper.sidecar`, started by the desktop shell) calls `configure_logging()` at start-up, which writes `app.log` to the repository-root `logs/` directory by default and creates the directory when it is absent. Set the environment variable `QUICKEN_HELPER_LOG_DIR` to write the log to another directory; the packaged desktop application sets it to the Electron logs folder of the user profile unless it is already set. The `logs/` directory is ignored by git.

## Formatting – Black

- **Purpose**: Enforce a consistent, automatic code style across the project.
- **Primary command**:  
  - Format in place: `poetry run black .`  
  - Check only (no writes): `poetry run black --check .`
- **When to use**: Before committing, or whenever you touch Python code.

## Linting – Ruff

- **Purpose**: Catch common bugs and style issues (imports, unused variables, etc.).
- **Primary command**: `poetry run ruff check` (applies safe fixes, because `pyproject.toml` sets `fix = true`)
  - Check only (no writes, as in CI): `poetry run ruff check --no-fix`
  - Configuration lives in `pyproject.toml` under `[tool.ruff]` and `[tool.ruff.lint]`. The pushed-down harness trees (`.claude`, `.agents`, `.codex`) and `artifacts` are excluded.
- **When to use**: After formatting and before committing or opening a PR.

## Type Checking – Pyright

- **Purpose**: Enforce strict typing (`typeCheckingMode = "strict"`) for the `quicken_helper` package.
- **Primary command**: `poetry run pyright`
  - Configuration: `[tool.pyright]` in `pyproject.toml`. The package and `tests/` are both checked; the harness trees (`.claude`, `.agents`, `.codex`), `artifacts`, `.dev`, and `node_modules` are excluded.
- **When to use**: Before any non-trivial change is merged. Avoid adding new Pyright errors.

## Testing – Pytest

- **Purpose**: Run the automated test suite to validate behavior.
- **Primary command**: `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest`
  - The launcher runs `poetry run pytest -n auto` (parallel workers through `pytest-xdist`) with the `integration` and `golden` lanes excluded, under a machine-wide test-suite lock.
  - Test configuration: the pytest options table in `pyproject.toml` (`testpaths`, `markers`, `addopts`). Test policy: [general-unit-test.md](../.claude/rules/general-unit-test.md) and [python.md](../.claude/rules/python.md).
  - A plain `poetry run pytest` still works for a quick serial run, for example from the VS Code Test Explorer.
- **When to use**: Before pushing changes, and after any change to production code or tests.

## Coverage – Coverage.py

- **Purpose**: Measure and report how much of the codebase is exercised by tests.
- **Primary command**: `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov --cov-branch --cov-report=term-missing`
  - Reports: `artifacts/python/lcov.info` and `artifacts/python/coverage.json` (set by the pytest `addopts` setting in `pyproject.toml`); CI also writes `coverage.xml`.
  - Measurement source and branch mode come from `[tool.coverage.run]` in `pyproject.toml`; every module under `quicken_helper/` and `scripts/` is measured.
  - Thresholds: stated in `## Coverage Thresholds` of [CLAUDE.md](../CLAUDE.md) and enforced in CI by the step `Enforce Python coverage thresholds`.
  - HTML report (optional): `poetry run coverage html` after a coverage run (open `htmlcov/index.html`).
- **When to use**: When validating how well new or refactored code is covered by tests.

## TypeScript Toolchain

The desktop front end under `desktop/` and its tests under `tests/desktop/` use one root npm package (`package.json`, `package-lock.json`; Node 22 per `.nvmrc`). Install the dependencies once with `npm ci`.

- **Scripts** (run with `npm run <script>`):
  - `format` / `format:check` – Prettier over `desktop`, `tests/desktop`, and the root TypeScript, JavaScript, and JSON configuration files.
  - `lint` – ESLint with `eslint.config.mjs` (typescript-eslint strict and stylistic type-checked rules, the `promise`, `security`, `import`, `react`, and `react-hooks` plugins, and the `no-restricted-syntax` ban on `Date.now`, `Math.random`, `setTimeout`, and `setInterval`).
  - `typecheck` – `tsc --noEmit` with `tsconfig.json`.
  - `lint:arch` – dependency-cruiser with `.dependency-cruiser.cjs` over `desktop`; the layer rules follow epic decision D6.
  - `arch:violation-fixture` – cruises the committed fixture under `tests/desktop/architecture/fixtures/boundary-violation`, which must be rejected by `renderer-no-node-builtins`.
  - `test:unit` / `test:unit:coverage` – Jest through `run-jest.cjs`; CI runs these scripts.
  - `build:renderer` – Vite build of `desktop/renderer` into `dist/renderer` (ignored by git).
- **Local tests**: run Jest through the launcher, `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest`; append `--coverage` for a coverage run. The test-execution hook denies a direct `node run-jest.cjs` or `npm test` locally.
- **Coverage**: Jest writes `artifacts/typescript/coverage` (`coverage-summary.json`, `lcov.info`). `jest.config.cjs` reads the line and branch thresholds from `## Coverage Thresholds` of [CLAUDE.md](../CLAUDE.md) and applies them to each file under `desktop/`; every file under `desktop/` is measured.
- **Line endings**: `.gitattributes` checks out the TypeScript, JavaScript, and JSON files of the workspace with LF line endings, so `prettier --check` gives the same result on Windows and in CI. Python files are not affected.

## Pre-commit Hooks

- **Purpose**: Automatically run checks on changed files before every commit.
- **Configuration**: `.pre-commit-config.yaml` (Black, Ruff, Pyright, custom grep hooks, and the `privacy-scan` hook).
- **Setup (once per machine)**: `poetry run pre-commit install`
- **Manual run** (optional): `poetry run pre-commit run --all-files`
- **Behavior**:
  - Reject commits that contain `DELETE_ME` or `REMOVE_BEFORE_MERGE` markers in Python code.
  - Format, lint, and type-check Python files according to project configuration.
  - Run the privacy scanner on the staged changes (`privacy-scan`, `--mode staged`); the hook is active after `poetry run pre-commit install`.

## Privacy Scan

The privacy scanner `scripts/privacy/check_private_data.py` uses the Python standard library only. It reports personal and financial data before it reaches the public repository, and it never prints a matched value: each finding line shows the path, line, column, rule, and the length of the masked value.

| Rule | Name | Reports |
|---|---|---|
| `PRV001` | `user-profile-path` | Absolute user-profile paths with a user name (Windows, MSYS, WSL, macOS, Linux forms). |
| `PRV002` | `email-address` | E-mail addresses outside the allow-list (documentation domains, GitHub noreply, the vendor address of `package-lock.json`). |
| `PRV003` | `card-number` | Luhn-valid 13 to 19 digit numbers with a card prefix. |
| `PRV004` | `routing-number` | 9-digit numbers with an assigned prefix and a valid ABA checksum. |
| `PRV005` | `ssn-form` | Assignable `ddd-dd-dddd` forms. |
| `PRV006` | `session-link` | Session links that carry an identifier. |
| `PRV007` | `secret` | Token prefixes, access-key IDs, API keys, and private-key headers. |
| `PRV008` | `forbidden-generated-file` | Tracked coverage data, logs, env files, local settings, and databases. |
| `PRV009` | `financial-data-file` | Tracked QIF, QFX, OFX, QDX, QBO, CSV, and Excel files outside `tests/fixtures/synthetic/`. |
| `PRV010` | `author-line` | `- Author:` lines under `.dev/` whose value is not `repository owner`. |
| `PRV011` | `owner-pattern` | Owner-specific literals (case-insensitive); the public handle is allowed as a whole token. |
| `PRV012` | `commit-identity` | Commit author or committer e-mails that are not GitHub noreply addresses. |

- **Modes**:
  - `--mode staged` scans the added lines and paths of the staged diff (the pre-commit hook).
  - `--mode range --base <base> --head <head>` scans the added lines and paths of `<base>...<head>`, and the messages and identities of the commits in `<base>..<head>` (CI on pull requests).
  - `--mode tree` scans every tracked file as stored in the index (CI on every event).
- **Exit codes**: `0` no unbaselined finding and no stale baseline entry; `1` at least one unbaselined finding or stale entry; `2` usage or environment error (unknown mode, missing `--base` or `--head`, git missing or failing, an unreadable or invalid baseline).
- **Owner patterns**: one literal per line; blank lines and `#` lines are ignored. The environment variable `PRIVACY_DENY_PATTERNS` is read first; the local file `.privacy-deny-patterns` at the repository root is read only when the variable yields no pattern. The local file is ignored by `.gitignore` and is never committed. The summary reports only the number of patterns and their source.
- **Secret setup**: the owner creates the repository secret with `gh secret set PRIVACY_DENY_PATTERNS`, entering the value at the prompt or redirecting it from the local file (`gh secret set PRIVACY_DENY_PATTERNS < .privacy-deny-patterns`), so that no value appears in a command line or log.
- **Absent secret**: when the secret is not available (including fork and Dependabot pull requests), the scan runs the generic rules, prints `owner patterns: not supplied; generic rules only` (also on stderr as a warning), and does not fail for that reason.
- **Baseline**: `config/privacy-baseline.json` lists accepted findings in files maintained by the harness push-down. An entry names `path`, `line`, `rule`, the SHA-256 of the whole line, and the action `fix in the source repository of the push-down`; it holds no matched value. Entry paths must be keys of `.push-down-manifest.json`, matching uses the path, rule, and line hash (the line number is informative), in tree mode an entry that matches no finding is stale and fails the scan (staged and range modes see changed lines only and do not report stale entries), a `PRV011` entry is accepted only for a push-down manifest path and is judged for staleness only when owner patterns are loaded, and `PRV012` findings are never baselined.
- **Push-down records**: a new push-down record under `artifacts/claude-customizations/` is committed only after its `destination_root` and `repo_root` values are replaced with placeholders such as `<destination-root>` and `<extension-resources-root>`.
- **Local run**: `poetry run python -m scripts.privacy.check_private_data --mode tree`.

## Postgres Container

SQLite in the per-user data directory is the default storage engine. A dedicated local Postgres 16 container is available as an alternative.

- **Prerequisite**: Docker with the Compose plugin, and a running Docker engine.
- **Start**: `poetry run python -m quicken_helper.storage.postgres_container up` starts the Compose project `quicken-helper-postgres` from `deploy/postgres/compose.yaml`: container `quicken-helper-postgres`, named volume `quicken-helper-pgdata`, image `postgres:16`, bound to `127.0.0.1:55432` only. It then writes the connection settings and `storage.engine = "postgres"` to the settings file.
- **Status**: `poetry run python -m quicken_helper.storage.postgres_container status` reports whether the container is running, stopped, or absent.
- **Password**: on first start, when neither a vaulted password nor the volume exists, the helper generates a random password and stores it in the Windows credential vault. The password is passed to Compose only in the child-process environment; it never appears in a command line, a file, a log record, or the settings file. When the volume exists but the vault entry does not, the helper stops with remediation text instead of creating a new password.
- **Engine selection**: `storage.engine` selects `"sqlite"` or `"postgres"`. When Postgres is configured but not reachable, storage reports `unavailable`; the application does not fall back to SQLite and does not prompt.
- **Identity**: the storage identity row is saved to `storage.database_id`. When a different or empty database is detected, storage reports `identity_mismatch`. To accept the new database, set `storage.database_id` to `null` (for example through the `settings.update` sidecar method); the next probe adopts the database identity.
- **Errors**: a missing Docker executable, an unavailable engine, a container named `quicken-helper-postgres` that belongs to another Compose project, a missing vaulted password, and a Compose failure each exit with code 1 and a message that ends with a `Remediation:` clause. The helper never reuses or alters a container of another Compose project.
- **Out of scope**: password rotation (`POSTGRES_PASSWORD` applies only when the volume is first initialized) and running the helper from the packaged desktop build.

Commands use placeholders only; no example in this section holds a real password or host name.

## Continuous Integration and Dependabot

### CI jobs

The workflow `CI` (`.github/workflows/ci.yml`) runs on pushes to `main`, on pull requests into `main` and `epic/**`, and on manual dispatch. It produces nine checks:

| Check | Runner | Purpose |
|---|---|---|
| `Workflow lint` | Linux | Runs actionlint on every workflow, requires every action reference to be pinned to a full commit SHA with a version comment, and validates `.github/dependabot.yml` against the Dependabot schema. |
| `quality-checks7 / Python 3.13 static` | Linux | Runs `poetry check --lock`, Black (check only), Ruff (`--no-fix`), and Pyright. |
| `quality-checks7 / Code Quality & Tests (3.13)` | Windows | Runs pytest with coverage and the step `Enforce Python coverage thresholds`, which reads the thresholds from `## Coverage Thresholds` of [CLAUDE.md](../CLAUDE.md). |
| `desktop / TypeScript toolchain` | Windows | Job `typescript-checks`: runs `npm ci`, Prettier (`format:check`), ESLint (`lint`), `tsc` (`typecheck`), dependency-cruiser (`lint:arch`), a step that requires the boundary-violation fixture to be rejected by `renderer-no-node-builtins`, Jest with coverage (`test:unit:coverage`, thresholds from [CLAUDE.md](../CLAUDE.md)), and the renderer build (`build:renderer`), then uploads `artifacts/typescript/coverage`. |
| `Desktop packaging smoke` | Windows | Job `desktop-package-smoke`: installs the `main` and `packaging` Poetry groups and the npm dependencies, runs `npm run package`, sends a `system.handshake` and a `system.shutdown` request to the frozen sidecar and requires `protocol_version` `1.0` and exit code 0, and requires `win-unpacked/resources/sidecar/quicken-helper-sidecar.exe` in the unpacked build. |
| `Privacy scan` | Linux | Job `privacy-scan`: runs the standard-library privacy scanner in range mode over the pull request's own commits on pull requests and in tree mode on every event, with owner patterns from the secret `PRIVACY_DENY_PATTERNS` and the baseline `config/privacy-baseline.json`. |
| `Postgres integration (Linux)` | Linux | Job `postgres-integration`: starts a `postgres:16` service container with trust authentication, installs the `dev` Poetry group, and runs `pytest -m integration` over `tests/storage` with a password-free `QUICKEN_HELPER_TEST_POSTGRES_URL`; it measures no coverage. |
| `CI full run` | Linux | Runs after the seven jobs above, including `typescript-checks` and `desktop-package-smoke`, succeed and marks the run as complete. |
| `CI Required Gate` | Linux | Always runs and fails unless every other job succeeded. |

A superseded pull-request run is cancelled. Push and dispatch runs are not cancelled while in progress; a pending run is replaced by a newer run in the same group. Every job has a timeout. The workflow `Dev Container CI` (`.github/workflows/devcontainer-ci.yml`) builds and starts the dev container when `.devcontainer/` changes, or on manual dispatch, and checks the Poetry installation inside it.

### Dependabot

- **Mechanism**: `.github/dependabot.yml` defines one multi-ecosystem group, `all-dependencies`, that covers five ecosystems: `pip` (Poetry), `github-actions`, `pre-commit`, `devcontainers`, and `npm`. The `npm` entry has two `ignore` entries for `version-update:semver-major` updates, of `typescript` and of `eslint`, because TypeScript 7 and ESLint 10 break the peer ranges of ts-jest, typescript-eslint, and the ESLint plugins; minor and patch updates still arrive. Dependabot checks the manifests on `main` on a weekly schedule (Monday 07:00 `Etc/UTC`) and opens one pull request into `main` with every version update it finds, labelled `dependencies`, with the commit-message prefix `chore(deps)`.
- **Activation**: GitHub reads `dependabot.yml` only from the default branch. The default branch of this repository is `master`, so the configuration stays inactive until the repository owner either changes the default branch to `main` or merges `.github/dependabot.yml` into `master`. After activation, later edits to the file must also reach the default branch.
- **Limits**:
  - Grouping: Dependabot opens one pull request per scheduled run of the group, with all updates found, and later runs update or replace the open group pull request.
  - Security updates are not covered: Dependabot security updates are separate from this group and always target the default branch.
  - Coupled failure: one breaking update fails CI for the whole grouped pull request. Push a fix commit to the Dependabot branch, or add an `ignore` entry for that dependency and version.
  - Feature versions only: the `devcontainers` entry updates the dev container Feature versions, not the base image tag.
  - Whether Dependabot updates `poetry.lock` and the Poetry `dev` and `lint` groups together with `pyproject.toml` is not yet confirmed; the first grouped pull request shows it.

### Local validation

Run these from the repository root before pushing a workflow or Dependabot change:

- Workflow lint: `actionlint` (install shellcheck as well to get the shell checks that CI applies to `run:` blocks).
- Dependabot schema: `uvx --from check-jsonschema==0.40.0 check-jsonschema --builtin-schema vendor.dependabot .github/dependabot.yml`
- Lock consistency: `poetry check --lock`
- npm lockfile and TypeScript stages: `npm ci`, then `npm run format:check`, `npm run lint`, `npm run typecheck`, `npm run lint:arch`, `npm run arch:violation-fixture` (expected to exit non-zero and name `renderer-no-node-builtins`), and `npm run build:renderer`.

The workflows themselves run only on GitHub; the pull-request CI run is the first full run of a workflow change.

## VS Code Tasks

If you use VS Code, `.vscode/tasks.json` defines one-click tasks that wrap the commands above:

- `Black: format` – runs `poetry run black .`
- `Ruff: lint` – runs `poetry run ruff check`
- `Pyright: type-check` – runs `poetry run pyright`
- `Pyright: log output` – runs Pyright and writes a detailed log to `pyright.log`
- `Pytest: run tests` – runs `poetry run pytest`
- `Coverage: html report` – runs tests with coverage and generates an HTML report
- `Coverage: Codecov upload` – prepares coverage XML and calls `codecov` (requires `CODECOV_TOKEN`)

You can invoke these via **Terminal → Run Task…** (or the Command Palette: “Tasks: Run Task”).

## Profiling – VizTracer

- **Purpose**: Profile and visualize performance hotspots in the codebase.
- **Usage examples**:
  - Profile a specific test module:  
    `poetry run viztracer -m pytest tests/path/to/test_module.py`
  - Profile a script or entry point:  
    `poetry run viztracer -m quicken_helper.sidecar` (traces `python -m quicken_helper.sidecar`; send requests on standard input and `system.shutdown` to end the trace)
- **Output**: VizTracer produces a trace file that you can open in a browser to inspect timelines and call stacks.

## Recommended Local Workflow

For each change, aim to follow this sequence:

1. Format: `poetry run black .`
2. Lint: `poetry run ruff check --no-fix`
3. Type-check: `poetry run pyright`
4. Test: `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest`
5. Coverage for larger changes: add `--cov --cov-branch --cov-report=term-missing` to the launcher command; profiling as needed

Restart from step 1 when a step fails or rewrites a file.

For a change under `desktop/` or `tests/desktop/`, follow the same sequence with the npm commands:

1. Format: `npm run format`
2. Lint: `npm run lint`
3. Type-check: `npm run typecheck`
4. Architecture boundaries: `npm run lint:arch`
5. Test with coverage: `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest --coverage`
6. Build: `npm run build:renderer`

This keeps the codebase consistent, typed, and well-tested as it evolves.

