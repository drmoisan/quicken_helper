# Workflow Content Check (issue #24)

Timestamp: 2026-12-02T14-40
Command: sh SCRATCH/issue-24-pyrun.sh issue-24-check-workflows.py (env -u VIRTUAL_ENV poetry run python SCRATCH/issue-24-check-workflows.py from the repository root); sh SCRATCH/issue-24-grep-checks.sh
EXIT_CODE: 0
Output Summary:
- Python helper: `SUMMARY 110 PASS, 0 FAIL`, exit 0. PyYAML from `poetry.lock`; the helper reads both the `on` key and boolean `True`.
- Grep script: every command printed 0 matches; `GREP-CHECKS EXIT_CODE 0`.
- First helper run: 2 FAIL lines caused by a helper defect (the SHA-table scan treated the two `grep` pattern lines of the step `Require commit-SHA pinned actions` as `uses:` keys). The helper was corrected to select YAML `uses:` key lines with the same anchor as the CI step; no tracked file changed. The second run is recorded here.

## Elements by plan bullet (PASS lines)

- AC-1: name CI; the three job names; step `Enforce Python coverage thresholds` in the job `quality-checks7 / Code Quality & Tests (3.13)`; `pull_request` branches `main`, `epic/**`; `workflow_dispatch`.
- AC-2: jobs `Workflow lint` and `quality-checks7 / Python 3.13 static`; no job-level `uses:` in either workflow; quality job on `windows-latest`.
- AC-6: both files `permissions: contents: read`, no `write`, every checkout `persist-credentials: false`.
- AC-7: both files concurrency group contains `${{ github.event_name }}`; `cancel-in-progress` equals `${{ github.event_name == 'pull_request' }}`.
- AC-8: timeouts 10, 15, 20, 5, 5, and 30 (`Dev container build`); every job sets `timeout-minutes`.
- AC-9: the static job has a step running `poetry check --lock`.
- AC-10: gate `if: always()`; `needs` equals every other job id; `toJSON(needs)` in the step env.
- AC-13: the run block reads `CLAUDE.md`, holds the line and branch regular expressions, and exits 1 with a message when a line is missing.
- AC-18: only `all-dependencies`; weekly; `target-branch: main`; label `dependencies`; every update has the group and `patterns: ["*"]`; no update sets `target-branch`, `commit-message`, `milestone`, `pull-request-branch-name`, or `groups`.
- AC-19: manifests exist at `directory: "/"`: `pyproject.toml`, `.github/workflows/`, `.pre-commit-config.yaml`, `.devcontainer/devcontainer.json`.
- AC-21: `@devcontainers/cli@0.91.0`; `devcontainer up --workspace-folder .`; branches `main`, `epic/**`; paths `.devcontainer/**`; `workflow_dispatch`; no `pytest`.
- SHA table: 9 `uses:` lines (8 in `ci.yml`, 1 in `devcontainer-ci.yml`), each equal to the research Q2 table SHA and version comment (checkout v7.0.1, setup-python v7.1.0, cache v6.1.0, upload-artifact v7.0.2).
- Triggers: `push` branches exactly `[main]`; no `schedule` key.
- Workflow `env` equals the four spec values; `defaults.run.shell` is `bash`; concurrency group equals the spec string in both files.
- Runners: `workflow-lint`, `static-checks`, `full-run-marker`, `ci-required-gate` on `ubuntu-latest`.
- `Workflow lint` steps: install step with `ACTIONLINT_VERSION` `"1.7.12"`, `go install`, `actionlint@v`; an actionlint invocation; pin step with `@[0-9a-f]{40}` and `exit 1`; `Validate dependabot.yml` with `check-jsonschema==0.40.0`, `vendor.dependabot`, `.github/dependabot.yml`.
- `static-checks` step order after checkout: setup (`id: setup-python`, 3.13), `POETRY_VERSION`, cache, `poetry install --with dev,lint`, `poetry check --lock`, `black --check .`, `ruff check --no-fix`, `pyright`.
- `quality-checks`: setup; `poetry install --with dev` without `lint`; `mkdir -p artifacts/python logs`; the unchanged pytest command tokens; threshold step after pytest, printing `from CLAUDE.md`, `else 100.0` twice, `sys.exit(1)` at least twice; `python-coverage` upload with the three paths.
- Cache steps in both Python jobs: `path: .venv`; key with `runner.os`, `steps.setup-python.outputs.python-version`, `hashFiles('poetry.lock')`.
- `full-run-marker` `needs` exactly `[workflow-lint, static-checks, quality-checks]`.
- Gate step: env keys exactly `NEEDS_JSON`; run contains `NEEDS_JSON`, `.value.result`, `!= "success"`, `exit 1`.
- `dependabot.yml`: version 2; Monday, `"07:00"`, `Etc/UTC`; prefix `chore(deps)`; every directory `/`; ecosystems exactly `pip`, `github-actions`, `pre-commit`, `devcontainers`.
- `devcontainer-ci.yml`: name `Dev Container CI`; job `build` on `ubuntu-latest`; the exec verification step follows the `devcontainer up` step.

## Grep commands (each printed nothing)

- AC-4: `grep -nE 'uses:[[:space:]]*[^.[:space:]][^@]*@v[0-9]' .github/workflows/*.yml` — 0 matches
- AC-10: `grep -n 'skipped' .github/workflows/ci.yml` — 0 matches
- AC-11: `grep -nE 'dependency-review|Dependency review' .github/workflows/*.yml` — 0 matches
- AC-12: `grep -n 'schedule:' .github/workflows/*.yml` — 0 matches
- AC-14: `grep -nE 'LINE_THRESHOLD|BRANCH_THRESHOLD|--min-line|--min-branch' .github/workflows/ci.yml` — 0 matches
- AC-14: `grep -nE '\b(64|44)(\.0)?%?\b' .github/workflows/ci.yml` — 0 matches

Plan task: [P1-T5]
