# CI Upgrade and Dependabot (Issue #24) — Research

- Issue: #24
- Feature folder: `.dev/active/0024-ci-upgrade-and-dependabot`
- Scope: verified facts for the spec author and planner. Items that need `git`, `gh`, or a shell on this host are marked "orchestrator to confirm".
- Timestamp source: the researcher has no shell; the filename stamp is taken from the UTC signing time of a GitHub release-asset redirect observed during this research (about 2026-12-02T13:58Z) plus elapsed fetches. It is not an evidence artifact.

## Summary of Recommendations

1. Upgrade `.github/workflows/ci.yml` to five jobs plus the gate: `Workflow lint` (actionlint, SHA-pin check, `dependabot.yml` schema check; Linux), `quality-checks7 / Python 3.13 static` (Poetry lock check, Black, Ruff, Pyright; Linux), `quality-checks7 / Code Quality & Tests (3.13)` (pytest with coverage and the step `Enforce Python coverage thresholds`, which now reads the thresholds from `CLAUDE.md`; Windows), `Dependency review` (pull requests only), `CI full run`, and `CI Required Gate`. Pin every action to a verified commit SHA with a version comment, add workflow-level `concurrency` that cancels superseded pull-request runs only, and set `timeout-minutes` on every job.
2. Add `.github/dependabot.yml` with one multi-ecosystem group (`pip`, `github-actions`, `pre-commit`, `devcontainers`) and `target-branch: main` at group level. Multi-ecosystem groups are generally available and produce one pull request per group by configuration alone, so no combining workflow is needed.
3. Dependabot cannot activate from `main` alone: GitHub reads `dependabot.yml` only from the default branch (`master`). The owner must either change the default branch to `main` or merge the same file into `master`. The feature delivers and validates the configuration; activation and the first grouped pull request are an owner follow-up (`## Automation Feasibility`).
4. Do not add a combining workflow, a `schedule` trigger, or a change-scope job: scheduled and `workflow_dispatch` workflows run only when the file is on the default branch, and a combining workflow would also need two owner settings and a token.
5. Fix `.github/workflows/devcontainer-ci.yml` in the same change (pins, permissions, timeout, `devcontainer up` in place of `build` plus `exec`, no Linux test run), because a grouped Dependabot pull request that touches `.devcontainer/` triggers it and any failing check blocks S9.
6. Correct the stale `pythonPlatform` comment in `pyproject.toml`, and update `## Trunk and CI` in `CLAUDE.md` and `docs/developer-tooling.md` to describe the new jobs, the threshold source, and the Dependabot mechanism and its limits.

## Q1. Reference CI: `drmoisan/drm-copilot`

Source: GitHub directory listing and raw files of `drmoisan/drm-copilot` on `main`, fetched 2026-12-02. The fetch tool would not reproduce long files verbatim; the facts below come from targeted questions with quoted fragments.

Workflow files (20): `README.md`, `_build-check.yml`, `_docs-validation.yml`, `_drm-copilot-extension-tests.yml`, `_harness-self-test.yml`, `_npm-audit-gate.yml`, `_poshqc.yml`, `_quality-checks.yml`, `_root-typescript-tests.yml`, `_security-scan.yml`, `_shell-coverage.yml`, `ci.yml`, `harness-dotnet.yml`, `harness-powershell.yml`, `harness-python.yml`, `harness-typescript.yml`, `npm-audit-gate.yml`, `publish-extension.yml`, `publish-mcp-npm.yml`, `verify-published-releases.yml`. `.github/actionlint.yaml` does not exist (HTTP 404).

