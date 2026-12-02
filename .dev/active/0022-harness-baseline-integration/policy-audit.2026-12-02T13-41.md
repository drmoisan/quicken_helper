# Policy Compliance Audit: harness-baseline-integration (Issue #22)

---

**Audit Date:** 2026-12-02  
**Code Under Test:** merge base `6185eaef8089655a6176225b5fadd6885dd9f9c4` of the base branch `main` (`origin/main`) and reviewed head `a25b5307f871121660917c273fede2383ec1a688` (branch `feature/harness-baseline-integration-22`); the diff between them lists the changed files

**Coverage Metrics by Language:**

| Language | Files Changed | Tests | Test Result | Baseline Coverage | Post-Change Coverage | New Code Coverage |
|----------|--------------|-------|-------------|-------------------|---------------------|-------------------|
| Python (`.py`) | 0 files (configuration that governs Python changed: `pyproject.toml`, `poetry.lock`, `pytest.ini` deleted) | 417 tests | PASS - 417 pass, 0 fail | 64.29% lines (2789/4338), 44.13% branches (594/1346) | 64.29% lines (2789/4338), 44.13% branches (594/1346) | N/A - no production or test `.py` file changed |
| PowerShell | 0 files | N/A | N/A | N/A - zero changed files | N/A - zero changed files | N/A |
| TypeScript | 0 source files (`.claude/rules/typescript*.md` and `.claude/agents/typescript-engineer.md` are Markdown) | N/A | N/A | N/A - zero changed files | N/A - zero changed files | N/A |
| Bash | 0 files | N/A | N/A | N/A | N/A | N/A |
| JSON | 2 files (`.push-down-manifest.json`, `artifacts/claude-customizations/push-down-20261202T125222Z.json`) | N/A | N/A - push-down owned; validated by push-down integration check | N/A (config files) | N/A (config files) | N/A |
| YAML (workflows) | 2 files (`.github/workflows/ci.yml`, `.github/workflows/devcontainer-ci.yml`) | N/A | Static check PASS; CI run pending | N/A | N/A | N/A |
| TOML | 1 file (`pyproject.toml`) | N/A | `poetry check --lock` exit 0 | N/A | N/A | N/A |

### Coverage Evidence Checklist

- Python baseline coverage artifact: `.dev/active/0022-harness-baseline-integration/evidence/baseline/pytest-coverage-baseline.2026-12-02T13-20.md`
- Python post-change coverage artifact: `.dev/active/0022-harness-baseline-integration/evidence/qa-gates/final-qc-pytest.2026-12-02T13-31.md` (local report `artifacts/python/lcov.info`, `artifacts/python/coverage.json`)
- TypeScript baseline coverage artifact: `N/A - out of scope` (zero changed TypeScript source files)
- TypeScript post-change coverage artifact: `N/A - out of scope`
- PowerShell baseline coverage artifact: `N/A - out of scope` (zero changed PowerShell files)
- PowerShell post-change coverage artifact: `N/A - out of scope`
- Per-language comparison summary: `.dev/active/0022-harness-baseline-integration/evidence/qa-gates/coverage-comparison.2026-12-02T13-32.md` and section 1.2.1 below

Baseline coverage is read from the plan's `Phase 0 baseline` artifact (`pytest-coverage-baseline.2026-12-02T13-20.md`), one run of the Python gate.

**CI-proven checks:** Format, lint, and type-check results are read from the final-QC static artifact (`evidence/qa-gates/final-qc-python-static.2026-12-02T13-30.md`) and were not re-run during this review. Each CI check the review relies on is recorded in `## CI Cross-check`.

---

## Executive Summary

