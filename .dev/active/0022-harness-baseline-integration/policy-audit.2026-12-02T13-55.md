# Policy Compliance Audit: harness-baseline-integration (Issue #22)

---

**Audit Date:** 2026-12-02  
**Code Under Test:** merge base `6185eaef8089655a6176225b5fadd6885dd9f9c4` of the base branch `main` (`origin/main`) and reviewed head `ea25f841d31a4633cb3d2a1f94752472e77f07b4` (branch `feature/harness-baseline-integration-22`); the diff between them lists the changed files. Re-review: the earlier review (`policy-audit.2026-12-02T13-41.md`) covered head `a25b5307f871121660917c273fede2383ec1a688`; the delta `a25b530..ea25f84` (commits `af025ab`, `ea25f84`) was inspected in full and the earlier conclusions were re-confirmed for the unchanged part.

**Coverage Metrics by Language:**

| Language | Files Changed | Tests | Test Result | Baseline Coverage | Post-Change Coverage | New Code Coverage |
|----------|--------------|-------|-------------|-------------------|---------------------|-------------------|
| Python (`.py`) | 0 files (configuration that governs Python changed: `pyproject.toml`, `poetry.lock`, `pytest.ini` deleted) | 417 tests | PASS - 417 pass, 0 fail (local final QC and CI run 46894957101) | 64.29% lines (2789/4338), 44.13% branches (594/1346) | 64.29% lines, 44.13% branches (local final QC; CI at reviewed head reports the same figures) | N/A - no production or test `.py` file changed |
| PowerShell | 0 files | N/A | N/A | N/A - zero changed files | N/A - zero changed files | N/A |
| TypeScript | 0 source files (`.claude/rules/typescript*.md` and `.claude/agents/typescript-engineer.md` are Markdown) | N/A | N/A | N/A - zero changed files | N/A - zero changed files | N/A |
| Bash | 0 files | N/A | N/A | N/A | N/A | N/A |
| JSON | 2 files (`.push-down-manifest.json`, `artifacts/claude-customizations/push-down-20261202T125222Z.json`) | N/A | N/A - push-down owned; `validate_push_down_integration` verdict pass at the reviewed head | N/A (config files) | N/A (config files) | N/A |
| YAML (workflows) | 2 files (`.github/workflows/ci.yml`, `.github/workflows/devcontainer-ci.yml`) | N/A | Green `CI` run 46894957101 on the reviewed head | N/A | N/A | N/A |
| TOML | 1 file (`pyproject.toml`) | N/A | `poetry check --lock` exit 0; CI install and Pyright steps success | N/A | N/A | N/A |

### Coverage Evidence Checklist

- Python baseline coverage artifact: `.dev/active/0022-harness-baseline-integration/evidence/baseline/pytest-coverage-baseline.2026-12-02T13-20.md`
- Python post-change coverage artifact: `.dev/active/0022-harness-baseline-integration/evidence/qa-gates/final-qc-pytest.2026-12-02T13-31.md` (local report `artifacts/python/lcov.info`, `artifacts/python/coverage.json`); CI confirmation in `.dev/active/0022-harness-baseline-integration/evidence/qa-gates/ci-run.2026-12-02T13-48.md`
- TypeScript baseline coverage artifact: `N/A - out of scope` (zero changed TypeScript source files)
- TypeScript post-change coverage artifact: `N/A - out of scope`
- PowerShell baseline coverage artifact: `N/A - out of scope` (zero changed PowerShell files)
- PowerShell post-change coverage artifact: `N/A - out of scope`
- Per-language comparison summary: `.dev/active/0022-harness-baseline-integration/evidence/qa-gates/coverage-comparison.2026-12-02T13-32.md` and section 1.2.1 below

Baseline coverage is read from the plan's `Phase 0 baseline` artifact (`pytest-coverage-baseline.2026-12-02T13-20.md`), one run of the Python gate.

