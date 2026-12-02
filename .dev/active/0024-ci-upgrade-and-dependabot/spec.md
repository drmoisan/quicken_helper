# ci-upgrade-and-dependabot — Spec

- **Issue:** #24
- **Parent (optional):** none
- **Owner:** repository owner
- **Last Updated:** 2026-12-02
- **Status:** Ready for planning
- **Version:** 0.2
- **Research (authoritative for facts):** `.dev/active/0024-ci-upgrade-and-dependabot/research/2026-12-02T14-05-ci-upgrade-and-dependabot-research.md`

## Overview

The `CI` workflow delivered by issue #22 is the minimal shape the orchestration harness requires: one quality job, a full-run marker, and one required gate. The repository owner asked for the CI to be upgraded on the model of the reference repository `drm-copilot`, and for a comprehensive Dependabot configuration that produces one pull request containing all version upgrades.

Known gaps in the current workflow, from the issue #22 review:

- Actions are pinned to major-version tags, not commit SHAs.
- The coverage thresholds are stated in both `CLAUDE.md` and `.github/workflows/ci.yml`, and nothing keeps them equal.
- The comment above `pythonPlatform` in `pyproject.toml` still mentions Linux CI, although the quality job runs on `windows-latest`.
- No dependency update automation exists (`.github/dependabot.yml` is absent).
- No workflow lint, concurrency control, dependency review, or scheduled run exists.

### Pattern sources

The issue attributes SHA pinning, concurrency, timeouts, and workflow lint to the reference repository. The research (`## Additional Findings` and Q1) verified that the reference repository has none of them. This spec therefore separates the two sources:

| Source | Patterns |
|---|---|
| Reference repository `drm-copilot` | Split of the Python 3.13 leg into a static job and a test job that keeps the required name `quality-checks7 / Code Quality & Tests (3.13)`; the Poetry lock check (`poetry check --lock`); virtualenv cache keyed on the runner OS, the Python version, and `poetry.lock`; a required gate that evaluates every needed job through `toJSON(needs)`; the weekly Dependabot schedule (Monday 07:00 `Etc/UTC`) and the `dependencies` label. |
| Owner requirements and hardening | Commit-SHA pinned actions with a version comment; concurrency cancellation of superseded pull-request runs; `timeout-minutes` on every job; workflow lint (`actionlint`) with a SHA-pin check and a Dependabot schema check; a single source for the coverage thresholds; one Dependabot pull request for all ecosystems (multi-ecosystem group); `persist-credentials: false` on checkout. |

## Behavior

### CI workflow (`.github/workflows/ci.yml`)

The workflow adopts the proposed `ci.yml` of research Q2 with the changes listed under "Deviations from the research proposal" below.

- Workflow `name: CI`; triggers `push` to `main`, `pull_request` to `main` and `epic/**`, and `workflow_dispatch`. No `schedule` trigger.
- Workflow-level `permissions: contents: read`. No job grants a write permission.
- Workflow-level `concurrency` with group `${{ github.workflow }}-${{ github.event_name }}-${{ github.event.pull_request.number || github.ref }}` and `cancel-in-progress: ${{ github.event_name == 'pull_request' }}`. Superseded pull-request runs are cancelled; `push` and `workflow_dispatch` runs always complete.
- Every `actions/checkout` step sets `persist-credentials: false`.
- Every external `uses:` reference is pinned to a full 40-character commit SHA with a version comment on the same line, at the versions and SHAs of research Q2 (`actions/checkout` v7.0.1, `actions/setup-python` v7.1.0, `actions/cache` v6.1.0, `actions/upload-artifact` v7.0.2). The orchestrator confirmed each SHA against `gh api repos/<action>/commits/<tag>`.
- Jobs (all top-level; no reusable workflows, which would prefix check names):