| Pattern | What drm-copilot does (verified) | Applies here? |
|---|---|---|
| Action pinning | Major tags only, no SHA, no comment: `actions/checkout@v7`, `actions/setup-python@v7`, `actions/cache@v6`, `actions/upload-artifact@v7`, `actions/download-artifact@v8`, `snok/install-poetry@v1`, `codecov/codecov-action@v7`. | The owner's requirement (SHA pins) goes beyond the reference. Adopt SHA pins at the same major versions (Q2). |
| Concurrency | None in `ci.yml`, `_quality-checks.yml`, `harness-python.yml`, `npm-audit-gate.yml`. | Not a reference pattern; owner-requested. Adopt for pull requests only (Q2). |
| Permissions | No top-level block in `ci.yml`; job-level `contents: read` (plus `actions: read` on `changes`); `harness-python.yml` has workflow-level `contents: read`; `_security-scan.yml` has none. | Keep this repository's workflow-level `contents: read` and add job-level blocks only where a job needs more (none does). |
| Change detection | Job `changes` (`Change scope`) runs `scripts/ci/Invoke-CiChangeScope.ps1`; callers receive `run-heavy`; decision step `continue-on-error: true`; callers compare `!= 'false'`. | Not now: it needs a PowerShell script, an allowlist file, and gate logic for skipped jobs; the concurrent-review join already accepts a `CI full run` on a feature-folder-only ancestor. Revisit when the Node leg makes runs long. |
| Job structure and naming | `ci.yml` calls reusable `_*.yml` workflows; check names are `<caller job id> / <callee job name>`. The 3.13 leg is split into `quality-checks7 / Python 3.13 static`, two coverage shards, and `quality-checks7 / Code Quality & Tests (3.13)` (combine job that keeps the required name). | The static/test split applies. Reusable workflows do not: here the names are top-level job `name:` values, and moving a job into a reusable workflow would change the check name to `<caller id> / <name>`. Keep top-level jobs and literal names. |
| Caching | `actions/cache` on `.venv`, key `venv-${{ runner.os }}-<python>-${{ hashFiles('**/poetry.lock') }}`; install runs only on cache miss. | Applies; key should include the resolved Python patch version (Q2). |
| Lock check | Step `Verify poetry.lock is in sync`: `poetry check --lock` then `git diff --exit-code poetry.lock`. | Applies; cheap and relevant to Dependabot lock updates. |
| Timeouts | None in any inspected file. | Not a reference pattern; owner-requested. Adopt. |
| Workflow lint | None in CI (no actionlint step, no config file). actionlint 1.7.12 is pinned only in the drm-copilot devcontainer toolchain (execution-environment brief). | Owner-requested. Adopt as a CI job (Q2). |
| Coverage enforcement | `poetry run python -m scripts.dev_tools.check_python_coverage_thresholds --report artifacts/python/coverage.json --min-line 85 --min-branch 75` (hard-coded); `harness-python.yml` takes `line_threshold`/`branch_threshold` inputs with defaults 85/75. Neither reads `CLAUDE.md`. | The single-source requirement is new; implement inline (Q2). No `scripts/` tree exists here. |
| Artifact upload | Coverage artifacts uploaded; Codecov upload with `fail_ci_if_error: false`. | Keep the artifact upload; no Codecov (needs a token; no gate reads it). |
| Required gate | `ci-required-gate`, `if: always()`, `needs` every job, `NEEDS_JSON: ${{ toJSON(needs) }}` passed to `scripts/ci/Invoke-CiRequiredGate.ps1` (`pwsh`). | Applies; implement with `jq` inline (no `scripts/` tree). |
| Scheduled runs | `npm-audit-gate.yml` (`cron: "0 7 * * 1"`), `_harness-self-test.yml` (`cron: "17 5 * * 1"`). | Not applicable while `master` is the default branch: schedules run only from the default branch (Q3). |
| Security scan | `_security-scan.yml`: `safety check` with `continue-on-error: true`; no `dependency-review-action`. | Not adopted (non-failing check gives no signal). Dependency review is cheaper and authoritative for a public repository (Q5). |
| Dependabot | `version: 2`; one `updates` entry per ecosystem/directory (three `npm`, one `github-actions`), each with a single-ecosystem `groups` entry `patterns: ["*"]`, weekly Monday 07:00 `Etc/UTC`, `open-pull-requests-limit: 5`, label `dependencies`; no `multi-ecosystem-groups`, no `target-branch`. | Schedule and labels apply. Its one-PR-per-ecosystem shape does not meet "one pull request"; use a multi-ecosystem group (Q3). |
| Triggers | `push` `[main, development]`; `pull_request` `[main, development, "epic/**"]`; `workflow_dispatch`; `merge_group`. | Keep this repository's set; no merge queue or `development` branch here. |

## Q2. Upgraded `ci.yml`

### Fixed constraints (verified)