**CI-proven checks:** Format, lint, type-check, test, and coverage-threshold results are read from the final-QC artifacts and from CI run 46894957101 at the reviewed head. The reviewer confirmed the CI result with `gh run view 46894957101` and `gh pr checks 23` (check-only); no local toolchain stage was re-run. The delta commits change no `.py` file, so the local final-QC figures remain applicable to the reviewed head.

---

## Executive Summary

The branch adapts the repository to the harness 2.0.2 gates: a root `CLAUDE.md` with parseable interim coverage thresholds, a rewritten `CI` workflow producing the harness check names, a path-restricted Dev Container workflow, pytest and coverage configuration in `pyproject.toml` with `pytest-xdist`, lint scope exclusions for the pushed-down harness trees, repository hygiene, archival of twelve legacy documents, documentation updates, and eight `.dev/potential/` entries. It carries the owner's TypeScript pack push-down (commit `9550ea3`). No production or test Python module changed (`git diff --name-only 6185eae..ea25f84 -- quicken_helper tests` prints nothing).

Delta since the earlier review:
- `af025ab`: `pyproject.toml` `[tool.pyright]` adds `pythonPlatform = "Windows"` (lines 99-101). The first CI run (46894274819, Linux) reported 14 Pyright errors in the Windows-only module `quicken_helper/gui_viewers/scaling.py`.
- `ea25f84`: `.github/workflows/ci.yml` runs the quality job on `windows-latest` with `defaults.run.shell: bash` (lines 21-26); `CLAUDE.md` `## Trunk and CI` states the reason (line 65); `.dev/potential/2026-12-02-convert-tab-empty-input-path-guard.md` records the production defect that made `tests/gui_viewers/test_convert_tab.py::test_run_missing_input_shows_error` fail on Linux (run 46894578871). The commit also carries the `2026-12-02T13-41` policy-audit and code-review files.

Assessment of the delta:
- Windows runner: acceptable. The spec (Behavior item 3, AC-06) and the repository rules do not fix the runner operating system; `.claude/rules/ci-workflows.md` governs only `pwsh` steps, and every step uses `bash`. The spec Constraints & Risks item on line 127 anticipated Linux-only CI failures and routes them to remediation; running on the target platform of the application is a configuration-level remedy that keeps AC-23. Job and step names are unchanged, so every harness gate that reads them by name is unaffected. The `.venv` cache key includes `runner.os`, so no cross-platform cache reuse occurs.
- Pyright platform pin: acceptable. The application targets Windows; the pin makes Pyright results identical on every host (the dev container and any Linux host now match Windows). `typeCheckingMode = "strict"` is retained and no diagnostic rule is relaxed. The trade-off is that Pyright treats the `sys.platform == "darwin"` branch of `scaling.py` (line 66) as unreachable; that branch existed before the branch and was not type-checked on Windows hosts either.
- `ConvertTab` guard defect: correctly handled as a recorded follow-up. AC-23 and spec Constraints & Risks line 123 forbid production and test changes in this feature; the potential entry states the defect, its reproduction (CI run 46894578871), the proposed behavior, and acceptance criteria including a Linux run. The defect pre-exists the branch.

Toolchain and CI results: Black 0 findings (121 files unchanged), Ruff 0 findings, Pyright 0 errors, pytest 417 passed, locally and in CI run 46894957101 at the reviewed head. Repo-wide Python coverage is 64.29% line and 44.13% branch, meeting the interim thresholds stated in `CLAUDE.md` (64% and 44%). The earlier Blocking finding `modified-workflow-needs-green-run` is cleared: workflow `CI` concluded `success` for event `pull_request` on head `ea25f841d31a4633cb3d2a1f94752472e77f07b4`. No Blocking finding remains.