The branch adapts the repository to the harness 2.0.2 gates: a root `CLAUDE.md` with parseable interim coverage thresholds, a rewritten `CI` workflow producing the harness check names, a path-restricted Dev Container workflow, pytest and coverage configuration moved into `pyproject.toml` with `pytest-xdist`, lint scope exclusions for the pushed-down harness trees, repository hygiene (`.gitignore` additions and six untracked generated or state files), archival of twelve legacy documents, documentation updates, and seven `.dev/potential/` entries. The branch also carries the owner's TypeScript pack push-down (commit `9550ea3`). No production or test Python module changed (`git diff --name-only 6185eae..HEAD -- quicken_helper tests` prints nothing).

**Policy documents evaluated:**
- PASS `CLAUDE.md` (root, added on this branch; thresholds govern under the precedence rule)
- PASS `.claude/rules/general-code-change.md`
- PASS `.claude/rules/general-unit-test.md`
- PASS `.claude/rules/ci-workflows.md` (no `pwsh` steps; `epic/**` trigger present)
- PASS `.claude/rules/tonality.md`

**Language-specific policies evaluated:**
- PASS `.claude/rules/python.md` + `.claude/rules/python-suppressions.md` (configuration only; toolchain clean)
- N/A `.claude/rules/powershell.md` (zero changed PowerShell files)
- N/A `.claude/rules/typescript.md` (zero changed TypeScript source files)
- N/A Bash (zero changed shell files)
- N/A JSON format/validate tooling (`scripts/` is absent; the changed JSON files are push-down owned)

Toolchain results from the final-QC artifacts: Black 0 findings (121 files unchanged), Ruff 0 findings, Pyright 0 errors, pytest 417 passed through the launcher with coverage. Repo-wide Python coverage is unchanged at 64.29% line and 44.13% branch, which meets the interim thresholds stated in `CLAUDE.md` (64% and 44%). One Blocking finding remains: the rule `modified-workflow-needs-green-run` fires because `.github/workflows/ci.yml` and `.github/workflows/devcontainer-ci.yml` are modified and no green run of workflow `CI` against the reviewed head is evidenced yet. The finding is classified `awaiting_ci`.

**Temporary artifacts cleanup:**
- PASS All temporary scripts used during execution (`SCRATCH/issue-22-*.py`, `SCRATCH/issue-22-*.sh`, `SCRATCH/issue-22-*.ps1`) live in the session scratch directory and are not tracked; `git status --porcelain` at the reviewed head is clean.
- N/A No ongoing tooling script was added to the repository.

---

## Rejected Scope Narrowing

None detected. The caller prompt states that AC-08, AC-09, and AC-26 are verified by the orchestrator at the CI gate and that the review should not wait for CI. These statements do not narrow the audit scope; the full branch diff `6185eae..a25b530` was audited, and the workflow change is still evaluated under `modified-workflow-needs-green-run`.

---

## Evidence Location Compliance

`scripts/dev_tools/validate_evidence_locations.py` is absent (`scripts/` does not exist in this repository), so the scan was performed with `git diff --name-only 6185eae..HEAD`. No changed path lies under `artifacts/baselines/`, `artifacts/qa/`, `artifacts/evidence/`, or `artifacts/coverage/`. All feature evidence is under `.dev/active/0022-harness-baseline-integration/evidence/<kind>/` (`baseline`, `other`, `qa-gates`, `regression-testing`). The only tracked `artifacts/` paths are the push-down records under `artifacts/claude-customizations/`. Result: PASS, no violations.

---

## 1. General Unit Test Policy Compliance

### 1.1 Core Principles

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Independence** - Tests run in any order | PASS | No test module changed. The suite ran under `pytest -n auto` with 24 xdist workers (random distribution) and passed 417/417 at baseline and final (`final-qc-pytest.2026-12-02T13-31.md`). |
| **Isolation** - Each test targets single behavior | N/A | No test added or changed on this branch. |
| **Fast Execution** - Tests complete quickly | PASS | `417 passed in 5.26s` with coverage; `417 passed in 3.11s` without (`final-launcher-plain.2026-12-02T13-32.md`). |
| **Determinism** - Consistent results | PASS | Baseline and final runs produce identical results and identical per-file coverage (row diff exit 0, `coverage-comparison.2026-12-02T13-32.md`). |
| **Readability & Maintainability** - Clear structure | N/A | No test added or changed. |