| Job id | Check name | Runner | `timeout-minutes` | Content |
|---|---|---|---|---|
| `workflow-lint` | `Workflow lint` | `ubuntu-latest` | 10 | `actionlint` 1.7.12; step `Require commit-SHA pinned actions`; step `Validate dependabot.yml` (`check-jsonschema` 0.40.0, built-in schema `vendor.dependabot`) |
| `static-checks` | `quality-checks7 / Python 3.13 static` | `ubuntu-latest` | 15 | `poetry install --with dev,lint`; `poetry check --lock`; Black check; Ruff (`--no-fix`); Pyright |
| `quality-checks` | `quality-checks7 / Code Quality & Tests (3.13)` | `windows-latest` | 20 | `poetry install --with dev`; pytest with coverage (unchanged command); step `Enforce Python coverage thresholds`; coverage artifact upload |
| `full-run-marker` | `CI full run` | `ubuntu-latest` | 5 | `needs: [workflow-lint, static-checks, quality-checks]` |
| `ci-required-gate` | `CI Required Gate` | `ubuntu-latest` | 5 | `if: always()`; `needs` every other job; fails unless every needed job result is `success` |

- The step `Enforce Python coverage thresholds` remains in the job `quality-checks7 / Code Quality & Tests (3.13)`. It reads the thresholds from the lines `- Line coverage >= NN%` and `- Branch coverage >= NN%` of `CLAUDE.md` (the lines under `## Coverage Thresholds`), prints each measured value with its threshold and the source `CLAUDE.md`, exits 1 when a line of the required form is missing, and exits 1 when either total is below its threshold. The workflow holds no second copy of the threshold values.
- The required gate passes `toJSON(needs)` to the step, prints every job result, and fails when any result is not `success`. There is no exception for `skipped`, because no job in the workflow is conditional.
- A later Node and TypeScript leg is added as a new top-level job and appended to the `needs:` lists of `full-run-marker` and `ci-required-gate`; no existing check is renamed.

### Deviations from the research proposal (orchestrator decisions)

- The `Dependency review` job and the `actions/dependency-review-action` reference are not included. The orchestrator observed that `GET repos/{owner}/{repo}/dependency-graph/sbom` returns 404, so the dependency graph appears to be disabled; enabling it is an owner setting, and a failing check would block the CI gate. The job is recorded as the follow-up `.dev/potential/` entry `dependency-review-job`.
- Consequently the gate step has no `EVENT_NAME` input and no `skipped` exception.
- The Windows test job timeout is 20 minutes (research proposed 30). The last green quality job took about 90 seconds.

### Dependabot (`.github/dependabot.yml`)

The file adopts the proposal of research Q3:

- `version: 2`.
- `multi-ecosystem-groups` holds one group, `all-dependencies`, with a weekly schedule (Monday, 07:00, `Etc/UTC`), group-level `target-branch: main`, label `dependencies`, and commit-message prefix `chore(deps)`.
- Each `updates` entry sets `directory: "/"`, `patterns: ["*"]`, and `multi-ecosystem-group: all-dependencies`, and sets none of the group-only options (`target-branch`, `commit-message`, `milestone`, `pull-request-branch-name`).
- Design: the research identified `pip` (Poetry: `pyproject.toml`, `poetry.lock`), `github-actions` (`.github/workflows/`), `pre-commit` (`.pre-commit-config.yaml`), and `devcontainers` (`.devcontainer/devcontainer.json`) as the ecosystems with manifests outside `.venv`, and the proposed file has one entry for each. The acceptance criteria state coverage as a universal property ("every supported ecosystem with a manifest has an entry") and do not assert this list or its size, because the research cross-check for that claim reuses the primary search for the excluded ecosystems and repeats the same read for `pre-commit`, so the two derivations are not independent.
- No combining workflow is added. A multi-ecosystem group yields one pull request per scheduled run by configuration alone (research Q3a, Q3e).

Activation limit (research Q3b): GitHub reads `dependabot.yml` only from the default branch, which is `master`. This feature changes neither `master` nor the default-branch setting. Until the owner either changes the default branch to `main` or merges the same file into `master`, the configuration is inert and no Dependabot pull request is opened. Observing the first grouped pull request is an owner follow-up recorded in the `.dev/potential/` entry `dependabot-activation-default-branch` and as a deviation record under `evidence/other/`.