**Policy documents evaluated:**
- PASS `CLAUDE.md` (root, added on this branch; thresholds govern under the precedence rule)
- PASS `.claude/rules/general-code-change.md`
- PASS `.claude/rules/general-unit-test.md`
- PASS `.claude/rules/ci-workflows.md` (no `pwsh` steps; `epic/**` trigger present; green run on the reviewed head)
- PASS `.claude/rules/tonality.md`

**Language-specific policies evaluated:**
- PASS `.claude/rules/python.md` + `.claude/rules/python-suppressions.md` (configuration only; toolchain clean locally and in CI)
- N/A `.claude/rules/powershell.md` (zero changed PowerShell files)
- N/A `.claude/rules/typescript.md` (zero changed TypeScript source files)
- N/A Bash (zero changed shell files)
- N/A JSON format/validate tooling (`scripts/` is absent; the changed JSON files are push-down owned)

**Temporary artifacts cleanup:**
- PASS Temporary scripts used during execution live in the session scratch directory and are not tracked. `git status --porcelain` at the reviewed head lists only untracked review inputs: the two `13-48` evidence files, the `13-41` feature-audit and remediation-inputs files, and `.claude/agent-memory/feature-review/`.
- N/A No ongoing tooling script was added to the repository.

---

## Rejected Scope Narrowing

None detected. The caller prompt directs attention to the delta `a25b530..ea25f84` and states that AC-26 is a merge-time check owned by the orchestrator. Neither statement narrows the audit scope; the full branch diff `6185eae..ea25f84` was audited, with the delta inspected line by line and the unchanged part re-confirmed against the earlier review.

---

## Evidence Location Compliance

`scripts/dev_tools/validate_evidence_locations.py` is absent (`scripts/` does not exist in this repository), so the scan was performed with `git diff --name-only 6185eae..ea25f84`. No changed path lies under `artifacts/baselines/`, `artifacts/qa/`, `artifacts/evidence/`, or `artifacts/coverage/`. The delta adds no `artifacts/` path. All feature evidence is under `.dev/active/0022-harness-baseline-integration/evidence/<kind>/`, including the new `evidence/qa-gates/ci-run.2026-12-02T13-48.md` and `evidence/qa-gates/push-down-validation.2026-12-02T13-48.md`. Result: PASS, no violations.

---

## 1. General Unit Test Policy Compliance

### 1.1 Core Principles

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Independence** - Tests run in any order | PASS | No test module changed. The suite passes under `pytest -n auto` locally (24 workers) and in CI on `windows-latest` (417 passed in 13.29s, run 46894957101). |
| **Isolation** - Each test targets single behavior | N/A | No test added or changed on this branch. |
| **Fast Execution** - Tests complete quickly | PASS | `417 passed in 5.26s` locally with coverage; `417 passed in 13.29s` in CI with coverage. |
| **Determinism** - Consistent results | PASS | Baseline, final QC, and CI produce identical totals (64.29% / 44.13%) and 417 passes. |
| **Readability & Maintainability** - Clear structure | N/A | No test added or changed. |

### 1.2 Coverage and Scenarios

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Baseline Coverage Documented** | PASS | **Baseline:** 64.29% lines (2789/4338), 44.13% branches (594/1346), read from the `Phase 0 baseline` artifact<br>**Command:** `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov --cov-branch --cov-report=term-missing`<br>**Artifact:** `.dev/active/0022-harness-baseline-integration/evidence/baseline/pytest-coverage-baseline.2026-12-02T13-20.md`<br>**Timestamp:** 2026-12-02 13:20 |
| **No Coverage Regression** | PASS | **Post-change coverage:** 64.29% lines, 44.13% branches, read from the single final-QC run and confirmed by CI at the reviewed head<br>**Change:** +0.00% lines, +0.00% branches against the `Phase 0 baseline`; all 79 per-file rows identical<br>**Status:** No regression |
| **Changed Files Meet Thresholds** | N/A | No production or test `.py` file changed (AC-23 verified at the reviewed head). |
| **New Code Coverage** | N/A | No new code file with a coverage-language extension was added. |
| **Comprehensive Coverage** | N/A | No functions or classes added or changed. |
| **Positive Flows** - Valid inputs | N/A | No behavior change. |
| **Negative Flows** - Invalid inputs | N/A | No behavior change. The weak negative-path test `test_run_missing_input_shows_error` is recorded in `.dev/potential/2026-12-02-convert-tab-empty-input-path-guard.md`. |
| **Edge Cases** - Boundary conditions | N/A | No behavior change. |
| **Error Handling** - Error paths | N/A | No behavior change. |
| **Concurrency** - If applicable | PASS | Parallel execution (`-n auto`) passes locally and in CI. |
| **State Transitions** - If applicable | N/A | No stateful component changed. |