### 1.2 Coverage and Scenarios

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Baseline Coverage Documented** | PASS | **Baseline:** 64.29% lines (2789/4338), 44.13% branches (594/1346), read from the `Phase 0 baseline` artifact<br>**Command:** `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov --cov-branch --cov-report=term-missing`<br>**Artifact:** `.dev/active/0022-harness-baseline-integration/evidence/baseline/pytest-coverage-baseline.2026-12-02T13-20.md`<br>**Timestamp:** 2026-12-02 13:20 |
| **No Coverage Regression** | PASS | **Post-change coverage:** 64.29% lines, 44.13% branches, read from the single final-QC run<br>**Change:** +0.00% lines, +0.00% branches against the `Phase 0 baseline`; all 79 per-file rows identical<br>**Status:** No regression |
| **Changed Files Meet Thresholds** | N/A | No production or test `.py` file changed (AC-23 verified at head). |
| **New Code Coverage** | N/A | No new code file with a coverage-language extension was added. |
| **Comprehensive Coverage** | N/A | No functions or classes added or changed. |
| **Positive Flows** - Valid inputs | N/A | No behavior change. |
| **Negative Flows** - Invalid inputs | N/A | No behavior change. |
| **Edge Cases** - Boundary conditions | N/A | No behavior change. |
| **Error Handling** - Error paths | N/A | No behavior change. |
| **Concurrency** - If applicable | PASS | The suite now runs in parallel for the first time (`-n auto`); 417/417 pass locally. Linux CI execution is pending (AC-08). |
| **State Transitions** - If applicable | N/A | No stateful component changed. |

### 1.2.1 Per-Language Coverage Comparison

- Python (`.py`): Baseline: 64.29% lines / 44.13% branches (from the `Phase 0 baseline` artifact) -> Post-change: 64.29% lines / 44.13% branches. Change: +0.00% lines / +0.00% branches. New/changed-code coverage: `N/A - out of scope` (no `.py` file changed). Governing thresholds: 64% line and 44% branch (interim, root `CLAUDE.md` lines 11-12, governing under the threshold precedence rule). Disposition: PASS. Evidence: `evidence/baseline/pytest-coverage-baseline.2026-12-02T13-20.md`, `evidence/qa-gates/final-qc-pytest.2026-12-02T13-31.md`, `evidence/qa-gates/coverage-comparison.2026-12-02T13-32.md`.
- PowerShell, TypeScript, C#, Bash: zero changed files on the branch; no coverage verdict required.

Vendored push-down exemptions: no `vendored-coverage-exemptions.json` exists beside `artifacts/python/coverage.json`, and `[tool.coverage.run]` has no `omit` or `exclude` entry. No hand-written production-path exclusion exists. The `.push-down-manifest.json` hash change in the branch diff is backed by a push-down run: commit `9550ea3` adds the push-down record `artifacts/claude-customizations/push-down-20261202T125222Z.json`. PASS.

### 1.3 Test Structure and Diagnostics

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Clear Failure Messages** | N/A | No test added or changed. The CI threshold step prints both measured figures and thresholds before failing (`ci.yml` lines 88-92). |
| **Arrange-Act-Assert Pattern** | N/A | No test added or changed. |
| **Document Intent** | N/A | No test added or changed. |

### 1.4 External Dependencies and Environment

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Avoid External Dependencies** | N/A | No test added or changed. |
| **Use Mocks/Stubs** | N/A | No test added or changed. |
| **Environment Stability** | PASS | The `logs/` precondition (import-time logging configuration opening `logs/app.log`) is recorded as a deviation (`evidence/other/deviation-logs-directory.2026-12-02T13-19.md`), handled in CI by the step `Create runtime log directory` (`ci.yml` lines 61-62), documented in `CLAUDE.md` line 57 and `docs/developer-tooling.md`, and the defect is tracked in `.dev/potential/2026-12-02-import-time-logging-configuration.md`. |

