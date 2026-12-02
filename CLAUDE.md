@AGENTS.md

# CLAUDE.md

Claude-specific standing instructions for this repository. `AGENTS.md`, imported above, holds the guidance shared by every agent.

## Coverage Thresholds

These thresholds govern every Python coverage gate in this repository, including the CI step `Enforce Python coverage thresholds`.

- Line coverage >= 64% (interim threshold; measured Phase 0 baseline, `.dev/active/0022-harness-baseline-integration/evidence/baseline/pytest-coverage-baseline.2026-12-02T13-20.md`)
- Branch coverage >= 44% (interim threshold; measured Phase 0 baseline, `.dev/active/0022-harness-baseline-integration/evidence/baseline/pytest-coverage-baseline.2026-12-02T13-20.md`)

Both figures are interim. The planned increase to the harness defaults is tracked in `.dev/potential/2026-12-02-coverage-threshold-increase.md`. Thresholds are never met by excluding production files from measurement, and changed lines must not lose coverage.

## Compliance Reading Order

Read these files in order before changing code or tests:

1. `CLAUDE.md`
2. `.claude/rules/general-code-change.md`
3. `.claude/rules/general-unit-test.md`
4. `.claude/rules/python.md`
5. `.claude/rules/python-suppressions.md`
6. `.claude/rules/powershell.md`
7. `.claude/rules/tonality.md`

When TypeScript files are added to the repository, `.claude/rules/typescript.md` and `.claude/rules/typescript-suppressions.md` also apply. No TypeScript source file exists at present.

## Architecture

The application package is `quicken_helper/`:

- `controllers` — application workflows: loading, matching, and comparison sessions.
- `data_model` — the domain model, in four subpackages:
  - `interfaces` — protocols and enumerations.
  - `q_wrapper` — the Quicken (QIF) domain objects.
  - `qif_parsers_emitters` — QIF parsing and emitting.
  - `excel` — the Excel-side domain objects.
- `gui_viewers` — the Tk user interface.
- `legacy` — earlier conversion utilities that are still in use.
- `utilities` — conversion, I/O, and logging helpers.

Tests are mirrored under `tests/` with the same package structure.

## Toolchain

Run the toolchain in this order and restart from the first step when any step fails or rewrites a file:

1. Format: `poetry run black --check .` (use `poetry run black .` to apply formatting).
2. Lint: `poetry run ruff check --no-fix` (the configured `fix = true` applies to local `ruff check` runs without `--no-fix`).
3. Type check: `poetry run pyright` (strict mode; 0 errors required).
4. Test: `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest`, which runs `poetry run pytest -n auto` with the integration and golden lanes excluded. Add `--cov --cov-branch --cov-report=term-missing` for a coverage run.

Coverage runs write `artifacts/python/lcov.info` and `artifacts/python/coverage.json`; CI also writes `coverage.xml`.

Runtime precondition: a fresh clone needs the `logs/` directory at the repository root before tests or the application run, because the logging configuration opens `logs/app.log` at import time. Create it with `mkdir -p logs`. The directory is ignored by `.gitignore`.

In an agent worktree, run Poetry commands as `env -u VIRTUAL_ENV poetry ...`, as the execution-environment skill states.

## Trunk and CI

- `main` is the trunk. Pull requests target `main`.
- Workflow `CI` (`.github/workflows/ci.yml`) produces the checks `Workflow lint`, `quality-checks7 / Python 3.13 static`, `quality-checks7 / Code Quality & Tests (3.13)`, `CI full run`, and `CI Required Gate`.
  - `Workflow lint` runs actionlint, the commit-SHA pin check for every action reference, and the schema check of `.github/dependabot.yml`.
  - `quality-checks7 / Python 3.13 static` runs on a Linux runner: `poetry check --lock`, Black, Ruff, and Pyright.
  - `quality-checks7 / Code Quality & Tests (3.13)` runs on a Windows runner, because the application targets Windows: pytest with coverage and the coverage threshold step. Pyright is pinned to the Windows platform in `pyproject.toml` so that the Linux static job reports the same results.
  - `CI full run` requires the three jobs above; `CI Required Gate` fails unless every other job succeeds.
- The test job contains the step `Enforce Python coverage thresholds`. The step reads `## Coverage Thresholds` of this file and requires the exact forms `- Line coverage >= NN%` and `- Branch coverage >= NN%` at the start of a line; a missing line, or a total of `artifacts/python/coverage.json` below its threshold, fails the step. The workflow holds no other copy of the thresholds.
- `.github/dependabot.yml` groups every ecosystem in one weekly pull request into `main`. It takes effect only when the file is on the default branch; `docs/developer-tooling.md` describes the activation step and the limits.

## Repository Hygiene

- `artifacts/` is untracked, except `artifacts/claude-customizations/`, which holds the push-down records.
- Paths listed in `.push-down-manifest.json` (including `AGENTS.md`) are maintained by the harness push-down and are not edited by hand.
- Generated outputs (`.coverage`, `coverage.xml`, `htmlcov/`, `.pytest_cache/`, and the Pyright logs) are ignored and are not committed.