### 1.2.1 Per-Language Coverage Comparison

- Python (`.py`): Baseline: 64.29% lines / 44.13% branches (from the `Phase 0 baseline` artifact) -> Post-change: 64.29% lines / 44.13% branches. Change: +0.00% lines / +0.00% branches. New/changed-code coverage: `N/A - out of scope` (no `.py` file changed). Governing thresholds: 64% line and 44% branch (interim, root `CLAUDE.md` lines 11-12, governing under the threshold precedence rule). Disposition: PASS. Evidence: `evidence/baseline/pytest-coverage-baseline.2026-12-02T13-20.md`, `evidence/qa-gates/final-qc-pytest.2026-12-02T13-31.md`, `evidence/qa-gates/coverage-comparison.2026-12-02T13-32.md`, `evidence/qa-gates/ci-run.2026-12-02T13-48.md`.
- PowerShell, TypeScript, C#, Bash: zero changed files on the branch; no coverage verdict required.

Vendored push-down exemptions: no `vendored-coverage-exemptions.json` exists beside `artifacts/python/coverage.json`, and `[tool.coverage.run]` has no `omit` or `exclude` entry. No hand-written production-path exclusion exists; the delta does not touch coverage configuration. The `.push-down-manifest.json` hash change in the branch diff is backed by the push-down record `artifacts/claude-customizations/push-down-20261202T125222Z.json` (commit `9550ea3`). PASS.

### 1.3 Test Structure and Diagnostics

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Clear Failure Messages** | N/A | No test added or changed. The CI threshold step prints both measured figures and thresholds (`ci.yml` lines 93-96). |
| **Arrange-Act-Assert Pattern** | N/A | No test added or changed. |
| **Document Intent** | N/A | No test added or changed. |

### 1.4 External Dependencies and Environment

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Avoid External Dependencies** | N/A | No test added or changed. |
| **Use Mocks/Stubs** | N/A | No test added or changed. |
| **Environment Stability** | PASS | The `logs/` precondition is handled by the step `Create runtime log directory` (`ci.yml` lines 66-67) and tracked in `.dev/potential/2026-12-02-import-time-logging-configuration.md`. The CI platform now matches the application's target platform (`ci.yml` lines 21-23; `CLAUDE.md` line 65). |

### 1.5 Policy Audit Requirement

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Pre-submission Review** | PASS | This audit is the required policy review at the reviewed head. |

---

## 2. General Code Change Policy Compliance

### 2.1 Before Making Changes

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Clarify the objective** | PASS | Issue #22; `issue.md`, `spec.md` (AC-01 to AC-26), `user-story.md`. |
| **Read existing change plans** | PASS | Research record `research/2026-12-02T13-05-harness-baseline-integration-research.md`. |
| **Document the plan** | PASS | `plan.2026-12-02T07-40.md` (preflight-cleared, commit `8518dfe`). The two CI fixes follow spec Constraints & Risks line 127 (CI-only failures are remediated). |