### 1.5 Policy Audit Requirement

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Pre-submission Review** | PASS | This audit is the required policy review. The outstanding item is the green `CI` run on the reviewed head (Blocking, `awaiting_ci`). |

---

## 2. General Code Change Policy Compliance

### 2.1 Before Making Changes

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Clarify the objective** | PASS | Issue #22; `issue.md`, `spec.md` (AC-01 to AC-26), `user-story.md`. |
| **Read existing change plans** | PASS | Research record `research/2026-12-02T13-05-harness-baseline-integration-research.md` is cited by question number throughout the spec. |
| **Document the plan** | PASS | `plan.2026-12-02T07-40.md` (preflight-cleared, commit `8518dfe`). |

### 2.2 Design Principles

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Simplicity first** | PASS | CI workflow uses the minimal three-job shape; the threshold check is a short inline script. |
| **Reusability** | PASS | The test command delegates to the harness launcher rather than duplicating its arguments in documentation. |
| **Extensibility** | PASS | `epic/**` trigger and `workflow_dispatch` are present; thresholds are environment variables in one step. |
| **Separation of concerns** | PASS | Configuration, workflow, documentation, and hygiene changes are separated by file; no production code touched. |

### 2.3 Module & File Structure

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Cohesive modules** | N/A | No code module changed. |
| **At or below the 800-line hard limit** | PASS | `git diff --name-only --diff-filter=AM 6185eae..HEAD` lists no file with a covered extension (`.py .ps1 .psm1 .ts .tsx .js .cjs .mjs .cs .sh .bats`); `config/file-size-baseline.json` does not exist and was not added. No Warning-tier file. |
| **Public vs internal** | N/A | No API surface changed. |
| **No circular dependencies** | N/A | No import graph change. |

### 2.4 Naming, Docs, and Comments

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Descriptive names** | PASS | Workflow job and step names match the names the harness gates read exactly (`quality-checks7 / Code Quality & Tests (3.13)`, `CI full run`, `CI Required Gate`, `Enforce Python coverage thresholds`). |
| **Docs/docstrings** | PASS | `docs/README.md` and `docs/developer-tooling.md` updated; relative links resolve (`evidence/qa-gates/link-check.2026-12-02T13-30.md`). |
| **Comment why, not what** | PASS | `CLAUDE.md` states the reason for the `logs/` precondition and the interim thresholds. |

### 2.5 After Making Changes - Toolchain Execution

| Requirement | Status | Evidence |
|------------|--------|----------|
| **1. Formatting** | PASS | **Command:** `env -u VIRTUAL_ENV poetry run black --check .`<br>**Result:** exit 0, 121 files unchanged (`final-qc-python-static.2026-12-02T13-30.md`) |
| **2. Linting** | PASS | **Command:** `env -u VIRTUAL_ENV poetry run ruff check --no-fix`<br>**Result:** exit 0, `All checks passed!` |
| **3. Type checking** | PASS | **Command:** `env -u VIRTUAL_ENV poetry run pyright`<br>**Result:** exit 0, `0 errors, 0 warnings, 0 informations` |
| **4. Architecture-boundary tests** | N/A | Not defined in this repository (recorded in the phase-gate artifacts). |
| **5. Unit tests** | PASS | **Command:** `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov --cov-branch --cov-report=term-missing`<br>**Result:** exit 0, 417 passed (`final-qc-pytest.2026-12-02T13-31.md`) |
| **6. Contract / schema checks** | N/A | Not defined in this repository. |
| **7. Integration tests** | PENDING (CI) | Runs in CI; no integration-marked tests exist locally. CI result pending on the reviewed head. |
| **Full toolchain loop** | PASS | Final QC static and pytest stages passed in one pass with no file rewritten (no restart). |
| **Explicit reporting** | PASS | Commands and results recorded under `evidence/qa-gates/`. |

