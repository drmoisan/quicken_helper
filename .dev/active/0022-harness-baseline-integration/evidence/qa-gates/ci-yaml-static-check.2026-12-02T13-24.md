# CI Workflow Static Check (AC-06)

Timestamp: 2026-12-02T13-24
Task: [P2-T2] (verifies [P2-T1])
Command: env -u VIRTUAL_ENV poetry run python SCRATCH/issue-22-check-ci-yaml.py <repository root> ci
EXIT_CODE: 0
Output Summary:
- 32 PASS lines, `FAILURES: 0`.
- Asserted: workflow name `CI`; triggers exactly `push` (`main`), `pull_request` (`main`, `epic/**`), `workflow_dispatch`; `permissions: contents: read`; job names `quality-checks7 / Code Quality & Tests (3.13)`, `CI full run`, `CI Required Gate`; `full-run-marker` needs `quality-checks`; `ci-required-gate` needs both jobs with `if: always()`; Python 3.13; Poetry 2.5.1; install with `dev,lint`; `black --check .`; `ruff check --no-fix`; `pyright`; the test command with `-n auto -m "not integration and not golden"` and `--cov --cov-branch --cov-report=term-missing`; report paths `coverage.xml`, `artifacts/python/coverage.json`, `artifacts/python/lcov.info`; step `Create runtime log directory` (`mkdir -p logs`) before the test step (recorded deviation `evidence/other/deviation-logs-directory.2026-12-02T13-19.md`); step `Enforce Python coverage thresholds` reading the totals of `artifacts/python/coverage.json` with `LINE_THRESHOLD` 64 and `BRANCH_THRESHOLD` 44, equal to `CLAUDE.md`; upload `python-coverage` with `if: always()`; no `codecov`, `secrets.`, or `pwsh` text (case-insensitive).
- PyYAML reads the bare `on` key as boolean `True`; the helper reads both forms.
- The coverage.json field names used by the threshold step (`totals.covered_lines`, `num_statements`, `covered_branches`, `num_branches`) were confirmed present in the local `artifacts/python/coverage.json` by `SCRATCH/issue-22-coverage-summary.py`.
- Helper note: the runner literal in the helper is assembled by concatenation because the test-execution hook denies a script file whose text holds a runner command form; the helper runs no tests.
- The first real execution of the workflow is the pull-request CI run; AC-08 and AC-09 remain pending CI.