### 2.2 Design Principles

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Simplicity first** | PASS | Each CI failure was resolved by a single configuration line set (`runs-on`, `defaults.run.shell`, `pythonPlatform`) without code changes. |
| **Reusability** | PASS | The test command delegates to the harness launcher. |
| **Extensibility** | PASS | `epic/**` trigger and `workflow_dispatch` present; thresholds are environment variables in one step. |
| **Separation of concerns** | PASS | Configuration, workflow, documentation, and hygiene changes are separated by file; no production code touched. |

### 2.3 Module & File Structure

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Cohesive modules** | N/A | No code module changed. |
| **At or below the 800-line hard limit** | PASS | `git diff --name-only --diff-filter=AM 6185eae..ea25f84` lists no file with a covered extension (`.py .ps1 .psm1 .ts .tsx .js .cjs .mjs .cs .sh .bats`); `config/file-size-baseline.json` does not exist. No Warning-tier file. |
| **Public vs internal** | N/A | No API surface changed. |
| **No circular dependencies** | N/A | No import graph change. |

### 2.4 Naming, Docs, and Comments

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Descriptive names** | PASS | Workflow job and step names are unchanged by the delta and match the harness names exactly. |
| **Docs/docstrings** | PASS | `CLAUDE.md` line 65 documents the Windows runner and the Pyright pin. |
| **Comment why, not what** | PASS | `ci.yml` lines 21-22 and `pyproject.toml` lines 99-100 state the reason for each change. The `pyproject.toml` comment still says "including Linux CI" (non-blocking Nit in the code review). |

### 2.5 After Making Changes - Toolchain Execution

| Requirement | Status | Evidence |
|------------|--------|----------|
| **1. Formatting** | PASS | **Command:** `poetry run black --check .`<br>**Result:** exit 0, 121 files unchanged (local final QC and CI run 46894957101) |
| **2. Linting** | PASS | **Command:** `poetry run ruff check --no-fix`<br>**Result:** `All checks passed!` (local and CI) |
| **3. Type checking** | PASS | **Command:** `poetry run pyright`<br>**Result:** `0 errors, 0 warnings, 0 informations` (local and CI with `pythonPlatform = "Windows"`) |
| **4. Architecture-boundary tests** | N/A | Not defined in this repository. |
| **5. Unit tests** | PASS | **Command:** launcher `pytest --cov --cov-branch`<br>**Result:** 417 passed (local final QC and CI) |
| **6. Contract / schema checks** | N/A | Not defined in this repository. |
| **7. Integration tests** | PASS | Runs in CI; CI run 46894957101 concluded `success`. No integration-marked tests exist. |
| **Full toolchain loop** | PASS | Final QC passed in one pass; CI at the reviewed head passed every step. |
| **Explicit reporting** | PASS | Commands and results recorded under `evidence/qa-gates/`. |

### 2.6 Summarize and Document

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Summarize changes** | PASS | Commit subjects `af025ab` and `ea25f84` and their bodies state the failure and the remedy. |
| **Design choices explained** | PASS | Spec Behavior items 1-13; `CLAUDE.md` line 65 for the runner and Pyright decisions. |
| **Update supporting documents** | PASS | `docs/README.md`, `docs/developer-tooling.md`, `CLAUDE.md`. |
| **Provide next steps** | PASS | Eight `.dev/potential/` entries, including the new `convert-tab-empty-input-path-guard` entry. |

---

## 3. Language-Specific Code Change Policy Compliance

### Section 3A: Python Code Change Policy Compliance (configuration only)

#### 3A.1 Tooling & Baseline

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Formatting with Black** | PASS | **Command:** `poetry run black --check .`<br>**Result:** 0 findings before and after; 121 files in scope. |
| **Linting with Ruff** | PASS | **Command:** `poetry run ruff check --no-fix`<br>**Result:** 0 findings after the `extend-exclude` + `force-exclude` change. |
| **Type checking with Pyright** | PASS | **Command:** `poetry run pyright`<br>**Result:** 0 errors locally and in CI. `pythonPlatform = "Windows"` matches the platform of every local run that produced the baseline, so the baseline remains comparable. |
| **Testing with Pytest** | PASS | **Command:** launcher `pytest` suite<br>**Result:** 417 passed. |

