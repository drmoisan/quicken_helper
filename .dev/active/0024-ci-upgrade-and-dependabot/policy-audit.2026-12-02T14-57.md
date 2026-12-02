# Policy Compliance Audit: CI Upgrade and Dependabot (Issue #24)

---

**Audit Date:** 2026-12-02  
**Code Under Test:** merge base `bae53ceae864a79bf55cc52921b126c4b7af3856` of the base branch `origin/main` and reviewed head `3ee6751886d19ccd56be3e7a5ef97e3880f9190c` (branch `feature/ci-upgrade-and-dependabot-24`, pull request #25); the diff between them lists the changed files

**Coverage Metrics by Language:**

| Language | Files Changed | Tests | Test Result | Baseline Coverage | Post-Change Coverage | New Code Coverage |
|----------|--------------|-------|-------------|-------------------|---------------------|-------------------|
| Python (`.py`) | 0 files | 417 tests | ✅ 417 pass, 0 fail | 64.29% lines, 44.13% branches | 64.29% lines, 44.13% branches | N/A - no Python file changed |
| YAML (GitHub Actions workflows, Dependabot config) | 3 files | N/A (no unit-test framework; verified by actionlint, schema check, and CI run) | ✅ actionlint exit 0; schema check exit 0; CI run 46907775422 success | N/A (not a coverage language) | N/A (not a coverage language) | N/A |
| TOML (`pyproject.toml`, comment-only) | 1 file | N/A | ✅ Black, Ruff, Pyright, `poetry check --lock` unchanged | N/A (config file) | N/A (config file) | N/A |
| Markdown (`CLAUDE.md`, `docs/developer-tooling.md`, feature folder) | 48 files | N/A | N/A (documentation) | N/A | N/A | N/A |

### Coverage Evidence Checklist

- TypeScript baseline coverage artifact: N/A - out of scope (no TypeScript file in the branch diff)
- TypeScript post-change coverage artifact: N/A - out of scope (no TypeScript file in the branch diff)
- PowerShell baseline coverage artifact: N/A - out of scope (no PowerShell file in the branch diff)
- PowerShell post-change coverage artifact: N/A - out of scope (no PowerShell file in the branch diff)
- Python baseline coverage artifact: `.dev/active/0024-ci-upgrade-and-dependabot/evidence/baseline/pytest-coverage-baseline.2026-12-02T14-35.md`
- Python post-change coverage artifact: `.dev/active/0024-ci-upgrade-and-dependabot/evidence/qa-gates/final-qc-pytest.2026-12-02T14-47.md`
- Per-language comparison summary: `.dev/active/0024-ci-upgrade-and-dependabot/evidence/qa-gates/coverage-comparison.2026-12-02T14-47.md` and section 1.2.1 below

Baseline coverage is read from the plan's `Phase 0 baseline` artifact, one run of the language's gate.

**CI-proven checks:** Format, lint, and type-check results are read from the final-QC static artifact and are not re-run during the review. Each CI check the review relies on is recorded in `## CI Cross-check`.

---

## Executive Summary

The branch replaces `.github/workflows/ci.yml` with a five-job workflow (workflow lint, Linux static checks, Windows tests with coverage, full-run marker, required gate), hardens `.github/workflows/devcontainer-ci.yml`, adds `.github/dependabot.yml` with one multi-ecosystem group, removes the second copy of the coverage thresholds from the workflow (the threshold step now reads `CLAUDE.md`), corrects the `pythonPlatform` comment in `pyproject.toml`, and updates `CLAUDE.md` and `docs/developer-tooling.md`. No file under `quicken_helper/` or `tests/` changed, and no path of `.push-down-manifest.json` changed.

**Policy documents evaluated:**
- ✅ `.claude/rules/general-code-change.md`
- ✅ `.claude/rules/general-unit-test.md`
- ✅ `.claude/rules/quality-tiers.md` (not adopted: `quality-tiers.yml` is absent; tier classification not applicable)
- ✅ `.claude/rules/ci-workflows.md` (no `pwsh` step in the diff; the epic integration-branch trigger `"epic/**"` is present)
- ✅ `.claude/skills/feature-review-workflow/SKILL.md` policy rule `modified-workflow-needs-green-run`

**Language-specific policies evaluated:**
- N/A `python.md` + `python-suppressions.md` (no `.py` file in the branch diff)
- N/A `powershell.md` (no PowerShell file in the branch diff)
- N/A Bash: shfmt + shellcheck + bats (no `.sh` or `.bats` file in the diff; the inline `run:` blocks were checked by actionlint with shellcheck on CI and locally)
- N/A JSON: no JSON file in the diff

Toolchain results: the final-QC static artifact records Black, Ruff, Pyright, and `poetry check --lock` with exit 0 and results unchanged from the `Phase 0 baseline`; the final pytest gate records 417 passed with repository-wide coverage 64.29% line and 44.13% branch, identical to the baseline. The pull-request CI run 46907775422 at the reviewed head concluded `success` with all five checks passing; the reviewer confirmed this with `gh pr checks 25` and `gh run view 46907775422`.

**Temporary artifacts cleanup:**
- ✅ No temporary or one-time script was added to the repository; the executor's helper scripts lived in the session scratch directory (evidence names them as `SCRATCH/...`).
- ✅ No ongoing tooling script was added.
- Scripts created during development: scratch-only; none in the branch diff.

---

## Rejected Scope Narrowing

None. The delegation prompt stated facts (no `.py` file changed; coverage figures) and did not narrow the audit scope. The audit covers the full branch diff against `origin/main`.

---

## 1. General Unit Test Policy Compliance

### 1.1 Core Principles

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Independence** - Tests run in any order | N/A | No test file was added or changed (`git diff --name-only bae53ce...HEAD -- tests` prints nothing). The existing suite ran under `pytest -n auto` with 417 passed. |
| **Isolation** - Each test targets single behavior | N/A | No test changes. |
| **Fast Execution** - Tests complete quickly | ✅ PASS | CI log: `417 passed in 12.19s`; final-QC launcher run 23 s. |
| **Determinism** - Consistent results | ✅ PASS | Baseline and final runs both 417 passed with identical per-file coverage (`coverage-comparison.2026-12-02T14-47.md`). |
| **Readability & Maintainability** - Clear structure | N/A | No test changes. |

### 1.2 Coverage and Scenarios

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Baseline Coverage Documented** | ✅ PASS | **Baseline:** 64.29% lines (2789/4338), 44.13% branches (594/1346)<br>**Command:** `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov --cov-branch`<br>**Artifact:** `evidence/baseline/pytest-coverage-baseline.2026-12-02T14-35.md`<br>**Timestamp:** 2026-12-02 14:35 |
| **No Coverage Regression** | ✅ PASS | **Post-change coverage:** 64.29% lines, 44.13% branches (final gate run)<br>**Change:** +0.00% lines, +0.00% branches<br>**Status:** No regression; per-file table for 80 files identical |
| **Changed Files Meet Thresholds** | N/A | No production file changed. Repository-wide totals meet the `CLAUDE.md` thresholds (line 64%, branch 44%), which govern under the threshold precedence. |
| **New Code Coverage ≥90%** | N/A | No new or modified code file in a coverage language. |
| **Comprehensive Coverage** | N/A | No new code. |
| **Positive Flows** - Valid inputs | N/A | No new code. Workflow positive path exercised by CI run 46907775422. |
| **Negative Flows** - Invalid inputs | N/A | No new code. The fail-closed paths of the threshold parser and the gate are verified by file-content inspection only (see code review). |
| **Edge Cases** - Boundary conditions | N/A | No new code. |
| **Error Handling** - Error paths | N/A | No new code. |
| **Concurrency** - If applicable | N/A | Not applicable to test code; workflow `concurrency` reviewed in the code review. |
| **State Transitions** - If applicable | N/A | Not applicable. |

### 1.2.1 Per-Language Coverage Comparison

- Python (`.py`): Baseline: 64.29% lines / 44.13% branches (from the `Phase 0 baseline` artifact) -> Post-change: 64.29% lines / 44.13% branches. Change: +0.00% lines / +0.00% branches. New/changed-code coverage: `N/A - out of scope` (zero `.py` files changed on the branch). Governing thresholds: 64% line and 44% branch (root `CLAUDE.md` lines 11-12, governing under the threshold precedence rule). Disposition: PASS. Evidence: `evidence/baseline/pytest-coverage-baseline.2026-12-02T14-35.md`, `evidence/qa-gates/final-qc-pytest.2026-12-02T14-47.md`, `evidence/qa-gates/coverage-comparison.2026-12-02T14-47.md`, CI run 46907775422 step `Enforce Python coverage thresholds`.
- TypeScript, PowerShell, C#: zero changed files on the branch; no coverage verdict required.

### 1.3 Test Structure and Diagnostics

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Clear Failure Messages** | ✅ PASS | The threshold step prints each measured value with its threshold and source and names the required line form when a threshold line is missing; the gate step prints every needed job result and the list of unsuccessful jobs (`.github/workflows/ci.yml` lines 156-172, 206-213). |
| **Arrange-Act-Assert Pattern** | N/A | No test changes. |
| **Document Intent** | N/A | No test changes. |

### 1.4 External Dependencies and Environment

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Avoid External Dependencies** | N/A | No test changes. |
| **Use Mocks/Stubs** | N/A | No test changes. |
| **Environment Stability** | ✅ PASS | No temporary files introduced in tests; tool versions in CI pinned (`POETRY_VERSION` 2.5.1, actionlint 1.7.12, check-jsonschema 0.40.0, `@devcontainers/cli@0.91.0`). |

### 1.5 Policy Audit Requirement

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Pre-submission Review** | ✅ PASS | This document is the required policy audit for pull request #25. |

---

## 2. General Code Change Policy Compliance

### 2.1 Before Making Changes

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Clarify the objective** | ✅ PASS | `issue.md`, `spec.md` (AC-1 to AC-32), `user-story.md` (US-1 to US-12). |
| **Read existing change plans** | ✅ PASS | Research file `research/2026-12-02T14-05-ci-upgrade-and-dependabot-research.md`; plan `plan.2026-12-02T08-57.md` with preflight records. |
| **Document the plan** | ✅ PASS | `plan.2026-12-02T08-57.md`; task-check evidence under `evidence/other/task-check.*.md`. |

### 2.2 Design Principles

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Simplicity first** | ✅ PASS | Top-level jobs only, inline shell and Python, no reusable workflow or combining workflow. |
| **Reusability** | ✅ PASS | `POETRY_VERSION` and `defaults.run.shell` hoisted to workflow level; gate evaluates `toJSON(needs)` so a new job needs only a `needs:` entry. |
| **Extensibility** | ✅ PASS | A later Node/TypeScript leg is a new top-level job appended to `needs:` (spec `## Behavior`). |
| **Separation of concerns** | ✅ PASS | Static checks on Linux, tests on Windows, workflow lint separate. |

### 2.3 Module & File Structure

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Cohesive modules** | ✅ PASS | One workflow per purpose; one Dependabot file. |
| **At or below the 800-line hard limit** | ✅ PASS | No covered file (`.py`, `.ps1`, `.psm1`, `.ts`, `.tsx`, `.js`, `.cjs`, `.mjs`, `.cs`, `.sh`, `.bats`) in the branch diff. `config/file-size-baseline.json` is absent and not changed. No file at or above 700 lines among covered files. |
| **Public vs internal** | ✅ PASS | Harness-read names unchanged: workflow `CI`, checks `quality-checks7 / Code Quality & Tests (3.13)`, `CI full run`, `CI Required Gate`, step `Enforce Python coverage thresholds`. |
| **No circular dependencies** | ✅ PASS | Job graph: three independent jobs -> `full-run-marker` -> `ci-required-gate`; acyclic (actionlint validates `needs`). |

### 2.4 Naming, Docs, and Comments

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Descriptive names** | ✅ PASS | Every step and job has a `name:`. |
| **Docs/docstrings** | ✅ PASS | `CLAUDE.md` `## Trunk and CI` and `docs/developer-tooling.md` `## Continuous Integration and Dependabot` updated. |
| **Comment why, not what** | ✅ PASS | Comments explain the Windows runner, the concurrency choice, and the single threshold source. The concurrency comment overstates completion of push runs (non-blocking; see code review). |

### 2.5 After Making Changes - Toolchain Execution

| Requirement | Status | Evidence |
|------------|--------|----------|
| **1. Formatting** | ✅ PASS | **Command:** `env -u VIRTUAL_ENV poetry run black --check .`<br>**Result:** 121 files unchanged (`final-qc-python-static.2026-12-02T14-46.md`); CI `quality-checks7 / Python 3.13 static` pass |
| **2. Linting** | ✅ PASS | **Command:** `env -u VIRTUAL_ENV poetry run ruff check --no-fix`; `actionlint`<br>**Result:** 0 findings each (`final-qc-python-static.*`, `final-qc-workflow-static.2026-12-02T14-46.md`); CI `Workflow lint` pass |
| **3. Type checking** | ✅ PASS | **Command:** `env -u VIRTUAL_ENV poetry run pyright`<br>**Result:** 0 errors, 0 warnings |
| **4. Testing** | ✅ PASS | **Command:** `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov --cov-branch`<br>**Result:** 417 passed |
| **Full toolchain loop** | ✅ PASS | One clean pass recorded in the final-QC artifacts; stage 7 (integration) runs in CI and CI is green. Architecture-boundary and contract stages are not defined for this repository. |
| **Explicit reporting** | ✅ PASS | Commands and results recorded under `evidence/qa-gates/`. |

### 2.6 Summarize and Document

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Summarize changes** | ✅ PASS | Commit `3ee6751` message and pull request #25. |
| **Design choices explained** | ✅ PASS | Spec `### Deviations from the research proposal`. |
| **Update supporting documents** | ✅ PASS | `CLAUDE.md`, `docs/developer-tooling.md`, `.dev/potential/2026-12-02-dependabot-activation-default-branch.md`, `.dev/potential/2026-12-02-dependency-review-job.md`. |
| **Provide next steps** | ✅ PASS | Owner activation of Dependabot and the dependency-review job are recorded as `.dev/potential/` follow-ups. |

---

## 3. Language-Specific Code Change Policy Compliance

### Section 3A: Python Code Change Policy Compliance (if applicable)

Not applicable: zero `.py` files changed on the branch. The Python toolchain was still run at final QC because `pyproject.toml` changed (comment only).

#### 3A.1 Tooling & Baseline

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Formatting with Black** | ✅ PASS | **Command:** `poetry run black --check .`<br>**Result:** unchanged from baseline |
| **Linting with Ruff** | ✅ PASS | **Command:** `poetry run ruff check --no-fix`<br>**Result:** `All checks passed!` |
| **Type checking with Pyright** | ✅ PASS | **Command:** `poetry run pyright`<br>**Result:** 0 errors |
| **Testing with Pytest** | ✅ PASS | **Command:** `poetry run pytest -n auto` (through the launcher)<br>**Result:** 417 passed |

#### 3A.2 Python Design & Typing

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Strong typing** | N/A | No Python module changed. The inline threshold script in `ci.yml` annotates its one function (`threshold(metric: str) -> float`). |
| **Dataclasses for value objects** | N/A | No Python module changed. |
| **Protocols/ABCs for interfaces** | N/A | No Python module changed. |
| **Avoid utility classes** | N/A | No Python module changed. |

#### 3A.3 Python Error Handling

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Specific exceptions** | N/A | No Python module changed. |
| **Logging over print** | N/A | The inline CI script prints to the job log by design. |
| **Invariants at construction** | N/A | No Python module changed. |

### Section 3E: GitHub Actions Workflow Compliance (`.claude/rules/ci-workflows.md`)

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Deliberately-failing nested `pwsh` command pattern** | N/A | No step uses `shell: pwsh`; the workflow default shell is `bash`. |
| **Epic integration-branch trigger** | ✅ PASS | `ci.yml` line 7: `branches: [main, "epic/**"]`. |
| **Least privilege** | ✅ PASS | Workflow-level `permissions: contents: read` in both workflows; no `write`; `persist-credentials: false` on every checkout. |
| **SHA-pinned actions** | ✅ PASS | All 9 `uses:` lines pinned; SHAs re-verified by the reviewer with `gh api repos/<action>/commits/<tag> --jq .sha`. |
| **modified-workflow-needs-green-run** | ✅ PASS | Green `CI` `pull_request` run 46907775422 with head SHA `3ee6751886d19ccd56be3e7a5ef97e3880f9190c`, equal to the reviewed head (condition (a)). Later commits that add only feature-folder evidence or AC check-offs fall under condition (b); the orchestrator's S9 CI green gate remains responsible for `ci_gate.conclusion == "success"` with `ci_gate.head_sha` equal to the final PR head before DONE. `Dev Container CI` was not run (no `.devcontainer/` change; no dispatch on the default branch); recorded as the non-blocking deviation `evidence/other/deviation-devcontainer-ci-unexercised.2026-12-02T14-50.md`. |

---

## 4. Language-Specific Unit Test Policy Compliance

### Section 4A: Python Unit Test Policy Compliance (if applicable)

Not applicable for new tests: no test file changed. Existing-suite results are recorded.

#### 4A.1 Framework and Scope

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Use Pytest** | ✅ PASS | Pytest through the launcher and in CI. |
| **Coverage expectation** | ✅ PASS | Repository-wide total from CI step `Enforce Python coverage thresholds`: 64.29% line (threshold 64%), 44.13% branch (threshold 44%), thresholds from `CLAUDE.md`. Recorded in `## CI Cross-check`. |

#### 4A.2 Test Style and Structure

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Focused unit tests** | N/A | No test changes. |
| **Mocking sparingly** | N/A | No test changes. |
| **Organization** | N/A | No test changes. |

#### 4A.3 Naming and Readability

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Naming conventions** | N/A | No test changes. |
| **Docstrings/comments** | N/A | No test changes. |

#### 4A.4 Running the Toolchain

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Use Pytest** | ✅ PASS | **Command:** `poetry run pytest -n auto -m "not integration and not golden" --cov --cov-branch` (CI)<br>**Result:** 417 passed |
| **No Alternative Test Runners** | ✅ PASS | Only pytest. |

---

## 5. Test Coverage Detail

### Existing Python suite (417 tests)

| Test Name | Scenario Type | Lines Covered | Status |
|-----------|--------------|---------------|--------|
| Full existing suite (no test added or changed) | Positive/Negative/Edge Case/Error Handling | 2789/4338 statements | ✅ |

**Coverage:** 64.29% line, 44.13% branch repository-wide.

**Not covered:** No new code exists to cover. The workflow `run:` logic (threshold parser, gate, pin check) has no unit tests; it is verified by actionlint, local execution of the pin check, and the CI run.

---

## 6. Test Execution Metrics

| Metric | Value | Status |
|--------|-------|--------|
| Total Tests | 417 | ✅ |
| Tests Passed | 417 (100%) | ✅ |
| Tests Failed | 0 | ✅ |
| Execution Time | 12.19s total (CI) | ✅ Fast |
| Average Time per Test | about 29ms | ✅ Fast |
| Discovery Time | not recorded | ✅ |
| Functions/Classes Tested | N/A (no new functions) | ✅ |
| Test File Size | N/A (no test file changed) | ✅ PASS |
| Code Coverage (if applicable) | 64.29% lines, 44.13% branches | ✅ |

---

## 7. Code Quality Checks

**For Python:**

| Check | Command | Result | Status |
|-------|---------|--------|--------|
| Black Formatting | `poetry run black --check .` | 121 files unchanged | ✅ |
| Ruff Linting | `poetry run ruff check --no-fix` | All checks passed | ✅ |
| Pyright Type Checking | `poetry run pyright` | 0 errors, 0 warnings | ✅ |
| Pytest Tests | `poetry run pytest -n auto` | 417 passed | ✅ |
| Lock consistency | `poetry check --lock` | exit 0 (pre-existing `[project.dependencies]` warning) | ✅ |

**For workflows and Dependabot:**

| Check | Command | Result | Status |
|-------|---------|--------|--------|
| actionlint | `actionlint` (with shellcheck on PATH) | exit 0, 0 findings | ✅ |
| SHA-pin check | pipeline of step `Require commit-SHA pinned actions` | exit 0; reviewer re-ran the grep pair, no unpinned line | ✅ |
| Dependabot schema | `uvx --from check-jsonschema==0.40.0 check-jsonschema --builtin-schema vendor.dependabot .github/dependabot.yml` | `ok -- validation done` | ✅ |

**Notes:**
The `poetry check --lock` warning about `[project.dependencies]` is pre-existing and identical at baseline.

---

## CI Cross-check

| Check | Claimed outcome | Claimed figure | Head | Source |
|-------|-----------------|----------------|------|--------|
| Workflow lint | pass | actionlint 0 findings; pin check pass; schema `ok -- validation done` | 3ee6751886d19ccd56be3e7a5ef97e3880f9190c | `evidence/qa-gates/final-qc-workflow-static.2026-12-02T14-46.md`; `evidence/qa-gates/ci-run.2026-12-02T14-54.md`; CI run 46907775422 |
| quality-checks7 / Python 3.13 static | pass | Black, Ruff, Pyright 0 findings; `poetry check --lock` exit 0 | 3ee6751886d19ccd56be3e7a5ef97e3880f9190c | `evidence/qa-gates/final-qc-python-static.2026-12-02T14-46.md`; CI run 46907775422 |
| quality-checks7 / Code Quality & Tests (3.13) | pass | 417 passed; Line coverage 64.29% (threshold 64% from CLAUDE.md); Branch coverage 44.13% (threshold 44% from CLAUDE.md) | 3ee6751886d19ccd56be3e7a5ef97e3880f9190c | `evidence/qa-gates/final-qc-pytest.2026-12-02T14-47.md`; `evidence/qa-gates/ci-run.2026-12-02T14-54.md`; CI run 46907775422 log |
| Enforce Python coverage thresholds (step) | pass | line 64.29% >= 64%; branch 44.13% >= 44% | 3ee6751886d19ccd56be3e7a5ef97e3880f9190c | CI run 46907775422 log, read by the reviewer with `gh run view 46907775422 --log` |
| CI full run | pass | N/A | 3ee6751886d19ccd56be3e7a5ef97e3880f9190c | `gh pr checks 25` |
| CI Required Gate | pass | all four needs `success` | 3ee6751886d19ccd56be3e7a5ef97e3880f9190c | `gh pr checks 25`; gate log lines `workflow-lint: success` to `full-run-marker: success` |

---

## Evidence Location Compliance

- `git diff --name-only bae53ce...3ee6751` lists no path under `artifacts/baselines/`, `artifacts/qa/`, `artifacts/evidence/`, or `artifacts/coverage/`. All feature evidence is under `.dev/active/0024-ci-upgrade-and-dependabot/evidence/<kind>/`.
- `validate_evidence_locations.py --root .` could not run: the repository has no `scripts/` directory. The manual diff scan above replaces it. Verdict: PASS.
- The CI coverage outputs `artifacts/python/*` are runner-local CI outputs uploaded as an artifact, not committed evidence.

## Documentation Surface Check

`docs/documentation-estate/docs-profile.json` is absent on the branch head; the check is not applicable and produces no finding.

## Vendored Push-Down Exemptions

No `vendored-coverage-exemptions.json` beside the coverage output and no change to `.push-down-manifest.json`. No hand-written coverage exclusion was added (`pyproject.toml` diff is comment-only). Verdict: PASS. `validate_push_down_integration` verdict `pass` at the reviewed head (`evidence/qa-gates/push-down-validation.2026-12-02T14-54.md`).

---

## 8. Gaps and Exceptions

### Identified Gaps

- No blocking gap.
- `evidence/qa-gates/ci-run.2026-12-02T14-54.md` and `evidence/qa-gates/push-down-validation.2026-12-02T14-54.md` exist in the working tree but are not committed at the reviewed head. They must be committed with the AC check-offs; the S9 gate then re-verifies CI on the new head.
- `Dev Container CI` has not run; recorded as a non-blocking deviation (AC-22).
- Dependabot configuration is inert until the owner changes the default branch to `main` or merges the file into `master`; recorded as a non-blocking deviation and `.dev/potential/` follow-up.

### Approved Exceptions

- Dependency-review job omitted (dependency graph returns 404); recorded in spec `### Deviations from the research proposal` and `.dev/potential/2026-12-02-dependency-review-job.md`.

### Removed/Skipped Tests

**None.** No test was removed or skipped.

---

## 9. Summary of Changes

The branch upgrades the `CI` workflow (SHA-pinned actions, workflow lint, static/test split, concurrency, timeouts, single-source coverage thresholds, `toJSON(needs)` gate), hardens the dev container workflow, and adds a single-group Dependabot configuration with documentation.

---

## 10. Compliance Verdict

### Overall Status: ✅ FULLY COMPLIANT

No blocking finding. All required baseline, QA, coverage, and coverage-comparison artifacts exist; CI at the reviewed head is green on all five checks.

---

### Policy-by-Policy Summary

#### General Code Change Policy (Section 2)
- ✅ Before Making Changes: spec, research, and plan present
- ✅ Design Principles: top-level jobs, no reusable workflow, extensible gate
- ✅ Module & File Structure: no covered file in the diff
- ✅ Naming, Docs, Comments: documentation updated; one comment overstated (non-blocking)
- ✅ Toolchain Execution: one clean pass; CI green
- ✅ Summarize & Document: follow-ups recorded

#### Language-Specific Code Change Policy (Section 3)

**For Python:**
- ✅ Tooling & Baseline: unchanged from baseline
- N/A Python Design & Typing: no Python module changed
- N/A Error Handling: no Python module changed

#### General Unit Test Policy (Section 1)
- N/A Core Principles: no test changes
- ✅ Coverage & Scenarios: no regression; thresholds met
- ✅ Test Structure: CI step diagnostics clear
- N/A External Dependencies: no test changes
- ✅ Policy Audit: this document

#### Language-Specific Unit Test Policy (Section 4)

**For Python:**
- ✅ Framework & Scope: pytest; thresholds met
- N/A Test Style & Structure: no test changes
- N/A Naming & Readability: no test changes
- ✅ Toolchain: pytest only

---

### Metrics Summary

- ✅ 417/417 tests passing (100%)
- ✅ 64.29% line coverage, 44.13% branch coverage (thresholds 64% and 44% from `CLAUDE.md`)
- ✅ All code quality checks passing locally and in CI
- ✅ Test execution time: 12.19 seconds in CI

---

### Recommendation

**Ready for merge**, after the two uncommitted evidence files and the AC check-offs are committed and the S9 CI green gate confirms the final head.

---

## Appendix A: Test Inventory

### Complete Test List

No test was added or changed. The existing suite of 417 tests under `tests/` ran unchanged (see `evidence/qa-gates/final-qc-pytest.2026-12-02T14-47.md`).

---

## Appendix B: Toolchain Commands Reference

**For Python:**
```bash
env -u VIRTUAL_ENV poetry run black --check .
env -u VIRTUAL_ENV poetry run ruff check --no-fix
env -u VIRTUAL_ENV poetry run pyright
env -u VIRTUAL_ENV poetry check --lock
env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov --cov-branch --cov-report=term-missing
```

**For workflows and Dependabot:**
```bash
actionlint
uvx --from check-jsonschema==0.40.0 check-jsonschema --builtin-schema vendor.dependabot .github/dependabot.yml
grep -nE '^[[:space:]]*(-[[:space:]]+)?uses:[[:space:]]*[^.[:space:]]' .github/workflows/*.yml | grep -vE 'uses:[[:space:]]*[^[:space:]]+@[0-9a-f]{40}[[:space:]]+#[[:space:]]*v[0-9]+(\.[0-9]+)*[[:space:]]*$'
gh api repos/actions/checkout/commits/v7.0.1 --jq .sha
gh api repos/actions/setup-python/commits/v7.1.0 --jq .sha
gh api repos/actions/cache/commits/v6.1.0 --jq .sha
gh api repos/actions/upload-artifact/commits/v7.0.2 --jq .sha
```

**Reviewer verification commands:**
```bash
gh pr checks 25
gh run view 46907775422 --json headSha,event,conclusion,workflowName,status
gh run view 46907775422 --log
git diff --name-only bae53ceae864a79bf55cc52921b126c4b7af3856...HEAD -- quicken_helper tests
git diff --name-only bae53ceae864a79bf55cc52921b126c4b7af3856...HEAD -- .push-down-manifest.json
git rev-parse origin/master
```

---

**Audit Completed By:** feature-review agent  
**Audit Date:** 2026-12-02  
**Policy Version:** Current (as of audit date)