### 2.6 Summarize and Document

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Summarize changes** | PASS | Commit `a25b530` subject and the spec Implementation Strategy. |
| **Design choices explained** | PASS | Spec Behavior items 1-13 record each decision, including not authoring `config/file-size-baseline.json` and `.github/drm-copilot/ci-required-checks.json`. |
| **Update supporting documents** | PASS | `docs/README.md`, `docs/developer-tooling.md`, `CLAUDE.md`; legacy documents archived under `docs/archive/`. |
| **Provide next steps** | PASS | Seven `.dev/potential/` entries record follow-up work, including the coverage threshold increase. |

---

## 3. Language-Specific Code Change Policy Compliance

### Section 3A: Python Code Change Policy Compliance (configuration only)

#### 3A.1 Tooling & Baseline

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Formatting with Black** | PASS | **Command:** `poetry run black --check .`<br>**Result:** 0 findings before (139 files) and after (121 files; harness trees now excluded by `extend-exclude`). |
| **Linting with Ruff** | PASS | **Command:** `poetry run ruff check --no-fix`<br>**Result:** 17 UP038 findings at baseline, all in pushed-down `.claude/lib/docs/python/`; 0 after the `extend-exclude` + `force-exclude` change. The findings were in push-down-owned files that the destination may not edit. |
| **Type checking with Pyright** | PASS | **Command:** `poetry run pyright`<br>**Result:** 0 errors before and after; non-CLI `diagnosticMode` key removed. |
| **Testing with Pytest** | PASS | **Command:** launcher `pytest` suite (`poetry run pytest -n auto -m "not integration and not golden"`)<br>**Result:** 417 passed. |

#### 3A.2 Python Design & Typing

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Strong typing** | N/A | No `.py` file changed; `typeCheckingMode = "strict"` retained. |
| **Dataclasses for value objects** | N/A | No `.py` file changed. |
| **Protocols/ABCs for interfaces** | N/A | No `.py` file changed. |
| **Avoid utility classes** | N/A | No `.py` file changed. |

#### 3A.3 Python Error Handling

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Specific exceptions** | N/A | No `.py` file changed. The inline CI script handles a zero denominator explicitly (`ci.yml` lines 84-85). |
| **Logging over print** | N/A | The inline CI script uses `print`, which is appropriate for workflow log output. |
| **Invariants at construction** | N/A | No `.py` file changed. |

### Section 3D: JSON Configuration Policy Compliance

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Formatting / schema validation** | N/A | `scripts/dev_tools/format_json` and `validate_json` are absent. The two changed JSON files are push-down owned (manifest and push-down record) and were produced by the push-down tooling in commit `9550ea3`; no hand edit by this feature (`git diff --name-only 9550ea3 HEAD` does not list `.push-down-manifest.json`). |

---

## 4. Language-Specific Unit Test Policy Compliance

### Section 4A: Python Unit Test Policy Compliance

#### 4A.1 Framework and Scope

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Use Pytest** | PASS | Pytest with `pytest-cov` and newly declared `pytest-xdist` (`pyproject.toml` dev group; `poetry.lock` entry; `poetry check --lock` exit 0). |
| **Coverage expectation** | PASS | Repo-wide total from the final-QC artifact: 64.29% line, 44.13% branch, at or above the governing interim thresholds (64%, 44%). No `.py` file changed, so no new-file or modified-file threshold applies. CI result of `Enforce Python coverage thresholds` is recorded as a claim in `## CI Cross-check` and is pending on the reviewed head. |

#### 4A.2 Test Style and Structure

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Focused unit tests** | N/A | No test changed. |
| **Mocking sparingly** | N/A | No test changed. |
| **Organization** | PASS | `testpaths = ["tests"]` in `[tool.pytest.ini_options]`; tests mirror `quicken_helper/`. |