#### 3A.2 Python Design & Typing

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Strong typing** | PASS | No `.py` file changed; `typeCheckingMode = "strict"` retained; the platform pin relaxes no rule. |
| **Dataclasses for value objects** | N/A | No `.py` file changed. |
| **Protocols/ABCs for interfaces** | N/A | No `.py` file changed. |
| **Avoid utility classes** | N/A | No `.py` file changed. |

#### 3A.3 Python Error Handling

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Specific exceptions** | N/A | No `.py` file changed. The pre-existing `ConvertTab` guard defect is recorded in `.dev/potential/2026-12-02-convert-tab-empty-input-path-guard.md`. |
| **Logging over print** | N/A | The inline CI script uses `print` for workflow log output. |
| **Invariants at construction** | N/A | No `.py` file changed. |

### Section 3D: JSON Configuration Policy Compliance

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Formatting / schema validation** | N/A | `scripts/dev_tools/format_json` and `validate_json` are absent. The two changed JSON files are push-down owned and produced by commit `9550ea3`; `validate_push_down_integration` reports `pass` at the reviewed head (`evidence/qa-gates/push-down-validation.2026-12-02T13-48.md`). |

---

## 4. Language-Specific Unit Test Policy Compliance

### Section 4A: Python Unit Test Policy Compliance

#### 4A.1 Framework and Scope

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Use Pytest** | PASS | Pytest with `pytest-cov` and `pytest-xdist`. |
| **Coverage expectation** | PASS | Repo-wide total 64.29% line, 44.13% branch from the final-QC artifact, at or above the governing interim thresholds (64%, 44%). CI step `Enforce Python coverage thresholds` concluded `success` with the same figures. |

#### 4A.2 Test Style and Structure

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Focused unit tests** | N/A | No test changed. |
| **Mocking sparingly** | N/A | No test changed. |
| **Organization** | PASS | `testpaths = ["tests"]`; tests mirror `quicken_helper/`. |

#### 4A.3 Naming and Readability

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Naming conventions** | N/A | No test changed. |
| **Docstrings/comments** | N/A | No test changed. |

#### 4A.4 Running the Toolchain

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Use Pytest** | PASS | **Command:** `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest`<br>**Result:** exit 0 (fail-before exit 4 recorded). |
| **No Alternative Test Runners** | PASS | Only pytest is used. |

---

## 5. Test Coverage Detail

No function, class, or module was added or changed, so there is no per-component test table. Per-file coverage for all 79 files under `quicken_helper/` is recorded in `evidence/qa-gates/final-qc-pytest.2026-12-02T13-31.md` and is identical to the `Phase 0 baseline`. Seventeen files are individually below 64% line coverage; each is unchanged on this branch and is tracked by `.dev/potential/2026-12-02-coverage-threshold-increase.md`.

**Not covered:** No change on this branch introduced uncovered lines.

---

## 6. Test Execution Metrics

| Metric | Value | Status |
|--------|-------|--------|
| Total Tests | 417 | PASS |
| Tests Passed | 417 (100%) | PASS |
| Tests Failed | 0 | PASS |
| Execution Time | 5.26s local with coverage; 13.29s in CI | PASS (fast) |
| Average Time per Test | approximately 13 ms local | PASS |
| Discovery Time | Not reported separately | N/A |
| Functions/Classes Tested | N/A (no code change) | N/A |
| Test File Size | No test file changed | N/A |
| Code Coverage | 64.29% lines, 44.13% branches | PASS against governing interim thresholds |

---

## 7. Code Quality Checks

**For Python:**