Documented limits of the mechanism (research Q3e): one pull request per scheduled group run, updated or replaced on later runs; security updates are not covered and use the default branch (Dependabot security updates are currently disabled in repository settings); one breaking update fails CI for the whole grouped pull request (responses: a fix commit on the Dependabot branch, or an `ignore` entry); the `devcontainers` entry updates Feature versions only, not the base image tag; `poetry.lock` and Poetry group updates are likely but unverified until the first grouped pull request.

### Dev container workflow (`.github/workflows/devcontainer-ci.yml`)

The file adopts the proposal of research Q5: `workflow_dispatch` plus `pull_request` to `main` and `epic/**` filtered to `.devcontainer/**`; workflow-level `permissions: contents: read`; the same concurrency pattern as `CI`; job `Dev container build` with `timeout-minutes: 30`; SHA-pinned checkout with `persist-credentials: false`; `npm install -g @devcontainers/cli@0.91.0`; `devcontainer up --workspace-folder .`; a verification step that runs `poetry --version` and `poetry check --lock` in the container. The suite is not run in the container until the Linux test defect in `.dev/potential/2026-12-02-convert-tab-empty-input-path-guard.md` is fixed.

The workflow does not run on this feature's pull request unless `.devcontainer/` changes, and this feature does not change `.devcontainer/` to force a run. A dispatch run on the feature branch is attempted only when a `Dev Container CI` workflow with `workflow_dispatch` exists on the default branch; otherwise the unexercised workflow is recorded as a non-blocking deviation under `evidence/other/`.

### Carry-over changes

- `pyproject.toml`: the comment above `pythonPlatform` is corrected to state that the platform is pinned so Pyright reports the same results on every host, including the Linux static-check CI job and the dev container (research Q5 text). No setting value changes.
- `CLAUDE.md` `## Trunk and CI`: lists the checks `Workflow lint`, `quality-checks7 / Python 3.13 static`, `quality-checks7 / Code Quality & Tests (3.13)`, `CI full run`, and `CI Required Gate`; states that the static job runs on Linux and the test job on Windows; states that the step `Enforce Python coverage thresholds` reads `## Coverage Thresholds` and requires the exact forms `- Line coverage >= NN%` and `- Branch coverage >= NN%`. The `## Coverage Thresholds` lines and values are not changed.
- `docs/developer-tooling.md`: describes the CI jobs and their purpose, the Dependabot mechanism (one multi-ecosystem group into `main`), the activation step (default branch `master`; change the default branch to `main`, or merge the file into `master`), the limits listed above, and the local validation commands.

## Acceptance Criteria

Verification forms: a command with its expected exit code or output, a file-content check, or a CI check result. Items marked **CI-dependent** need the CI result on the pull-request head and stay unchecked until the S9 CI green gate records success. `<base>` is `origin/main`.

Workflow names and structure:

- [x] AC-1: `.github/workflows/ci.yml` keeps the harness-read names: `name: CI`; job `name:` values `quality-checks7 / Code Quality & Tests (3.13)`, `CI full run`, and `CI Required Gate`; the step `Enforce Python coverage thresholds` inside the job named `quality-checks7 / Code Quality & Tests (3.13)`; `pull_request` branches `main` and `"epic/**"`; and a `workflow_dispatch` trigger. Verified by file-content check.
- [x] AC-2: `.github/workflows/ci.yml` defines the top-level jobs named `Workflow lint` and `quality-checks7 / Python 3.13 static`, no job in the file has a job-level `uses:` key (no reusable workflow), and the job named `quality-checks7 / Code Quality & Tests (3.13)` has `runs-on: windows-latest`. Verified by file-content check.
- [x] AC-3: `actionlint` run from the repository root exits 0 on the feature head, covering every file under `.github/workflows/`. Evidence under `evidence/qa-gates/` records the command, exit code, and output.
- [x] AC-4: Every external `uses:` reference in `.github/workflows/*.yml` matches `@<40 hex> # v<version>`: the pin-check pipeline of the step `Require commit-SHA pinned actions`, run locally from a scratch script, exits 0, and `grep -nE 'uses:[[:space:]]*[^.[:space:]][^@]*@v[0-9]' .github/workflows/*.yml` prints nothing.
- [ ] AC-5: For every pinned reference, the SHA equals the output of `gh api repos/<owner>/<action>/commits/<tag> --jq .sha` for the tag named in the version comment. Evidence under `evidence/qa-gates/` records each command and result.
- [x] AC-6: `.github/workflows/ci.yml` and `.github/workflows/devcontainer-ci.yml` each set workflow-level `permissions` with `contents: read`, no `permissions` entry in either file has the value `write`, and every `actions/checkout` step sets `persist-credentials: false`. Verified by file-content check.
- [x] AC-7: Both workflow files define workflow-level `concurrency` whose group contains `${{ github.event_name }}` and whose `cancel-in-progress` is `${{ github.event_name == 'pull_request' }}`. Verified by file-content check.
- [x] AC-8: Every job in `.github/workflows/ci.yml` and `.github/workflows/devcontainer-ci.yml` sets `timeout-minutes`, with the values 10 (`Workflow lint`), 15 (`quality-checks7 / Python 3.13 static`), 20 (`quality-checks7 / Code Quality & Tests (3.13)`), 5 (`CI full run`), 5 (`CI Required Gate`), and 30 (`Dev container build`). Verified by file-content check.
- [x] AC-9: The job `quality-checks7 / Python 3.13 static` contains a step that runs `poetry check --lock`, and `env -u VIRTUAL_ENV poetry check --lock` exits 0 locally on the feature head.
- [x] AC-10: The job `CI Required Gate` has `if: always()`, lists every other job id of the workflow in `needs`, passes `${{ toJSON(needs) }}` to its step, and fails when any needed job result is not `success`; `grep -n 'skipped' .github/workflows/ci.yml` prints nothing. Verified by file-content check.
- [x] AC-11: No `Dependency review` job exists: `grep -nE 'dependency-review|Dependency review' .github/workflows/*.yml` prints nothing.
- [x] AC-12: No scheduled or combining workflow is added: `grep -n 'schedule:' .github/workflows/*.yml` prints nothing, and `git diff --name-only --diff-filter=A <base>...HEAD -- .github/workflows` prints nothing.

Coverage thresholds:

- [x] AC-13: The step `Enforce Python coverage thresholds` reads `CLAUDE.md` and parses the lines `- Line coverage >= NN%` and `- Branch coverage >= NN%`, and exits 1 with a message when either line is missing. Verified by file-content check of the step's `run:` block.
- [x] AC-14: The workflow holds no second copy of the thresholds: `grep -nE 'LINE_THRESHOLD|BRANCH_THRESHOLD|--min-line|--min-branch' .github/workflows/ci.yml` prints nothing, and `grep -nE '\b(64|44)(\.0)?%?\b' .github/workflows/ci.yml` prints nothing.
- [x] AC-15: The coverage threshold lines of `CLAUDE.md` are unchanged: `git diff <base>...HEAD -- CLAUDE.md` contains no added or removed line that begins with `- Line coverage` or `- Branch coverage`.
- [ ] AC-16 (**CI-dependent**): The log of the step `Enforce Python coverage thresholds` on the pull-request head prints the line and branch thresholds with the source `CLAUDE.md`, and the printed thresholds equal the values in `CLAUDE.md` `## Coverage Thresholds`.

Dependabot:

- [x] AC-17: `uvx --from check-jsonschema==0.40.0 check-jsonschema --builtin-schema vendor.dependabot .github/dependabot.yml` exits 0 locally on the feature head. Evidence under `evidence/qa-gates/` records the command, exit code, and output.
- [x] AC-18: In `.github/dependabot.yml`, `multi-ecosystem-groups` contains only the key `all-dependencies`; that group sets `schedule.interval: weekly`, `target-branch: main`, and the label `dependencies`; every `updates` entry sets `multi-ecosystem-group: all-dependencies` and `patterns: ["*"]`; no `updates` entry sets `target-branch`, `commit-message`, `milestone`, or `pull-request-branch-name`; and the file has no `groups:` key inside an `updates` entry. Verified by file-content check or a parse script run with `env -u VIRTUAL_ENV poetry run python`.
- [x] AC-19: Every package ecosystem that Dependabot supports and that has a manifest or configuration file in the repository outside `.venv` has an `updates` entry in `.github/dependabot.yml`, and every `updates` entry names an ecosystem whose manifest or configuration file exists at the entry's `directory`. Verified by the reviewer against the repository tree.
- [x] AC-20: The Dependabot activation dependency is recorded: the `.dev/potential/` entry `dependabot-activation-default-branch` states the activation options (change the default branch to `main`, or merge `.github/dependabot.yml` into `master`) and the check that the first grouped pull request targets `main`; and a deviation record under `evidence/other/` states that the first grouped pull request is not observable in this feature.

Dev container workflow:

- [x] AC-21: `.github/workflows/devcontainer-ci.yml` installs `@devcontainers/cli@0.91.0`, runs `devcontainer up --workspace-folder .`, has `pull_request` branches `main` and `"epic/**"` with `paths` `.devcontainer/**`, keeps `workflow_dispatch`, and contains no `pytest` invocation. Verified by file-content check.
- [ ] AC-22: Either a `Dev Container CI` `workflow_dispatch` run on the feature branch concludes `success`, or a non-blocking deviation record under `evidence/other/` states that no `Dev Container CI` workflow with `workflow_dispatch` exists on the default branch and that the workflow was not exercised.

Carry-over and documentation:

- [x] AC-23: In `pyproject.toml`, the comment above `pythonPlatform` no longer contains `including Linux CI` and refers to the Linux static-check CI job; `git diff <base>...HEAD -- pyproject.toml` changes comment lines only.
- [x] AC-24: `CLAUDE.md` `## Trunk and CI` names the checks `Workflow lint`, `quality-checks7 / Python 3.13 static`, `quality-checks7 / Code Quality & Tests (3.13)`, `CI full run`, and `CI Required Gate`, and states that the step `Enforce Python coverage thresholds` reads `## Coverage Thresholds` and requires the exact forms `- Line coverage >= NN%` and `- Branch coverage >= NN%`. Verified by file-content check.
- [x] AC-25: `docs/developer-tooling.md` describes the CI jobs, the Dependabot mechanism (one multi-ecosystem group into `main`), the activation step (default branch `master`; change it to `main` or merge the file into `master`), the limits (security updates not covered, coupled failure of a grouped pull request, Feature-only `devcontainers` updates, one pull request per scheduled run), and the local validation commands for `actionlint` and `check-jsonschema`. Verified by file-content check.
- [x] AC-26: The `.dev/potential/` entry `dependency-review-job` states the reason for omission (dependency graph returns 404 and appears disabled), the owner setting that enables it, and the job proposal of research Q2 as the starting point; no template placeholder remains in it.

Scope boundaries:

- [x] AC-27: `git diff --name-only <base>...HEAD -- quicken_helper tests` prints nothing.
- [x] AC-28: No path listed in `.push-down-manifest.json` changes: `git diff --name-only <base>...HEAD -- .push-down-manifest.json` prints nothing, and no path printed by `git diff --name-only <base>...HEAD` is a key of `.push-down-manifest.json`.
- [ ] AC-29: The `validate_push_down_integration` verdict is `pass` on the final branch head. Evidence under `evidence/qa-gates/` records the verdict and head SHA.
- [x] AC-30: `origin/master` resolves to the same commit at final QA as at the `Phase 0 baseline` (both SHAs recorded in evidence).

CI result:

- [ ] AC-31 (**CI-dependent**): The newest `CI` `pull_request` run on the pull-request head concludes `success`, and the checks `Workflow lint`, `quality-checks7 / Python 3.13 static`, `quality-checks7 / Code Quality & Tests (3.13)`, `CI full run`, and `CI Required Gate` each conclude `success` on that head SHA. Evidence: `evidence/qa-gates/ci-run.<timestamp>.md`.
- [ ] AC-32 (**CI-dependent**): `gh pr checks <pr>` on the pull-request head reports no failing and no pending check.