#### 4A.3 Naming and Readability

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Naming conventions** | N/A | No test changed. |
| **Docstrings/comments** | N/A | No test changed. |

#### 4A.4 Running the Toolchain

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Use Pytest** | PASS | **Command:** `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest`<br>**Result:** exit 0 (fail-before exit 4 recorded in `evidence/regression-testing/launcher-fail-before.2026-12-02T13-16.md`). |
| **No Alternative Test Runners** | PASS | Only pytest is used. |

---

## 5. Test Coverage Detail

No function, class, or module was added or changed, so there is no per-component test table. Per-file coverage for all 79 files under `quicken_helper/` is recorded in `evidence/qa-gates/final-qc-pytest.2026-12-02T13-31.md` and is identical to the `Phase 0 baseline`. Seventeen files are individually below 64% line coverage (for example `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py` at 15.07%); each is unchanged on this branch and is tracked by `.dev/potential/2026-12-02-coverage-threshold-increase.md`.

**Not covered:** No change on this branch introduced uncovered lines.

---

## 6. Test Execution Metrics

| Metric | Value | Status |
|--------|-------|--------|
| Total Tests | 417 | PASS |
| Tests Passed | 417 (100%) | PASS |
| Tests Failed | 0 | PASS |
| Execution Time | 5.26s with coverage; 3.11s without | PASS (fast) |
| Average Time per Test | approximately 13 ms | PASS |
| Discovery Time | Not reported separately | N/A |
| Functions/Classes Tested | N/A (no code change) | N/A |
| Test File Size | No test file changed | N/A |
| Code Coverage | 64.29% lines, 44.13% branches | PASS against governing interim thresholds |

---

## 7. Code Quality Checks

**For Python:**

| Check | Command | Result | Status |
|-------|---------|--------|--------|
| Black Formatting | `env -u VIRTUAL_ENV poetry run black --check .` | exit 0; 121 files unchanged | PASS |
| Ruff Linting | `env -u VIRTUAL_ENV poetry run ruff check --no-fix` | exit 0; 0 findings | PASS |
| Pyright Type Checking | `env -u VIRTUAL_ENV poetry run pyright` | exit 0; 0 errors | PASS |
| Pytest Tests | `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov --cov-branch --cov-report=term-missing` | exit 0; 417 passed | PASS |

**Notes:**
The Ruff baseline had 17 UP038 findings in the pushed-down tree `.claude/lib/docs/python/`; they leave lint scope through the `extend-exclude` change and are not production code of this repository. No pre-existing failure remains in scope.

---

## CI Cross-check

Claimed outcomes are taken from local final-QC evidence; the CI run on the reviewed head is pending (concurrent review mode). The orchestrator compares these claims with CI at the reviewed head.

| Check | Claimed outcome | Claimed figure | Head | Source |
|-------|-----------------|----------------|------|--------|
| quality-checks7 / Code Quality & Tests (3.13) | pass | 417 passed; line 64.29%, branch 44.13% | a25b5307f871121660917c273fede2383ec1a688 | `evidence/qa-gates/final-qc-pytest.2026-12-02T13-31.md`, `evidence/qa-gates/final-qc-python-static.2026-12-02T13-30.md` |
| quality-checks7 / Code Quality & Tests (3.13) - step Check formatting (Black) | pass | 0 findings | a25b5307f871121660917c273fede2383ec1a688 | `evidence/qa-gates/final-qc-python-static.2026-12-02T13-30.md` |
| quality-checks7 / Code Quality & Tests (3.13) - step Lint (Ruff) | pass | 0 findings | a25b5307f871121660917c273fede2383ec1a688 | `evidence/qa-gates/final-qc-python-static.2026-12-02T13-30.md` |
| quality-checks7 / Code Quality & Tests (3.13) - step Type check (Pyright) | pass | 0 errors | a25b5307f871121660917c273fede2383ec1a688 | `evidence/qa-gates/final-qc-python-static.2026-12-02T13-30.md` |
| quality-checks7 / Code Quality & Tests (3.13) - step Enforce Python coverage thresholds | pass | line 64.29% >= 64%; branch 44.13% >= 44% | a25b5307f871121660917c273fede2383ec1a688 | `evidence/qa-gates/coverage-comparison.2026-12-02T13-32.md` |
| CI full run | pass | N/A | a25b5307f871121660917c273fede2383ec1a688 | `.github/workflows/ci.yml` lines 106-112 (depends only on the quality job) |
| CI Required Gate | pass | N/A | a25b5307f871121660917c273fede2383ec1a688 | `.github/workflows/ci.yml` lines 114-131 (passes when both needed jobs succeed) |