| Check | Command | Result | Status |
|-------|---------|--------|--------|
| Black Formatting | `poetry run black --check .` | exit 0; 121 files unchanged (local and CI) | PASS |
| Ruff Linting | `poetry run ruff check --no-fix` | exit 0; 0 findings (local and CI) | PASS |
| Pyright Type Checking | `poetry run pyright` | exit 0; 0 errors (local and CI) | PASS |
| Pytest Tests | launcher `pytest --cov --cov-branch --cov-report=term-missing` | exit 0; 417 passed (local and CI) | PASS |

**Notes:**
CI runs 46894274819 (head `a25b530`, Pyright on Linux) and 46894578871 (head `af025ab`, one test on Linux) failed; both causes were addressed by configuration in the delta, and run 46894957101 at the reviewed head passed.

---

## CI Cross-check

Outcomes are read from CI run 46894957101 (workflow `CI`, event `pull_request`, conclusion `success`) at the reviewed head, confirmed by the reviewer with `gh run view 46894957101` and `gh pr checks 23`, and recorded in `evidence/qa-gates/ci-run.2026-12-02T13-48.md`.

| Check | Claimed outcome | Claimed figure | Head | Source |
|-------|-----------------|----------------|------|--------|
| quality-checks7 / Code Quality & Tests (3.13) | pass | 417 passed; Black 121 unchanged; Ruff 0; Pyright 0 errors | ea25f841d31a4633cb3d2a1f94752472e77f07b4 | `evidence/qa-gates/ci-run.2026-12-02T13-48.md`; `gh run view 46894957101` |
| quality-checks7 / Code Quality & Tests (3.13) - step Enforce Python coverage thresholds | pass | line 64.29% >= 64%; branch 44.13% >= 44% | ea25f841d31a4633cb3d2a1f94752472e77f07b4 | `evidence/qa-gates/ci-run.2026-12-02T13-48.md`; CI log lines `Line coverage 64.29% (threshold 64%)`, `Branch coverage 44.13% (threshold 44%)` |
| CI full run | pass | N/A | ea25f841d31a4633cb3d2a1f94752472e77f07b4 | `gh pr checks 23` |
| CI Required Gate | pass | N/A | ea25f841d31a4633cb3d2a1f94752472e77f07b4 | `gh pr checks 23` |

---

## 8. Gaps and Exceptions

### Identified Gaps

- None blocking. The earlier Blocking finding `modified-workflow-needs-green-run` is cleared by CI run 46894957101 on the reviewed head.
- Non-blocking: spec Constraints & Risks line 127 still describes the suite as running on Linux in CI; the decision to run the quality job on Windows is recorded in `CLAUDE.md` line 65 and in `evidence/qa-gates/ci-run.2026-12-02T13-48.md`, not in the spec or a deviation record under `evidence/other/`.
- Non-blocking: `pyproject.toml` line 100 comment refers to "Linux CI", which no longer exists for the quality job.

### Approved Exceptions

- **Interim coverage thresholds:** root `CLAUDE.md` states line 64% and branch 44% as interim thresholds derived from the measured `Phase 0 baseline` (64.29% / 44.13%); they govern under the threshold precedence rule. The increase is tracked in `.dev/potential/2026-12-02-coverage-threshold-increase.md`. No production file is excluded from measurement.
- **Runtime `logs/` precondition:** recorded deviation `evidence/other/deviation-logs-directory.2026-12-02T13-19.md`; defect tracked in `.dev/potential/2026-12-02-import-time-logging-configuration.md`.
- **`ConvertTab` empty-path guard defect:** pre-existing production defect; out of scope under AC-23; tracked in `.dev/potential/2026-12-02-convert-tab-empty-input-path-guard.md`.

### Removed/Skipped Tests

**None.** No test was removed or skipped; the Linux failure was not suppressed by a marker or skip.

### Other Checks

- Tier classification: `quality-tiers.yml` is absent on the base branch and no tier-classification CI stage exists; not applicable, not a finding.
- Documentation surface check: `docs/documentation-estate/docs-profile.json` is absent; not applicable.
- File size: no covered file changed; no `config/file-size-baseline.json` added.