## Inputs / Outputs

- Inputs:
  - `CLAUDE.md` `## Coverage Thresholds` lines (read by the CI threshold step at run time).
  - `poetry.lock` and `pyproject.toml` (lock check, cache key, dependency install).
  - `artifacts/python/coverage.json` produced by the pytest step.
  - `.github/dependabot.yml` (validated by `check-jsonschema` in CI; read by Dependabot only from the default branch).
- Outputs:
  - Check runs `Workflow lint`, `quality-checks7 / Python 3.13 static`, `quality-checks7 / Code Quality & Tests (3.13)`, `CI full run`, `CI Required Gate`, and `Dev container build` (the last only on `.devcontainer/` changes or dispatch).
  - Artifact `python-coverage` (`coverage.xml`, `artifacts/python/coverage.json`, `artifacts/python/lcov.info`).
  - After owner activation: one Dependabot pull request per scheduled run of `all-dependencies`, into `main`, labelled `dependencies`.
- Config keys and defaults: `POETRY_VERSION: "2.5.1"`, `POETRY_VIRTUALENVS_IN_PROJECT: "true"`, `PIP_DISABLE_PIP_VERSION_CHECK: "1"`, `PYTHONUNBUFFERED: "1"`; `ACTIONLINT_VERSION: "1.7.12"`; `check-jsonschema==0.40.0`; `@devcontainers/cli@0.91.0`; default `run` shell `bash`.
- Versioning or backward-compatibility constraints: the harness-read check names, step name, workflow name, and `pull_request` branches are unchanged. New check names are additions only.

## API / CLI Surface

No application API or CLI changes. Commands used for local validation (from the repository root):

- `actionlint` — expected exit 0.
- `uvx --from check-jsonschema==0.40.0 check-jsonschema --builtin-schema vendor.dependabot .github/dependabot.yml` — expected exit 0.
- `sh <SCRATCH>/check-sha-pins.sh` containing the pin-check pipeline of the CI step — expected exit 0.
- `env -u VIRTUAL_ENV poetry check --lock` — expected exit 0.
- `gh api repos/<owner>/<action>/commits/<tag> --jq .sha` — expected output equal to the pinned SHA.

The development host has `actionlint` and `uvx`; it has neither `pipx` nor `go`. CI installs `actionlint` with `go install` and runs `check-jsonschema` through `pipx run` on `ubuntu-latest`, where both tools are part of the runner image. A local `actionlint` run without `shellcheck` skips the shell checks that CI performs.

Contracts and validation rules:

- Pin form: `uses: <owner>/<repo>[/<path>]@<40 lowercase hex> # v<major>[.<minor>[.<patch>]]`, comment on the same line.
- Threshold form in `CLAUDE.md`: `- Line coverage >= NN%` and `- Branch coverage >= NN%` at the start of a line (`NN` may have a decimal part). Any other form fails the CI step closed.

## Data & State

- Data transformations and invariants: the CI threshold step derives line and branch percentages from `coverage.json` totals (`covered_lines / num_statements`, `covered_branches / num_branches`, 100% when the denominator is 0) and compares them with the `CLAUDE.md` values. `CLAUDE.md` is the only stored copy of the thresholds.
- Caching or persistence details: `actions/cache` on `.venv` with key `venv-${{ runner.os }}-py${{ steps.setup-python.outputs.python-version }}-${{ hashFiles('poetry.lock') }}`. Including the resolved Python patch version prevents restoring a virtualenv built for an earlier interpreter.
- Migration or backfill requirements: none. Dependabot activation is an owner action outside this feature.

## Constraints & Risks