---

## 8. Gaps and Exceptions

### Identified Gaps

- **modified-workflow-needs-green-run (Blocking, `awaiting_ci`):** `.github/workflows/ci.yml` (whole file rewritten, lines 1-131) and `.github/workflows/devcontainer-ci.yml` (lines 3-6) are modified. No green run of workflow `CI` against head `a25b5307f871121660917c273fede2383ec1a688`, or a qualifying predecessor head, is evidenced (PR-context `CI status (HEAD)`: not available). The orchestrator's S9 CI green gate remains responsible for `ci_gate.conclusion == "success"` with `ci_gate.head_sha` equal to the final PR head before DONE. The awaited workflow is `CI` (checks `quality-checks7 / Code Quality & Tests (3.13)`, `CI full run`, `CI Required Gate`). Because `devcontainer-ci.yml` now triggers only on `.devcontainer/**` changes and `workflow_dispatch`, it is not expected to report on this pull request.
- **AC-25 evidence (non-blocking):** the `validate_push_down_integration` verdict `pass` at the reviewed head is reported by the orchestrator; no feature evidence artifact records it. AC-25 is left unchecked pending a recorded artifact.

### Approved Exceptions

- **Interim coverage thresholds:** root `CLAUDE.md` states line 64% and branch 44% as interim thresholds, derived by the spec Behavior item 2 rule from the measured `Phase 0 baseline` (64.29% / 44.13%). Under the threshold precedence rule in `.claude/rules/general-unit-test.md` and `.claude/rules/quality-tiers.md`, these govern. The increase is tracked in `.dev/potential/2026-12-02-coverage-threshold-increase.md`. No production file is excluded from measurement.
- **Runtime `logs/` precondition:** recorded deviation `evidence/other/deviation-logs-directory.2026-12-02T13-19.md`; defect tracked in `.dev/potential/2026-12-02-import-time-logging-configuration.md`.

### Removed/Skipped Tests

**None.** No test was removed or skipped.

### Other Checks

- Tier classification: `quality-tiers.yml` is absent on the base branch and no tier-classification CI stage exists; not applicable, not a finding.
- Documentation surface check: `docs/documentation-estate/docs-profile.json` is absent; not applicable.
- Process-reduction ledger: `.dev/engineering/process-reductions/` is absent; not applicable.
- File size: no covered file changed; no `config/file-size-baseline.json` added.

---

## 9. Summary of Changes

The branch configures the repository to satisfy the harness 2.0.2 gates (root `CLAUDE.md`, harness-named `CI` workflow, pytest/coverage configuration with `pytest-xdist`, lint scope, hygiene, and documentation archival) without changing any production or test Python module, and carries the owner's TypeScript pack push-down.

---

## 10. Compliance Verdict

### Overall Status: PARTIALLY COMPLIANT - AWAITING_CI

All locally verifiable policy requirements pass. One Blocking finding remains (`modified-workflow-needs-green-run`), classified `awaiting_ci`; it clears when workflow `CI` concludes `success` on the PR head.