- Workflow `name: CI`; check names `quality-checks7 / Code Quality & Tests (3.13)`, `CI full run`, `CI Required Gate`; step `Enforce Python coverage thresholds`; `pull_request` branches `main` and `epic/**`; `workflow_dispatch` (`CLAUDE.md` `## Trunk and CI`; research of issue #22 Q1; `.claude/rules/ci-workflows.md`).
- The feature-review agent and workflow read the CI result of the step `Enforce Python coverage thresholds` (`.claude/agents/feature-review.md`, `.claude/skills/feature-review-workflow/SKILL.md`). No hook or skill reads `LINE_THRESHOLD`.
- S9 treats any failing or pending check on the head as not green. A job skipped by `if:` reports success; a workflow that does not run reports nothing (brief `## CI Shape and Required Checks`, skipped-check semantics).
- Last green run (run 46894957101, head `ea25f84`): line 64.29% against 64%, branch 44.13% against 44% (`.dev/active/0022-harness-baseline-integration/evidence/qa-gates/ci-run.2026-12-02T13-48.md`).
- Linux evidence: run 46894578871 (Linux, head `af025ab`) passed Pyright after `pythonPlatform = "Windows"` and failed only `tests/gui_viewers/test_convert_tab.py::test_run_missing_input_shows_error` (deviation record `deviation-ci-windows-runner.2026-12-02T13-53.md`). Static checks are therefore Linux-capable; tests are not.

### Action SHAs (verified)

Each SHA was read from the GitHub REST `tags` list of the action and cross-checked against `GET /repos/<owner>/<repo>/commits/<tag>`; both agreed. These are the newest releases of the same major versions drm-copilot uses.

| Action | Version | Commit SHA |
|---|---|---|
| `actions/checkout` | v7.0.1 (latest release, 2026-07-20; `v7` tag points to the same commit) | `3d3c42e5aac5ba805825da76410c181273ba90b1` |
| `actions/setup-python` | v7.1.0 (`v7` tag points to the same commit) | `6d4fd22b20465ccc0f7354476588e8df7c9ca0e0` |
| `actions/cache` | v6.1.0 (`v6` tag points to the same commit) | `55cc8345863c7cc4c66a329aec7e433d2d1c52a9` |
| `actions/upload-artifact` | v7.0.2 (`v7` tag points to the same commit) | `cf430e030ddbb5b0abf93d22962f4752f3646cd9` |
| `actions/dependency-review-action` | v5.0.1 | `bbc44d14a204704ccc493733616cd1e93a0321ec` |

Re-check command for the orchestrator (read-only): `gh api repos/actions/checkout/commits/v7.0.1 --jq .sha` (repeat per action and tag). Breaking-change notes read: `upload-artifact` v6 requires runner 2.327.1 or later (hosted runners satisfy it) and v7 adds an optional `archive` input; `checkout` v7 blocks fork checkout for `pull_request_target` and `workflow_run` only. The inputs this workflow uses are unchanged in the notes read; the first CI run confirms.

Dependabot keeps the pins current: "Dependabot updates the version documentation of GitHub Actions when the comment is on the same line", example `actions/checkout@<commit> #<tag or link>` (supported-ecosystems reference).

### Proposed `ci.yml`

```yaml
name: CI

on:
  push:
    branches: [main]
  pull_request:
    branches: [main, "epic/**"]
  workflow_dispatch:

permissions:
  contents: read

# Cancel a superseded pull-request run only. Push runs on main and dispatched
# runs always complete, because later gates read them.
concurrency:
  group: ${{ github.workflow }}-${{ github.event_name }}-${{ github.event.pull_request.number || github.ref }}
  cancel-in-progress: ${{ github.event_name == 'pull_request' }}

env:
  POETRY_VERSION: "2.5.1"
  POETRY_VIRTUALENVS_IN_PROJECT: "true"
  PIP_DISABLE_PIP_VERSION_CHECK: "1"
  PYTHONUNBUFFERED: "1"

defaults:
  run:
    shell: bash

jobs:
  workflow-lint:
    name: Workflow lint
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - name: Checkout repository
        uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false

      - name: Install actionlint
        env:
          ACTIONLINT_VERSION: "1.7.12"
        run: go install "github.com/rhysd/actionlint/cmd/actionlint@v${ACTIONLINT_VERSION}"

      - name: Lint workflows (actionlint)
        run: |
          "$(go env GOPATH)/bin/actionlint" -color

      - name: Require commit-SHA pinned actions
        run: |
          unpinned="$(grep -nE '^[[:space:]]*(-[[:space:]]+)?uses:[[:space:]]*[^.[:space:]]' .github/workflows/*.yml \
            | grep -vE 'uses:[[:space:]]*[^[:space:]]+@[0-9a-f]{40}[[:space:]]+#[[:space:]]*v[0-9]+(\.[0-9]+)*[[:space:]]*$' || true)"
          if [ -n "${unpinned}" ]; then
            echo "Action references without a full commit SHA and version comment:"
            echo "${unpinned}"
            exit 1
          fi
          echo "Every action reference is pinned to a full commit SHA."

      - name: Validate dependabot.yml
        run: pipx run --spec check-jsonschema==0.40.0 check-jsonschema --builtin-schema vendor.dependabot .github/dependabot.yml

  static-checks:
    name: quality-checks7 / Python 3.13 static
    runs-on: ubuntu-latest
    timeout-minutes: 15
    steps:
      - name: Checkout repository
        uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false

      - name: Set up Python
        id: setup-python
        uses: actions/setup-python@6d4fd22b20465ccc0f7354476588e8df7c9ca0e0 # v7.1.0
        with:
          python-version: "3.13"

      - name: Install Poetry
        run: python -m pip install "poetry==${POETRY_VERSION}"

      - name: Cache virtualenv
        uses: actions/cache@55cc8345863c7cc4c66a329aec7e433d2d1c52a9 # v6.1.0
        with:
          path: .venv
          key: venv-${{ runner.os }}-py${{ steps.setup-python.outputs.python-version }}-${{ hashFiles('poetry.lock') }}

      - name: Install dependencies
        run: poetry install --with dev,lint --no-interaction

      - name: Verify poetry.lock is in sync
        run: poetry check --lock

      - name: Check formatting (Black)
        run: poetry run black --check .

      - name: Lint (Ruff)
        run: poetry run ruff check --no-fix

      - name: Type check (Pyright)
        run: poetry run pyright

  quality-checks:
    name: quality-checks7 / Code Quality & Tests (3.13)
    # The application targets Windows (Tk desktop interface, winreg, Windows
    # path semantics), so the test job runs on a Windows runner.
    runs-on: windows-latest
    timeout-minutes: 30
    steps:
      - name: Checkout repository
        uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false

      - name: Set up Python
        id: setup-python
        uses: actions/setup-python@6d4fd22b20465ccc0f7354476588e8df7c9ca0e0 # v7.1.0
        with:
          python-version: "3.13"

      - name: Install Poetry
        run: python -m pip install "poetry==${POETRY_VERSION}"

      - name: Cache virtualenv
        uses: actions/cache@55cc8345863c7cc4c66a329aec7e433d2d1c52a9 # v6.1.0
        with:
          path: .venv
          key: venv-${{ runner.os }}-py${{ steps.setup-python.outputs.python-version }}-${{ hashFiles('poetry.lock') }}

      - name: Install dependencies
        run: poetry install --with dev --no-interaction

      - name: Create output directories
        run: mkdir -p artifacts/python logs

      - name: Test (Pytest with coverage)
        run: >-
          poetry run pytest -n auto -m "not integration and not golden"
          --cov --cov-branch --cov-report=term-missing
          --cov-report=xml:coverage.xml
          --cov-report=json:artifacts/python/coverage.json
          --cov-report=lcov:artifacts/python/lcov.info

      - name: Enforce Python coverage thresholds
        # The thresholds are read from the "## Coverage Thresholds" lines of
        # CLAUDE.md, the single source of truth. A missing line fails the step.
        run: |
          poetry run python - <<'PY'
          import json
          import re
          import sys
          from pathlib import Path

          policy = Path("CLAUDE.md").read_text(encoding="utf-8")

          def threshold(metric: str) -> float:
              match = re.search(rf"^- {metric} coverage >= (\d+(?:\.\d+)?)%", policy, re.MULTILINE)
              if match is None:
                  print(f"CLAUDE.md does not state a line of the form '- {metric} coverage >= NN%'.")
                  sys.exit(1)
              return float(match.group(1))

          line_min = threshold("Line")
          branch_min = threshold("Branch")
          totals = json.loads(Path("artifacts/python/coverage.json").read_text(encoding="utf-8"))["totals"]
          line = 100.0 * totals["covered_lines"] / totals["num_statements"] if totals["num_statements"] else 100.0
          branch = 100.0 * totals["covered_branches"] / totals["num_branches"] if totals["num_branches"] else 100.0
          print(f"Line coverage {line:.2f}% (threshold {line_min:g}% from CLAUDE.md)")
          print(f"Branch coverage {branch:.2f}% (threshold {branch_min:g}% from CLAUDE.md)")
          if line < line_min or branch < branch_min:
              print("Coverage is below the thresholds stated in CLAUDE.md.")
              sys.exit(1)
          PY

      - name: Upload coverage reports
        if: always()
        uses: actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9 # v7.0.2
        with:
          name: python-coverage
          path: |
            coverage.xml
            artifacts/python/coverage.json
            artifacts/python/lcov.info
          if-no-files-found: warn

  dependency-review:
    name: Dependency review
    if: github.event_name == 'pull_request'
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - name: Review dependency changes
        uses: actions/dependency-review-action@bbc44d14a204704ccc493733616cd1e93a0321ec # v5.0.1
        with:
          fail-on-severity: moderate

  full-run-marker:
    name: CI full run
    needs: [workflow-lint, static-checks, quality-checks]
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - name: Mark full run
        run: echo "Full CI run completed for ${GITHUB_SHA}."

  ci-required-gate:
    name: CI Required Gate
    if: always()
    needs: [workflow-lint, static-checks, quality-checks, dependency-review, full-run-marker]
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - name: Require every needed job to succeed
        env:
          NEEDS_JSON: ${{ toJSON(needs) }}
          EVENT_NAME: ${{ github.event_name }}
        run: |
          printf '%s\n' "${NEEDS_JSON}" | jq -r 'to_entries[] | "\(.key): \(.value.result)"'
          # Every job must succeed. Only dependency-review may be skipped, and
          # only on an event other than pull_request.
          failed="$(printf '%s\n' "${NEEDS_JSON}" | jq -r --arg event "${EVENT_NAME}" '
            to_entries[]
            | select(.value.result != "success")
            | select((.key == "dependency-review" and $event != "pull_request" and .value.result == "skipped") | not)
            | .key')"
          if [ -n "${failed}" ]; then
            echo "CI Required Gate failed; jobs not successful: ${failed}"
            exit 1
          fi
          echo "CI Required Gate passed."
```

Design notes:

- Check names: the three harness names are unchanged; the step name is unchanged and remains in the job `quality-checks7 / Code Quality & Tests (3.13)`. New check names (`Workflow lint`, `quality-checks7 / Python 3.13 static`, `Dependency review`) are additions. A later Node and TypeScript leg is a new top-level job added to the `needs:` lists of `full-run-marker` and `ci-required-gate`; no rename is needed.
- Lint group: the Windows test job installs `--with dev` only, because Black, Ruff, and Pyright now run in the static job. If the planner prefers one environment shape for cache reuse, keep `--with dev,lint` in both (the cache keys differ by OS anyway).
- Concurrency: the group separates events, so a `workflow_dispatch` run and a `pull_request` run on the same branch never cancel each other, and push runs on `main` are never cancelled. A cancelled superseded run belongs to an older head SHA, so S9 at the new head does not see it.
- Cache key: adding the resolved patch (`steps.setup-python.outputs.python-version`) prevents restoring a `.venv` built against an earlier 3.13 patch, whose interpreter path no longer exists.
- Timeouts: 30 minutes for the Windows test job and 15 for the static job are proposals. Orchestrator to confirm job durations with a read-only `gh run view 46894957101 --json jobs` and set each timeout to about three times the observed duration.
- Threshold parsing: Python reads the file in text mode with universal newlines, so the Windows checkout (CRLF under the runner's default `core.autocrlf`; the repository has no `.gitattributes`, verified by Glob) does not affect the `^` anchor. The pattern accepts exactly the two lines currently in `CLAUDE.md` (lines 11 and 12, verified) and is narrower than the review hook's grammar (`.claude/hooks/feature-review-coverage-thresholds.ps1`, which also accepts `≥`, `at least`, and other forms). A future rewording of `CLAUDE.md` into another accepted form fails CI closed rather than silently using a stale value; the planner should state the required form in `CLAUDE.md` `## Coverage Thresholds`.
- actionlint route: `go install ...@v1.7.12` uses the Go checksum database for integrity, so no hand-maintained checksum is needed. The Ubuntu 24.04 image (version 20261122.23.1) caches Go 1.25.14, 1.26.11, and 1.27.4 and states that the default Go is 1.26 from 2026-11-18 (runner-images readme, verified). That `go` is on `PATH` in the job is likely but unverified; the first CI run confirms. Fallback: download `actionlint_1.7.12_linux_amd64.tar.gz` from the v1.7.12 release (asset names verified) and verify it against a SHA-256 the orchestrator records from `gh release download v1.7.12 -R rhysd/actionlint -p actionlint_1.7.12_checksums.txt`. actionlint runs shellcheck on `run:` blocks when shellcheck is installed (0.9.0 on the image), so the `run:` scripts above quote every expansion.
- `check-jsonschema` 0.40.0 (latest on PyPI, requires Python 3.11 or later; the runner default is 3.12.3) bundles a Dependabot schema that defines `multi-ecosystem-groups`, allows `target-branch` in a multi-ecosystem group, and lists `pre-commit` (verified in the 0.40.0 tag source). `pipx` 1.16.7 is on the image (verified). The run downloads the package from PyPI; it is not a project dependency.
- Splitting static from tests: recommended. Black and Ruff are platform-independent, Pyright is pinned to `pythonPlatform = "Windows"` and passed on Linux in run 46894578871, and the split lets the static checks run in parallel with the Windows test job. Cost: one more environment install per run.

## Q3. Dependabot: One Pull Request With All Upgrades

### (a) Multi-ecosystem groups (verified)

- Status: "Multi-ecosystem grouped updates" are "now generally available for all Dependabot users" (GitHub changelog, 2025-07-01).
- Behavior: "A single pull request is created containing updates from all ecosystems in the group" (docs concept page `multi-ecosystem-updates`).
- Syntax: top-level `multi-ecosystem-groups:` with one named group that requires `schedule`; each `updates` entry sets `multi-ecosystem-group: <name>` and must set `patterns` ("required when using `multi-ecosystem-group`"). A per-entry `schedule` is not required when `multi-ecosystem-group` is set (SchemaStore schema `$comment`: "Schedule is required UNLESS multi-ecosystem-group is specified").
- Group-only options: `milestone`, `commit-message`, `target-branch`, `pull-request-branch-name`; "Attempting to set these options at the ecosystem level will cause a configuration error." `assignees` and `labels` are additive across levels. `{package_manager}` in a multi-ecosystem branch-name template is a validation error.
- Ordinary `groups` are scoped to one package manager ("sets of dependencies managed by a package manager"); the cross-ecosystem mechanism is `multi-ecosystem-groups`.

### (b) Default branch `master`, trunk `main` (verified)

- "You must store this file in the `.github` directory of your repository in the default branch ... at `.github/dependabot.yml`" (docs `about-the-dependabot-yml-file`).
- `target-branch`: "Only manifest files on the target branch are checked for version updates." "All pull requests for version updates are opened targeting the specified branch." For security updates: "security updates always use the default branch for the repository" (options reference).

What works and what does not:

| Configuration state | Result |
|---|---|
| `dependabot.yml` on `main` only (this feature after merge), default branch `master` | Dependabot version updates do not run. No pull request is opened. The file is inert until it is on the default branch. |
| Same file also on `master` (owner merges a pull request into `master`) with group-level `target-branch: main` | Dependabot reads the configuration from `master`, checks the manifests on `main`, and opens one grouped pull request into `main`. Later edits to the configuration must also reach `master`. If Dependabot security updates are enabled, they target `master`. |
| Owner changes the default branch to `main` | The file on `main` is read directly; `target-branch: main` equals the default and is harmless. Scheduled and dispatched workflows on `main` also become possible. This is the simplest activation. |

Owner action required for activation: one of the last two rows. Committing the file enables version updates; the settings button only creates a basic file ("You enable Dependabot version updates by committing a `dependabot.yml` configuration file"; configure-version-updates how-to). Whether Dependabot security updates are enabled in repository settings is unknown (orchestrator to confirm with a read-only `gh api repos/drmoisan/quicken_helper --jq .security_and_analysis`).

### (c) Poetry under `pip` (verified unless marked)

- "For package managers such as `pipenv` and `poetry`, you need to use the `pip` YAML value." "Dependabot supports Poetry v2." "Dependabot supports updates to `pyproject.toml` files if they follow the PEP 621 standard."
- `poetry.lock` updates are not stated on the pages read; Dependabot updating `poetry.lock` together with `pyproject.toml` is likely but unverified. The first grouped pull request confirms it.
- This `pyproject.toml` has a `[project]` table without `dependencies` and declares dependencies under `[tool.poetry.dependencies]` and two Poetry groups (verified). Whether Dependabot updates the `lint` and `dev` group entries is unverified.
- Default `allow` covers direct dependencies only; transitive lock entries are not updated unless `allow: [{dependency-type: all}]` is set (option behavior from general Dependabot knowledge; unverified on the pages read). Recommendation: keep the default to limit churn.

### (d) Ecosystems present (verified by Glob and Read)

| Ecosystem | Evidence | Entry |
|---|---|---|
| `pip` (Poetry) | `pyproject.toml`, `poetry.lock` at root | `directory: "/"` |
| `github-actions` | `.github/workflows/ci.yml`, `.github/workflows/devcontainer-ci.yml` | `directory: "/"` |
| `pre-commit` | `.pre-commit-config.yaml` (Black `rev: 25.1.0`, ruff-pre-commit `v0.12.12` with `additional_dependencies`, pyright-python `v1.1.405`) | `directory: "/"`; supported: "Dependabot can update hook revisions in `.pre-commit-config.yaml` files" and `additional_dependencies` |
| `devcontainers` | `.devcontainer/devcontainer.json` (feature `ghcr.io/devcontainers/features/poetry:1`, image `mcr.microsoft.com/devcontainers/python:3.13`) | `directory: "/"`; updates Features only ("ensures Features are pinned to the latest `major` version"); the image tag is not updated |
| `docker`, `docker-compose`, `npm`, `uv`, `nuget` | No Dockerfile, compose file, `package.json`, `uv.lock`, or project file outside `.venv` | none |

Support of `pre-commit` and `devcontainers` inside a multi-ecosystem group is not stated on the pages read; the docs list no ecosystem exclusions. The bundled schema accepts both. If GitHub reports a configuration error for one of them after activation, remove that entry; it then gets no updates (it cannot be split into a second pull request without breaking the single-pull-request requirement).

### Proposed `.github/dependabot.yml`

```yaml
version: 2

# One multi-ecosystem group: every version update for every ecosystem arrives in
# one pull request into main. GitHub reads this file only from the default branch.
multi-ecosystem-groups:
  all-dependencies:
    schedule:
      interval: weekly
      day: monday
      time: "07:00"
      timezone: Etc/UTC
    target-branch: main
    labels:
      - dependencies
    commit-message:
      prefix: "chore(deps)"

updates:
  - package-ecosystem: pip
    directory: "/"
    patterns: ["*"]
    multi-ecosystem-group: all-dependencies

  - package-ecosystem: github-actions
    directory: "/"
    patterns: ["*"]
    multi-ecosystem-group: all-dependencies

  - package-ecosystem: pre-commit
    directory: "/"
    patterns: ["*"]
    multi-ecosystem-group: all-dependencies

  - package-ecosystem: devcontainers
    directory: "/"
    patterns: ["*"]
    multi-ecosystem-group: all-dependencies
```

### (e) Combining workflow: evaluated and rejected

A workflow that merges open Dependabot branches into one pull request was evaluated against the verified platform rules:

- `schedule`: "Scheduled workflows will only run on the default branch." `workflow_dispatch`: "This event will only trigger a workflow run if the workflow file exists on the default branch." The workflow would have to be on `master`, the same owner action that already activates the configuration alone.
- Pull-request creation by `GITHUB_TOKEN`: for new personal-account repositories "workflows are not allowed to create or approve pull requests", and the default token has read-only `contents` (repository Actions settings docs). Both are owner settings.
- CI on the combined pull request: "other `GITHUB_TOKEN`-triggered events do not create workflow runs at all", "With the exception of `workflow_dispatch` and `repository_dispatch`". The combined pull request would need either a personal access token or GitHub App secret, or a follow-up `workflow_dispatch` of `CI`, which again requires `CI` with `workflow_dispatch` on `master`.
- Merging several Dependabot branches that each rewrite `poetry.lock` produces textual conflicts that need a re-lock.

Conclusion: with one multi-ecosystem group, configuration alone yields one pull request, and the grouped pull request gets CI natively. A Dependabot pull request into `main` triggers the `pull_request` workflow; it runs as though from a fork (read-only `GITHUB_TOKEN`, no Actions secrets), which this workflow does not need.

Limits of the selected mechanism (to document in the repository):

- One pull request per schedule run of the group, containing all version updates found; Dependabot updates or replaces the open group pull request on later runs.
- Security updates are not covered: they are separate and, with `target-branch` set, use the default branch.
- Coupled failure: one breaking update (for example a Black style change, a Ruff 0.x minor release with new findings, or a Pyright release with new strict-mode errors) fails CI for the whole pull request. Responses: push a fix commit to the Dependabot branch, or add an `ignore` entry for that dependency and version.
- `pyproject.toml` pins `black = "25.1.0"` and `ruff = "0.12.12"` exactly, and `.pre-commit-config.yaml` pins the same versions; grouping updates both in one pull request, which keeps them aligned.
- The `devcontainers` entry updates Feature versions only.

## Q4. Local and CI Validation

| Check | Local (Windows, Git Bash, Poetry venv) | CI |
|---|---|---|
| Workflow lint | `actionlint` on `PATH` is unverified (orchestrator to confirm `command -v actionlint` and `command -v go`). Options without a project dependency: `go run github.com/rhysd/actionlint/cmd/actionlint@v1.7.12` when Go is installed, or the release asset `actionlint_1.7.12_windows_amd64.zip` unpacked under `SCRATCH`. shellcheck is unlikely to be installed locally, so local actionlint skips shell checks that CI performs. | Job `Workflow lint` (Q2). |
| SHA pins | The same `grep` pipeline as the CI step, run from a `SCRATCH` script. | Step `Require commit-SHA pinned actions`. |
| `dependabot.yml` schema | `pipx run --spec check-jsonschema==0.40.0 check-jsonschema --builtin-schema vendor.dependabot .github/dependabot.yml`, or `uvx --from check-jsonschema==0.40.0 check-jsonschema ...` (availability of `pipx`/`uvx` on the host: orchestrator to confirm). Fallback: PyYAML 6.0.2 is in `poetry.lock` and installed in `.venv` (verified), so a `SCRATCH` script run with `env -u VIRTUAL_ENV poetry run python <script>` can parse the file and assert the group structure (parse and structure only, not the full schema). | Step `Validate dependabot.yml`. |
| Authoritative Dependabot parse | Not available locally. GitHub parses the file only once it is on the default branch; errors appear under the repository's dependency graph Dependabot view. | Same; post-activation only. |
| Workflow behavior | Not executable locally (`.claude/rules/ci-workflows.md`, Rationale). | The pull-request CI run on the feature head (`modified-workflow-needs-green-run`). |

## Q5. Carry-Over Items

- `pyproject.toml` lines 99-100 (verified) say "pin the analysis platform so results match on every host, including Linux CI". Proposed text: "The application targets Windows (winreg and windll in gui_viewers/scaling.py); pin the analysis platform so Pyright reports the same results on every host, including the Linux static-check CI job and the dev container." If the static/test split is not adopted, drop the CI reference instead.
- Dependency review: `actions/dependency-review-action` is not used by drm-copilot. It is free for public repositories and needs only `contents: read`; it compares the dependency manifests between base and head and fails on newly introduced vulnerable versions (`fail-on-severity` sets the floor; the proposal uses `moderate`, the level drm-copilot's npm audit uses). It needs the dependency graph, which is enabled by default for public repositories (general GitHub knowledge; orchestrator to confirm with the read-only `gh api` call in `## Automation Feasibility`). If the dependency graph cannot be confirmed, omit the job: a failing dependency-review check blocks S9.
- `poetry check --lock`: adopt from drm-copilot. Orchestrator to confirm locally first with `env -u VIRTUAL_ENV poetry check --lock`, because an out-of-sync lock would fail the new step on the first run.
- `devcontainer-ci.yml` (verified current state): unpinned `actions/checkout@v4`, no `permissions`, no timeout, unpinned `npm install -g @devcontainers/cli`, `pull_request` with `paths: [".devcontainer/**"]` and no `branches` filter, `devcontainer build` followed by `devcontainer exec` without `devcontainer up` (exec needs a running container), and `poetry run pytest -q` on Linux, where one test fails (deviation record). A grouped Dependabot pull request that bumps the Poetry feature would trigger it. Proposed:

```yaml
name: Dev Container CI

on:
  workflow_dispatch:
  pull_request:
    branches: [main, "epic/**"]
    paths: [".devcontainer/**"]

permissions:
  contents: read

concurrency:
  group: ${{ github.workflow }}-${{ github.event_name }}-${{ github.event.pull_request.number || github.ref }}
  cancel-in-progress: ${{ github.event_name == 'pull_request' }}

jobs:
  build:
    name: Dev container build
    runs-on: ubuntu-latest
    timeout-minutes: 30
    steps:
      - name: Checkout repository
        uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false

      - name: Install Dev Container CLI
        run: npm install -g @devcontainers/cli@0.91.0

      # "up" builds the image, starts the container, and runs postCreateCommand
      # (poetry install --with dev,lint).
      - name: Start dev container
        run: devcontainer up --workspace-folder .

      - name: Verify the toolchain in the container
        run: |
          devcontainer exec --workspace-folder . poetry --version
          devcontainer exec --workspace-folder . poetry check --lock
```

  `@devcontainers/cli` 0.91.0 is the current npm `latest` (verified). The suite is not run in the container because it fails on Linux until the defect in `.dev/potential/2026-12-02-convert-tab-empty-input-path-guard.md` is fixed; that entry should note re-enabling the test step. Whether `postCreateCommand` failure fails `devcontainer up` is likely but unverified.

- Documentation: `CLAUDE.md` `## Trunk and CI` should list the new checks and state that the CI threshold step reads `## Coverage Thresholds`; `docs/developer-tooling.md` (or a new `.github/workflows/README.md`) should record the Dependabot mechanism, the activation step, and the limits in Q3.

## Automation Feasibility

| Step | Human or owner setting? | Recommended response |
|---|---|---|
| Dependabot reads `dependabot.yml` only from the default branch (`master`) | Owner: change the default branch to `main`, or merge the file into `master` | `scope_change`: this feature delivers and validates the configuration on `main`, documents the activation step, and does not touch `master` or the default-branch setting. Rewrite the acceptance criterion "The update automation yields one pull request containing all upgrades" as "The configuration places every ecosystem in one multi-ecosystem group targeting `main`, passes schema validation, and the activation step and limits are documented". The first grouped pull request is an owner follow-up recorded in `.dev/potential/`. |
| Observing the first grouped Dependabot pull request (test condition "dry run or first run") | Depends on activation | `exception`: not verifiable in this feature; record the activation-dependent check as a deviation with the follow-up entry. |
| Enabling Dependabot version updates in settings | No; committing the file enables them (verified wording) | None. |
| Dependabot security updates targeting `master` | Owner setting, state unknown | `exception`: document only; no change by this feature. |
| Dependency graph for `Dependency review` | Possibly (enabled by default on public repositories; unverified) | Orchestrator to confirm with a read-only `gh api repos/drmoisan/quicken_helper --jq .security_and_analysis` or a test pull request; if unavailable, `scope_change`: omit the job. |
| "Allow GitHub Actions to create and approve pull requests", contents write, PAT or GitHub App secret | Owner settings and secret | Not needed: no combining workflow. |
| Scheduled CI runs | Default branch only | `scope_change`: no `schedule` trigger. |
| S9 `workflow_dispatch` fallback for `CI` | Requires `CI` with `workflow_dispatch` on the default branch | Orchestrator to confirm with `git show origin/master:.github/workflows/ci.yml`. Only the epic-child dispatch fallback depends on it; pull-request runs do not. No change by this feature. |
| Ruleset requiring `CI Required Gate` | Owner setting | Out of scope; no hook requires a ruleset. |

No step needs a `halt`.

## Numeric Derivation Evidence

### Claim 1: four Dependabot ecosystems are present

- Complete Family: Dependabot package ecosystems with at least one manifest or configuration file tracked in the repository, outside `.venv`.
- Exhaustive Search Scope: repository root, all directories except `.venv` (third-party installed packages); ecosystem file names from the Dependabot ecosystem table (`apm` through `uv` and `pre-commit`, `devcontainers`, `github-actions`).
- Inclusion Rules: a file whose name or location an ecosystem reads (`pyproject.toml`/`poetry.lock`/`requirements*.txt`/`Pipfile`/`setup.py`/`setup.cfg` for `pip`; `.github/workflows/*.yml` for `github-actions`; `.pre-commit-config.yaml` for `pre-commit`; `.devcontainer/devcontainer.json` for `devcontainers`; `Dockerfile`/compose for `docker`; `package.json` for `npm`; `uv.lock` for `uv`; `*.csproj` for `nuget`).
- Exclusion Rules: files under `.venv/`.
- Primary Search Strategy or Query Expression: Glob `**/{Dockerfile,*.dockerfile,docker-compose*.yml,compose*.yml,package.json,requirements*.txt,Pipfile,uv.lock,*.csproj,setup.py,setup.cfg}` (all hits under `.venv`), Glob `.github/**/*`, Glob `.devcontainer/**/*`, plus Read of `pyproject.toml` and `.pre-commit-config.yaml`.
- Primary Member Set: {`pip`, `github-actions`, `pre-commit`, `devcontainers`}.
- Primary Count: 4.
- Cross-check Search Strategy or Query Expression: Grep `uses:` over `.github/` (action references prove `github-actions`); Grep `^name = "(pyyaml|pre-commit|...)"` over `poetry.lock` (lock present proves `pip`); Read of `.devcontainer/devcontainer.json` (Feature reference proves `devcontainers`); Read of `.pre-commit-config.yaml` (three `repo:` entries with `rev:` prove `pre-commit`); absence of any non-`.venv` hit in the primary Glob for the other ecosystems.
- Cross-check Member Set: {`github-actions`, `pip`, `devcontainers`, `pre-commit`}.
- Cross-check Count: 4.
- Member-set Comparison: normalized sets are equal.

### Claim 2: five action references exist today, all unpinned

- Complete Family: `uses:` references to external actions in `.github/workflows/`.
- Exhaustive Search Scope: every file under `.github/` (Glob `.github/**/*`: `ci.yml`, `devcontainer-ci.yml`).
- Inclusion Rules: a `uses:` key naming `<owner>/<repo>@<ref>`.
- Exclusion Rules: local `./` references (none exist).
- Primary Search Strategy or Query Expression: Grep `uses:` over `.github`.
- Primary Member Set: `ci.yml:30 actions/checkout@v4`, `ci.yml:33 actions/setup-python@v5`, `ci.yml:46 actions/cache@v4`, `ci.yml:102 actions/upload-artifact@v4`, `devcontainer-ci.yml:14 actions/checkout@v4`.
- Primary Count: 5.
- Cross-check Search Strategy or Query Expression: full Read of both workflow files, enumerating each step.
- Cross-check Member Set: the same five lines.
- Cross-check Count: 5.
- Member-set Comparison: equal. After the change the proposed files contain 11 `uses:` lines (`ci.yml` 10, `devcontainer-ci.yml` 1) across five distinct actions; the acceptance criterion should be phrased as "every external `uses:` reference matches `@<40 hex> # v<version>`", enforced by the CI step, not as a count.

## Pre-Mortem

- Review checklists: the review applies `modified-workflow-needs-green-run`, and the feature-review `## CI Cross-check` reads `quality-checks7 / Code Quality & Tests (3.13)` and the step `Enforce Python coverage thresholds`; renaming either, moving the step to the static job, or wrapping jobs in reusable workflows (which prefixes check names) produces a mismatch and a synthetic Blocking finding. A reviewer may also flag an unverified SHA or a `CLAUDE.md` threshold line in a form the CI pattern does not accept. Mitigation: keep the names and step location exactly as in Q2, record the SHA cross-check commands in evidence, and state in `CLAUDE.md` that the CI step requires the `- Line coverage >= NN%` form.
- Coverage: no Python module changes, so per-file coverage is unchanged, but the repository total sits 0.29 and 0.13 points above the interim thresholds (64.29% and 44.13%). Any test collection change on the new runner image (for example a different Python patch) could cross a threshold. Mitigation: the plan records the `Phase 0 baseline` totals and compares them with the CI step output; it does not change thresholds in this feature.
- Mirror parity: not applicable to harness mirrors, because no pushed-down file changes (`.github/` is not in `.push-down-manifest.json` per the issue #22 research). The plan should assert `.push-down-manifest.json` unchanged. The execution-environment brief describes the drm-copilot CI, not this repository, so no brief update task is needed; `CLAUDE.md` `## Trunk and CI` is the repository-local fact source and must be updated in the same change.
- File size: not applicable to the hard limit: YAML, TOML, and Markdown are not covered extensions, and no covered file is added or changed. The inline Python in the workflow is not a separate file.
- Test isolation: not applicable to new tests (none are added); the existing suite runs unchanged on `windows-latest` with `-n auto`. The removed Linux test step in `devcontainer-ci.yml` must not be replaced by a Linux run of the suite until the convert-tab defect is fixed.
- CI-only behavior: risks that only a CI run reveals are `go` missing from `PATH` on `ubuntu-latest`, actionlint shellcheck findings in `run:` blocks, `check-jsonschema` rejecting the file, `poetry check --lock` failing on an out-of-sync lock, `Dependency review` failing because the dependency graph is unavailable, the `jq` filter in the gate, and `Dev Container CI` failing on a `.devcontainer/` change. The feature pull request changes `.github/**` only, so `Dev Container CI` does not run on it unless `.devcontainer/` changes. Mitigation: run actionlint, the pin check, `check-jsonschema`, and `poetry check --lock` locally before push; treat a CI-only failure through the remediation loop; dispatch `Dev Container CI` once on the feature branch with `gh workflow run "Dev Container CI" --ref <branch>`. That dispatch works only if a `Dev Container CI` workflow file with `workflow_dispatch` exists on `master` (orchestrator to confirm with `git show origin/master:.github/workflows/devcontainer-ci.yml`); if it does not, record the unexercised workflow as a non-blocking deviation rather than adding a `.devcontainer/` change to force a run.
- Evidence: the Dependabot outcome cannot be observed in this feature, so an acceptance criterion that requires a grouped pull request would remain unmet and the audit would be BLOCKED. Mitigation: adopt the `scope_change` wording in `## Automation Feasibility`, record the activation dependency as a deviation under `evidence/other/`, store local lint and schema runs under `evidence/qa-gates/` with `Timestamp`, `Command`, `EXIT_CODE`, and `Output Summary`, and record the CI run of the head under `evidence/qa-gates/ci-run.<timestamp>.md`.

## Rejected Alternatives

- Combining workflow for Dependabot pull requests: needs the default branch, two owner settings, and a token or dispatch for CI; multi-ecosystem groups meet the requirement by configuration (Q3e).
- Per-ecosystem `groups` as in drm-copilot: yields one pull request per ecosystem (four), not one.
- Reusable workflows (`_quality-checks.yml` pattern): changes the check names to `<caller> / <callee>`.
- Change-scope job and docs-only skips: requires a script tree and skip-aware gate logic for little gain at the current runtime.
- actionlint through the Docker image or an unpinned download script: mutable reference without integrity verification.
- Codecov upload and `safety check`: need a token or produce a non-failing check; no gate reads them.

## Additional Findings

- Issue #24 lists SHA pinning, concurrency, timeouts, and workflow lint as drm-copilot patterns; the reference repository has none of them (Q1). The spec should attribute them to the owner's requirements rather than to the reference.
- The current `ci.yml` runs a redundant `poetry config virtualenvs.in-project true` step while also setting `POETRY_VIRTUALENVS_IN_PROJECT`; the proposal drops the step.