- The harness gates read the workflow and check names; they must not change. Moving the threshold step to the static job or wrapping jobs in reusable workflows would produce a review mismatch (research `## Pre-Mortem`).
- The default branch is `master` while the trunk is `main`. Dependabot reads its configuration only from the default branch, and scheduled and dispatched workflows run only from the default branch. This feature does not change `master` or the default-branch setting; the Dependabot configuration stays inert until the owner activates it.
- Coverage margin: the last green run measured 64.29% line against 64% and 44.13% branch against 44%. A runner image change could cross a threshold. The plan records the `Phase 0 baseline` totals and compares them with the CI step output; thresholds are not changed in this feature.
- CI-only risks: `go` missing from `PATH` on `ubuntu-latest` (fallback: the release asset `actionlint_1.7.12_linux_amd64.tar.gz` verified against the published checksum file), `shellcheck` findings in `run:` blocks, `check-jsonschema` rejecting the file, and the `jq` filter in the gate. Failures are handled through the remediation loop.
- Support of `pre-commit` and `devcontainers` inside a multi-ecosystem group is accepted by the schema but not confirmed by GitHub documentation; a configuration error after activation is handled in the activation follow-up.
- Later work adds a Node and TypeScript leg; the job structure admits it as a new top-level job without renaming checks.

### Non-goals

- No production or test module change (`quicken_helper/`, `tests/`).
- No change to any path listed in `.push-down-manifest.json`.
- No coverage threshold change.
- No change to `master`, the default-branch setting, rulesets, secrets, or repository security settings (including the dependency graph and Dependabot security updates).
- No `Dependency review` job, no combining workflow, no `schedule` trigger, no change-scope job.
- No Node or TypeScript job.
- No change to `.devcontainer/`.

## Implementation Strategy

- Implementation scope:
  - Replace `.github/workflows/ci.yml` with the research Q2 proposal as amended in `## Behavior`.
  - Add `.github/dependabot.yml` (research Q3).
  - Replace `.github/workflows/devcontainer-ci.yml` with the research Q5 proposal.
  - Edit the `pythonPlatform` comment in `pyproject.toml`, `## Trunk and CI` in `CLAUDE.md`, and `docs/developer-tooling.md`.
  - Fill in the `.dev/potential/` entries `dependabot-activation-default-branch` and `dependency-review-job` (created by the orchestrator through the MCP tool).
  - Record local validation evidence under `evidence/qa-gates/`, the deviation records under `evidence/other/`, and the CI run under `evidence/qa-gates/ci-run.<timestamp>.md`.
- New classes/functions/commands: none in the application. The threshold parser is inline Python in the workflow step; the pin check is an inline shell pipeline.
- Dependency changes: none to `pyproject.toml` or `poetry.lock`. `actionlint` and `check-jsonschema` are fetched in CI at pinned versions and are not project dependencies.
- Logging/telemetry: the threshold step and the gate step print their inputs and results to the job log.
- Rollout plan: the CI changes take effect on the feature pull request. Dependabot takes effect after owner activation on the default branch. Rollback is a revert of the workflow and configuration files.

## Definition of Done

- [ ] Acceptance criteria documented and mapped to tests or demos
- [ ] Behavior matches acceptance criteria in all documented environments
- [ ] Tests updated/added (unit/integration as applicable) — not applicable: no production or test module changes; workflow behavior is verified by the CI run on the pull-request head
- [ ] Edge cases and error handling covered by tests — the fail-closed threshold parsing and the gate's non-success handling are verified by file-content check and the CI run
- [ ] Docs updated (`CLAUDE.md`, `docs/developer-tooling.md`, `.dev/potential/` follow-ups)
- [ ] Telemetry/logging added or updated (if applicable) — job-log output of the threshold and gate steps
- [ ] Toolchain pass completed (format → lint → type-check → test) on the feature head, with results unchanged from the `Phase 0 baseline`

## Seeded Test Conditions (from potential)
- [ ] Workflow lint on every workflow file (AC-3, AC-4)
- [ ] CI run on the pull-request head (AC-31, AC-32)
- [ ] Dependabot configuration validation (AC-17, AC-18)
- [ ] A dry run or first run of the combining mechanism, if one is added — not applicable: no combining mechanism is added; the first grouped Dependabot pull request is an owner follow-up (AC-20)