---

### Policy-by-Policy Summary

#### General Code Change Policy (Section 2)
- PASS Before Making Changes: issue, research, spec, and preflight-cleared plan present.
- PASS Design Principles: minimal configuration-level changes.
- PASS Module & File Structure: no covered file changed; no baseline file added.
- PASS Naming, Docs, Comments: check names exact; links resolve.
- PASS Toolchain Execution: final QC clean in one pass; CI stage pending.
- PASS Summarize & Document: spec decisions and potential entries recorded.

#### Language-Specific Code Change Policy (Section 3)

**For Python:**
- PASS Tooling & Baseline: Black, Ruff, Pyright clean.
- N/A Python Design & Typing: no `.py` change.
- N/A Error Handling: no `.py` change.

#### General Unit Test Policy (Section 1)
- PASS Core Principles: parallel run deterministic, 417/417.
- PASS Coverage & Scenarios: no regression; governing thresholds met; no exclusions.
- N/A Test Structure: no test change.
- PASS External Dependencies: environment precondition handled and tracked.
- PASS Policy Audit: this document.

#### Language-Specific Unit Test Policy (Section 4)

**For Python:**
- PASS Framework & Scope: pytest with xdist declared.
- N/A Test Style & Structure: no test change.
- N/A Naming & Readability: no test change.
- PASS Toolchain: launcher exit 0.

---

### Metrics Summary

- PASS 417/417 tests passing (100%)
- PASS 64.29% line coverage, 44.13% branch coverage (governing interim thresholds 64% / 44%; no change from baseline)
- PASS No production or test Python file changed
- PASS All local code quality checks passing
- PASS Test execution time: 5.26 seconds with coverage (fast)
- PENDING Green `CI` run on the reviewed head

---

### Recommendation

**Blocked (awaiting CI)**

Merge readiness depends only on the `CI` workflow concluding `success` on the PR head with `quality-checks7 / Code Quality & Tests (3.13)`, `CI full run`, and `CI Required Gate` in bucket `pass` (AC-08, AC-09). No autonomous remediation is required. Record the `validate_push_down_integration` result as a feature evidence artifact before checking off AC-25.

---

## Appendix A: Test Inventory

No test was added, removed, or changed. The existing suite (417 tests under `tests/`) is inventoried by the pytest run recorded in `evidence/qa-gates/final-qc-pytest.2026-12-02T13-31.md`.

---

## Appendix B: Toolchain Commands Reference

Commands whose results this audit relies on (executor-run; read from evidence, not re-run):

```bash
# Formatting
env -u VIRTUAL_ENV poetry run black --check .

# Linting
env -u VIRTUAL_ENV poetry run ruff check --no-fix

# Type checking
env -u VIRTUAL_ENV poetry run pyright

# Testing (launcher) and coverage
env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest
env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov --cov-branch --cov-report=term-missing
```

Commands run by the reviewer (check-only):

```bash
git rev-parse HEAD origin/main
git merge-base HEAD origin/main
git diff --name-status -M 6185eae..HEAD
git log --oneline 6185eae..HEAD
git diff 6185eae..HEAD -- pyproject.toml .gitignore .github/workflows/devcontainer-ci.yml pytest.ini docs/README.md docs/developer-tooling.md
git diff --name-only --diff-filter=AM 6185eae..HEAD   # covered-extension filter: no matches
git diff --name-only 9550ea3 HEAD                     # no manifest key, no .push-down-manifest.json
git show 9550ea3 --stat
git ls-files artifacts
git ls-files .coverage pyright.log pyright_errors.txt gui_errors.txt artifacts/orchestration/orchestrator-state.json artifacts/test-execution/run-scope.pytest.json
git check-ignore -v logs/app.log
git status --porcelain
```

---

**Audit Completed By:** feature-review agent  
**Audit Date:** 2026-12-02  
**Policy Version:** Current (as of audit date)