---

## 9. Summary of Changes

The branch configures the repository to satisfy the harness 2.0.2 gates without changing any production or test Python module, carries the owner's TypeScript pack push-down, and, since the earlier review, runs the CI quality job on Windows and pins the Pyright analysis platform to Windows so that CI matches the application's target platform.

---

## 10. Compliance Verdict

### Overall Status: COMPLIANT - PASS

All policy requirements pass at the reviewed head. No Blocking finding remains.

---

### Policy-by-Policy Summary

#### General Code Change Policy (Section 2)
- PASS Before Making Changes: issue, research, spec, and preflight-cleared plan present.
- PASS Design Principles: minimal configuration-level changes, including the two CI fixes.
- PASS Module & File Structure: no covered file changed; no baseline file added.
- PASS Naming, Docs, Comments: check names exact; runner decision documented.
- PASS Toolchain Execution: local final QC and CI at the reviewed head clean.
- PASS Summarize & Document: spec decisions and potential entries recorded.

#### Language-Specific Code Change Policy (Section 3)

**For Python:**
- PASS Tooling & Baseline: Black, Ruff, Pyright clean locally and in CI.
- PASS Python Design & Typing: strict mode retained; no rule relaxed.
- N/A Error Handling: no `.py` change.

#### General Unit Test Policy (Section 1)
- PASS Core Principles: parallel run deterministic, 417/417 locally and in CI.
- PASS Coverage & Scenarios: no regression; governing thresholds met; no exclusions.
- N/A Test Structure: no test change.
- PASS External Dependencies: environment preconditions handled and tracked.
- PASS Policy Audit: this document.

#### Language-Specific Unit Test Policy (Section 4)

**For Python:**
- PASS Framework & Scope: pytest with xdist declared.
- N/A Test Style & Structure: no test change.
- N/A Naming & Readability: no test change.
- PASS Toolchain: launcher exit 0; CI test step success.

---

### Metrics Summary

- PASS 417/417 tests passing (100%) locally and in CI
- PASS 64.29% line coverage, 44.13% branch coverage (governing interim thresholds 64% / 44%; no change from baseline)
- PASS No production or test Python file changed
- PASS All code quality checks passing locally and in CI
- PASS Green `CI` run 46894957101 on the reviewed head

---

### Recommendation

**Approve**

The branch meets every policy requirement at head `ea25f841d31a4633cb3d2a1f94752472e77f07b4`. AC-26 remains a merge-time check owned by the orchestrator.

---

## Appendix A: Test Inventory

No test was added, removed, or changed. The existing suite (417 tests under `tests/`) is inventoried by the pytest run recorded in `evidence/qa-gates/final-qc-pytest.2026-12-02T13-31.md` and by CI run 46894957101.

---

## Appendix B: Toolchain Commands Reference

Commands whose results this audit relies on (executor-run or CI-run; read from evidence, not re-run):

```bash
env -u VIRTUAL_ENV poetry run black --check .
env -u VIRTUAL_ENV poetry run ruff check --no-fix
env -u VIRTUAL_ENV poetry run pyright
env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest
env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov --cov-branch --cov-report=term-missing
```

Commands run by the reviewer (check-only):

```bash
git rev-parse HEAD
git log --oneline -8
git diff --stat a25b530..ea25f84
git diff a25b530..ea25f84 -- .github CLAUDE.md pyproject.toml .dev/potential
gh run view 46894957101 --json jobs,event,conclusion,headSha,workflowName
gh run view 46894957101 --log   # filtered to toolchain and coverage lines
gh pr checks 23
gh pr view 23 --json baseRefName,headRefOid
```

---

**Audit Completed By:** feature-review agent  
**Audit Date:** 2026-12-02  
**Policy Version:** Current (as of audit date)
