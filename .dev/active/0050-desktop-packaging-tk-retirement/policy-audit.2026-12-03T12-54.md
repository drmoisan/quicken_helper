# Policy Compliance Audit: Desktop Packaging and Tk Retirement (Issue #50)

---

**Audit Date:** 2026-12-03  
**Code Under Test:** merge base `2afadf2ba22c49ede8871a1185ca5ade17ba4515` of the base branch `origin/epic/gui-modernization-integration` and reviewed head `7f3ff41acda521b601881b5eb839e4bf7b52c0ee` (branch `feature/desktop-packaging-tk-retirement-50`, pushed; no pull request exists yet); the diff between them lists 96 changed paths  
**Review Type:** Re-review after `AWAITING_CI` (`remediation-inputs.2026-12-03T12-44.md`). The commits after the previous reviewed head `dad1709142f088e867a38de1f99d05926e4bcf16` add only review records, the CI-run evidence record, and one agent-memory file; `git diff --quiet dad1709 375d0dd -- .github desktop quicken_helper tests package.json pyproject.toml electron-builder.yml jest.config.cjs config` exits 0, and `375d0dd..7f3ff41` adds only `evidence/qa-gates/ci-run.2026-12-03T12-52.md`.

**Coverage Metrics by Language:**

| Language | Files Changed | Tests | Test Result | Baseline Coverage | Post-Change Coverage | New Code Coverage |
|----------|--------------|-------|-------------|-------------------|---------------------|-------------------|
| Python (`.py`) | 32 Python files: 2 production files added by rename (`quicken_helper/controllers/transaction_filters.py` from `gui_viewers/helpers.py`, `quicken_helper/utilities/csv_profiles.py` from `gui_viewers/csv_profiles.py`), 4 production files modified (`conversion_pipeline.py`, `io_service.py`, `sidecar/__main__.py`, `quicken_helper/__init__.py`), 10 production files deleted (`quicken_helper/gui_viewers/`); 2 test files added (`tests/controllers/test_transaction_filters.py`, `tests/utilities/test_csv_profiles.py` by rename), 4 test files modified, 12 test files deleted (`tests/gui_viewers/`) | 1323 tests | ✅ 1323 pass, 0 fail; CI `quality-checks7 / Code Quality & Tests (3.13)` success | 96.04% lines, 93.50% branches (`Phase 0 baseline`, 1465 tests, 92 files) | 99.33% lines (4158/4186), 97.60% branches (1179/1208) over 83 files | 100% lines (126/126 lines of the two new files covered, 52/52 branches; every changed line of the four modified files covered) |
| TypeScript (`.ts`) | 5 TypeScript files: 1 production file added (`desktop/main/sidecar-command.ts`), 2 production files modified (`desktop/main/index.ts`, `desktop/main/python-command.ts`), 1 test file added (`tests/desktop/main/sidecar-command.test.ts`), 1 test file modified (`tests/desktop/main/index.test.ts`) | 581 tests in 56 suites | ✅ 581 pass, 0 fail; CI `desktop / TypeScript toolchain` success | 100% lines, 100% branches over 46 files (`Phase 0 baseline`, 572 tests in 55 suites) | 100% lines (1501/1501), 100% branches (875/875) over 47 files | 100% lines (74/74 lines of the new and modified production files covered; 22/22 branches) |
| JavaScript configuration (`.cjs`) | 1 file modified (`jest.config.cjs`: one per-file threshold entry added) | N/A | ✅ Prettier and ESLint clean | N/A (tool configuration, outside `collectCoverageFrom`) | N/A | N/A |
| Configuration and workflow (`.yml`, `.json`, `.toml`) | `.github/workflows/ci.yml`, `electron-builder.yml` (new), `package.json`, `package-lock.json`, `pyproject.toml`, `poetry.lock`, `config/file-size-baseline.json` | N/A | ✅ CI `Workflow lint` success; `Desktop packaging smoke` success; `poetry check --lock` exit 0 | N/A | N/A | N/A |
| Markdown (docs, feature folder, agent memory) | `CLAUDE.md`, `docs/README.md`, `docs/developer-tooling.md`, one potential entry, feature-folder evidence, plan, and review records, four agent-memory files | N/A | N/A (documentation and evidence) | N/A | N/A | N/A |

### Coverage Evidence Checklist

- Python baseline coverage artifact: `.dev/active/0050-desktop-packaging-tk-retirement/evidence/baseline/pytest-coverage-baseline.2026-12-03T12-04.md` (full suite, 1465 tests, 96.04% / 93.50%)
- Python post-change coverage artifact: `.dev/active/0050-desktop-packaging-tk-retirement/evidence/qa-gates/final-qc-pytest.2026-12-03T12-33.md` and `coverage-per-file.2026-12-03T12-35.md`; `artifacts/python/coverage.json` of that full run (4158/4186 lines = 99.33%, 1179/1208 branches = 97.60%; 83 files; no `gui_viewers` entry). CI step `Enforce Python coverage thresholds` succeeded in run 47109545499 on code-identical head `375d0dd`.
- TypeScript baseline coverage artifact: `.dev/active/0050-desktop-packaging-tk-retirement/evidence/baseline/jest-coverage-baseline.2026-12-03T12-05.md` (full Jest run, 572 tests, 100% / 100%)
- TypeScript post-change coverage artifact: `.dev/active/0050-desktop-packaging-tk-retirement/evidence/qa-gates/final-qc-jest.2026-12-03T12-34.md`; `artifacts/typescript/coverage/coverage-summary.json` (1501/1501 lines, 875/875 branches; 47 files)
- PowerShell baseline coverage artifact: N/A - out of scope (no PowerShell file in the branch diff)
- PowerShell post-change coverage artifact: N/A - out of scope (no PowerShell file in the branch diff)
- Per-language comparison summary: section 1.2.1 below

Baseline coverage is read from the plan's `Phase 0 baseline` artifact, one run of the language's gate. No production or test file changed after the final-QC runs, so those runs remain the gate figures for the reviewed head.

Assumption: the agent definition names `coverage/lcov.info` as the TypeScript coverage artifact. This repository configures Jest to write `artifacts/typescript/coverage/` (`jest.config.cjs` `coverageDirectory`). The reviewer reads `coverage-summary.json` of the final-QC full run.

**CI-proven checks:** workflow `CI` run 47109545499 (event `workflow_dispatch`, head `375d0dda539658f94b447d44772a836260273316`, conclusion `success`), verified by the reviewer with `gh run view 47109545499 --json headSha,conclusion,status,event,jobs`. All seven jobs succeeded: `Desktop packaging smoke`, `quality-checks7 / Python 3.13 static`, `desktop / TypeScript toolchain`, `Workflow lint`, `quality-checks7 / Code Quality & Tests (3.13)`, `CI full run`, `CI Required Gate`. The run head differs from the reviewed head only by the evidence file `ci-run.2026-12-03T12-52.md`.

---

## Executive Summary

The branch completes epic #44 child (6) (decisions D12 and D13). It deletes the Tk package `quicken_helper/gui_viewers/` and `tests/gui_viewers/`; relocates the four transaction filters to `quicken_helper/controllers/transaction_filters.py` and `csv_profiles.py` to `quicken_helper/utilities/` with their tests; adds the pure resolver `desktop/main/sidecar-command.ts` and wires it into the Electron main entry for packaged mode; adds `configure_logging()` to the sidecar entry; adds PyInstaller (optional Poetry group `packaging`), `openpyxl` (main), and `electron-builder` (npm dev) with `electron-builder.yml` and the `package*` npm scripts; adds the CI job `Desktop packaging smoke` to `needs` of `CI full run` and `CI Required Gate`; empties `config/file-size-baseline.json`; declines the superseded potential entry; and updates `CLAUDE.md`, `docs/README.md`, and `docs/developer-tooling.md`.

**Policy documents evaluated:**
- ✅ `.claude/rules/general-code-change.md`
- ✅ `.claude/rules/general-unit-test.md`
- ✅ `.claude/rules/quality-tiers.md` (not adopted: `quality-tiers.yml` is absent on the head; tier classification not applicable)
- ✅ `.claude/rules/architecture-boundaries.md` (through `.claude/rules/typescript.md` `## Architecture Boundaries`)
- ✅ `.claude/rules/tonality.md`

**Language-specific policies evaluated:**
- ✅ `.claude/rules/python.md` + `.claude/rules/python-suppressions.md`
- ✅ `.claude/rules/typescript.md` + `.claude/rules/typescript-suppressions.md`
- N/A `.claude/rules/powershell.md` (no `.ps1` or `.psm1` file in the branch diff; the workflow's inline `pwsh` step is reviewed under the CI workflow rule)
- N/A Bash (no `.sh` or `.bats` file in the branch diff)

Toolchain results: the final-QC records show Black (174 files unchanged), Ruff (clean), Pyright (0 errors), `poetry check --lock` (exit 0, one pre-existing advisory warning), Prettier, ESLint, `tsc`, dependency-cruiser (0 violations, 57 modules), pytest (1323 passed), and Jest with coverage (581 passed, every per-file threshold met), each exit 0 in one pass. CI run 47109545499 confirms the same stages on Linux and Windows runners and the new packaging job on `windows-latest`.

The previous blocking finding `modified-workflow-needs-green-run` is resolved: a green run of workflow `CI` exists on a qualifying predecessor head whose workflow, production, test, and configuration files are identical to the reviewed head. No blocking finding remains. Non-blocking notes are listed in `code-review.2026-12-03T12-54.md`.

**Temporary artifacts cleanup:**
- ✅ No temporary or one-time script was added to the repository.
- ✅ No generated output (`artifacts/`, `dist/`, coverage files, PyInstaller spec) is in the diff.
- Scripts created during development: scratch-only.

---

## Rejected Scope Narrowing

None. The delegation names the base branch, merge base, head, feature folder, AC sources, epic manifest, and the CI evidence record, and asks for the full feature-review contract. It does not limit files, languages, or checks. The audit covers the full branch diff against `origin/epic/gui-modernization-integration` (96 paths).

---

## 1. General Unit Test Policy Compliance

### 1.1 Core Principles

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Independence** - Tests run in any order | ✅ PASS | pytest runs with `-n auto`; the autouse fixture `replace_configure_logging` in `tests/sidecar/test_sidecar_main.py` restores both module attributes through `monkeypatch`; `index.test.ts` resets `isPackaged`, deletes `process.resourcesPath`, and calls `jest.restoreAllMocks()` in `afterEach`. |
| **Isolation** - Each test targets single behavior | ✅ PASS | `sidecar-command.test.ts` has one behavior per test (packaged, kept log directory, override, default, blank, development env, undefined entries, no mutation). |
| **Fast Execution** - Tests complete quickly | ✅ PASS | pytest 10 s and Jest 4 s for the full suites (`final-qc-pytest.2026-12-03T12-33.md`, `final-qc-jest.2026-12-03T12-34.md`). |
| **Determinism** - Consistent results | ✅ PASS | The resolver test injects `env` and never reads `process.env`; `path.win32` makes the packaged path host-independent; no timer, clock, or random use added. The CI run reproduced the local results. |
| **Readability & Maintainability** - Clear structure | ✅ PASS | Arrange-Act-Assert comments in every added test; sentence-form titles; docstrings on the Python recorder and fixture. |

### 1.2 Coverage and Scenarios

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Baseline Coverage Documented** | ✅ PASS | **Baseline:** Python 96.04% lines, 93.50% branches; TypeScript 100% lines, 100% branches<br>**Command:** launcher `pytest tests --cov=quicken_helper --cov-branch --cov-context=test`; launcher `jest --coverage`<br>**Artifact:** `evidence/baseline/pytest-coverage-baseline.2026-12-03T12-04.md`, `jest-coverage-baseline.2026-12-03T12-05.md`<br>**Timestamp:** 2026-12-03 12:04 and 12:05 |
| **No Coverage Regression** | ✅ PASS | **Post-change coverage:** Python 99.33% / 97.60%; TypeScript 100% / 100%<br>**Change:** Python +3.29% lines, +4.10% branches; TypeScript +0.00% / +0.00%<br>**Status:** `--compare-all phase0` 0 FAIL (11 DELETED, the `gui_viewers` modules); `--compare-all phase0-jest` 0 FAIL. `--gui-only` found no surviving line covered only by `tests/gui_viewers/` (`gui-only-coverage.2026-12-03T12-11.md`). |
| **Changed Files Meet Thresholds** | ✅ PASS | **Post-change coverage:** every new and modified production file 100% lines and 100% branches (section 1.2.1)<br>**Thresholds:** 85% line, 75% branch (root `CLAUDE.md` `## Coverage Thresholds`)<br>**Status:** PASS |
| **New Code Coverage ≥90%** | ✅ PASS | Python 100% lines (126/126 new-file lines; 52/52 branches); TypeScript 100% lines (74/74; 22/22 branches). |
| **Comprehensive Coverage** | ✅ PASS | The moved filter tests are copied with unchanged assertions; the resolver has eight direct tests; the logging-order test asserts `configure_logging` before `serve`. |
| **Positive Flows** - Valid inputs | ✅ PASS | `packaged mode runs the frozen sidecar with the log directory set`; `development mode uses QUICKEN_HELPER_PYTHON when it is set`; `packaged mode spawns the resolved sidecar hidden`. |
| **Negative Flows** - Invalid inputs | ✅ PASS | `development mode falls back to the default for an empty QUICKEN_HELPER_PYTHON` (empty and blank); `drops undefined environment entries`. |
| **Edge Cases** - Boundary conditions | ✅ PASS | Kept `QUICKEN_HELPER_LOG_DIR`; whitespace-only override; filter date bounds (`test_filter_date_range_bounds`). |
| **Error Handling** - Error paths | ✅ PASS | Inherited filter tests (`test_parse_date_maybe_retries_curly_quotes`, local fallback); the handshake step fails on non-zero exit and on a missing `protocol_version` `1.0`. |
| **Concurrency** - If applicable | ✅ PASS | N/A for the changed units; the sidecar lifecycle is unchanged. |
| **State Transitions** - If applicable | ✅ PASS | Packaged versus development mode in `index.test.ts`. |

### 1.2.1 Per-Language Coverage Comparison

- Python (`.py`): Baseline: 96.04% lines / 93.50% branches (from the `Phase 0 baseline` artifact, 92 files) -> Post-change: 99.33% lines / 97.60% branches (4158/4186 lines, 1179/1208 branches, 83 files). Change: +3.29% lines / +4.10% branches. New/changed-code coverage: 100% lines (126/126 lines of the two new files covered; 52/52 branches; every changed line of the four modified files covered). New files: `quicken_helper/controllers/transaction_filters.py` 100% line and 100% branch (96/96, 48/48); `quicken_helper/utilities/csv_profiles.py` 100% / 100% (30/30, 4/4). Modified files: `quicken_helper/controllers/conversion_pipeline.py` 100% line and 100% branch (93/93, 16/16; Phase 0 100% / 100%); `quicken_helper/controllers/io_service.py` 100% / 100% (65/65, 16/16; Phase 0 100% / 100%); `quicken_helper/sidecar/__main__.py` 100% / 100% (59/59, 10/10; Phase 0 100% / 100%); `quicken_helper/__init__.py` comment-only (0 statements). No regression on changed lines. The rise in the total comes from the deletion of the `gui_viewers` modules (including `scaling.py` at 22.58% / 8.82%) from the denominator; no surviving file dropped. CI step `Enforce Python coverage thresholds`: success (run 47109545499). Governing thresholds: 85% line and 75% branch (root `CLAUDE.md`). Disposition: PASS. Evidence: `evidence/baseline/pytest-coverage-baseline.2026-12-03T12-04.md`, `evidence/qa-gates/final-qc-pytest.2026-12-03T12-33.md`, `evidence/qa-gates/coverage-per-file.2026-12-03T12-35.md`, `artifacts/python/coverage.json`.
- TypeScript (`.ts`): Baseline: 100% lines / 100% branches (from the `Phase 0 baseline` artifact, 46 files) -> Post-change: 100% lines / 100% branches (1501/1501 lines, 875/875 branches, 47 files). Change: +0.00% lines / +0.00% branches. New/changed-code coverage: 100% lines (74/74 lines of the new and modified production files covered; 22/22 branches). New files: `desktop/main/sidecar-command.ts` 100% line and 100% branch (11/11, 6/6), with an explicit per-file threshold entry in `jest.config.cjs`. Modified files: `desktop/main/index.ts` 100% line and 100% branch (51/51, 6/6; Phase 0 100% / 100%); `desktop/main/python-command.ts` 100% / 100% (12/12, 10/10; Phase 0 100% / 100%). No regression on changed lines. Governing thresholds: 85% line and 75% branch (root `CLAUDE.md`). Disposition: PASS. Evidence: `evidence/baseline/jest-coverage-baseline.2026-12-03T12-05.md`, `evidence/qa-gates/final-qc-jest.2026-12-03T12-34.md`, `artifacts/typescript/coverage/coverage-summary.json`.
- PowerShell, C#: zero changed files on the branch; no coverage verdict required.

### 1.3 Test Structure and Diagnostics

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Clear Failure Messages** | ✅ PASS | `toEqual` on full spawn options and env; Python asserts on the recorded event order. |
| **Arrange-Act-Assert Pattern** | ✅ PASS | Present in every added test. |
| **Document Intent** | ✅ PASS | The renamed sidecar import-guard test states its reduced scope (`test_sidecar_modules_import_no_network_or_schema_module`); see the Low note in the code review. |

### 1.4 External Dependencies and Environment

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Avoid External Dependencies** | ✅ PASS | No network, process, or Electron launch in the unit tests (D10); the PyInstaller and electron-builder runs are CI-only. |
| **Use Mocks/Stubs** | ✅ PASS | `ConfigureLoggingRecorder` replaces `configure_logging` so no test writes a log file; the Electron module is mocked in `index.test.ts`. |
| **Environment Stability** | ✅ PASS | No temporary file (search of added lines for `tempfile`, `tmp_path`: 0 matches); `FakePath` kept in `test_csv_profiles.py`. |

### 1.5 Policy Audit Requirement

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Pre-submission Review** | ✅ PASS | This document is the required policy audit for the branch at the reviewed head. |

---

## 2. General Code Change Policy Compliance

### 2.1 Before Making Changes

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Clarify the objective** | ✅ PASS | `issue.md` (Work Mode `full-feature`), `spec.md` (DPK-1 to DPK-15), `user-story.md`, research. |
| **Read existing change plans** | ✅ PASS | `plan.2026-12-03T01-04.md`; DPK-1 parity check recorded before deletion (`parity-precondition.2026-12-03T12-06.md`). |
| **Document the plan** | ✅ PASS | Task checks P1-T2 to P2-T5, phase gates P1 and P2, final-QC records, scope check, self-review, three deviation records, CI-run record. |

### 2.2 Design Principles

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Simplicity first** | ✅ PASS | Declarative `electron-builder.yml`; PyInstaller CLI arguments with no committed spec file; inline smoke steps. |
| **Reusability** | ⚠️ PARTIAL (non-blocking) | The new resolver reuses `resolveInterpreter`, but `desktop/main/python-command.ts` still exports a second `resolveSidecarCommand` that no production module calls (Medium note in the code review; recorded deviation `deviation-resolver-module.2026-12-03T12-20.md`). |
| **Extensibility** | ✅ PASS | The resolver takes every host fact as input. |
| **Separation of concerns** | ✅ PASS | Pure resolver without Electron import; `index.ts` stays thin wiring. |

### 2.3 Module & File Structure

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Cohesive modules** | ✅ PASS | Filters placed in `controllers` (their only consumer), CSV writers in `utilities` (stdlib only), per DPK-3 and DPK-5. |
| **At or below the 800-line hard limit** | ✅ PASS | Logical line counts at the head: largest changed covered file `tests/controllers/test_conversion_pipeline_run.py` 501; largest production file `conversion_pipeline.py` 391. No changed covered file at or above 700 lines; no covered file changed after the previous review. `config/file-size-baseline.json` has an empty `files` object; both removed entries named deleted files (DPK-14); no entry added or increased. |
| **Public vs internal** | ✅ PASS | `definedEntries` and `DEVELOPMENT_ARGS` are module-private; `resolveInterpreter` exported deliberately (recorded). |
| **No circular dependencies** | ✅ PASS | dependency-cruiser 0 violations; `controllers` -> `legacy` direction preserved by DPK-3. |

### 2.4 Naming, Docs, and Comments

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Descriptive names** | ✅ PASS | `resolveLaunchCommand`, `PACKAGED_SIDECAR_EXECUTABLE`, `transaction_filters`. Two exported functions share the name `resolveSidecarCommand` (Medium note). |
| **Docs/docstrings** | ✅ PASS | TSDoc on every exported symbol of `sidecar-command.ts`; `__main__.py` docstrings updated for the logging call. |
| **Comment why, not what** | ✅ PASS | Comments cite DPK-8, DPK-9, DPK-11, DPK-12. |

### 2.5 After Making Changes - Toolchain Execution

| Requirement | Status | Evidence |
|------------|--------|----------|
| **1. Formatting** | ✅ PASS | **Command:** `env -u VIRTUAL_ENV poetry run black --check .`; `npm run format:check`<br>**Result:** Black 174 unchanged; Prettier clean; CI static jobs success |
| **2. Linting** | ✅ PASS | **Command:** `env -u VIRTUAL_ENV poetry run ruff check --no-fix`; `npm run lint`<br>**Result:** Ruff clean; ESLint 0 |
| **3. Type checking** | ✅ PASS | **Command:** `env -u VIRTUAL_ENV poetry run pyright`; `npm run typecheck`<br>**Result:** 0 errors each |
| **4. Architecture boundaries** | ✅ PASS | **Command:** `npm run lint:arch`<br>**Result:** 0 violations (57 modules, 157 dependencies) |
| **5. Testing** | ✅ PASS | **Command:** launcher `pytest tests/ --cov=quicken_helper --cov-branch`; launcher `jest --coverage`<br>**Result:** pytest 1323 passed; Jest 581 passed; CI test jobs success |
| **Full toolchain loop** | ✅ PASS | First-pass clean final QA (no restart). Contract tests run inside Jest; the integration lane (`Desktop packaging smoke`) succeeded in CI run 47109545499. |
| **Explicit reporting** | ✅ PASS | Commands and exit codes under `evidence/baseline/`, `evidence/other/`, `evidence/qa-gates/`. |

### 2.6 Summarize and Document

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Summarize changes** | ✅ PASS | Commit `dad1709` message; `scope-check.2026-12-03T12-35.md`. |
| **Design choices explained** | ✅ PASS | `deviation-merged-tree`, `deviation-resolver-module`, `deviation-sidecar-test-references` records. |
| **Update supporting documents** | ✅ PASS | `CLAUDE.md`, `docs/README.md`, `docs/developer-tooling.md`, potential entry declined with `## Resolution`. |
| **Provide next steps** | ✅ PASS | `pr-statements.2026-12-03T12-37.md` (pull-request text). |

---

## 3. Language-Specific Code Change Policy Compliance

### Section 3A: Python Code Change Policy Compliance

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Black, Ruff, Pyright strict** | ✅ PASS | `final-qc-python-static.2026-12-03T12-33.md`: 0 findings each; CI `quality-checks7 / Python 3.13 static` success; `pythonPlatform = "Windows"` kept. |
| **Type annotations** | ✅ PASS | `ConfigureLoggingRecorder.__call__` and the fixture are annotated. `csv_profiles.py` was moved unchanged (DPK-5); Pyright strict passes. |
| **Suppressions** | ✅ PASS | Search of added lines for `type: ignore`, `noqa`, `pragma: no cover`: 0 matches. One per-file ignore block (for the deleted `probe_tab.py`) was removed. |
| **Error handling** | ✅ PASS | No new handler. The `except Exception` in `write_csv_quicken_mac` is pre-existing and moved unchanged (Info note). |
| **Import side effects** | ✅ PASS | `configure_logging()` is called inside `main()`, not at import; `main()` stays behind `if __name__ == "__main__"`; `tests/test_import_side_effects.py` passes. |
| **Python 3.12 floor** | ✅ PASS | `requires-python` unchanged; `pyinstaller` marker `>=3.12,<3.16` recorded in `task-check.P2-T3.2026-12-03T12-27.md`. |

### Section 3B: TypeScript Code Change Policy Compliance

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Prettier, ESLint, tsc** | ✅ PASS | `final-qc-typescript-static.2026-12-03T12-34.md`; CI `desktop / TypeScript toolchain` success. |
| **Strong typing** | ✅ PASS | No `any`; the only narrowing is a type predicate in `definedEntries`; no `as` assertion added. |
| **Suppressions** | ✅ PASS | Search of added lines for `eslint-disable`, `@ts-expect-error`, `@ts-ignore`, `@ts-nocheck`, `istanbul`: 0 matches. |
| **ES modules** | ✅ PASS | `import` statements only. |
| **Architecture boundaries** | ✅ PASS | `sidecar-command.ts` imports only `node:path`; dependency-cruiser clean. |
| **New dependency** | ✅ PASS | `electron-builder` in `devDependencies` only, named by spec `## Dependencies` and D12. `npm audit` reports one added high finding in a build-time transitive dependency (Medium note in the code review). |

---

## 4. Language-Specific Unit Test Policy Compliance

### Section 4A: Python Unit Test Policy Compliance

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Use pytest; mirrored layout** | ✅ PASS | `tests/controllers/test_transaction_filters.py` mirrors `quicken_helper/controllers/`; `tests/utilities/test_csv_profiles.py` mirrors `quicken_helper/utilities/`; basenames unique. |
| **No temporary files** | ✅ PASS | `FakePath` in-memory; the logging recorder writes nothing. |
| **Removed tests** | ✅ PASS | Only `tests/gui_viewers/` was removed, with its production modules (DPK-2); no test outside it was removed (`final-qc-pytest.2026-12-03T12-33.md`). |

### Section 4B: TypeScript Unit Test Policy Compliance

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Use Jest; `*.test.ts`** | ✅ PASS | `tests/desktop/main/sidecar-command.test.ts`. |
| **Mock reset** | ✅ PASS | `afterEach` with `jest.resetAllMocks()` (and `restoreAllMocks()` in `index.test.ts`). |
| **Per-file thresholds** | ✅ PASS | `desktop/main/sidecar-command.ts` added to `shellProductionFiles`; `collectCoverageFrom` unchanged. |
| **Use the launcher** | ✅ PASS | **Command:** `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest --coverage`<br>**Result:** 581 passed |

---

## 5. Test Coverage Detail

| Test Name | Scenario Type | Lines Covered | Status |
|-----------|--------------|---------------|--------|
| `tests/desktop/main/sidecar-command.test.ts` (8 tests) | Unit: packaged, development, blank, env filtering, no mutation | `sidecar-command.ts` 11/11, 6/6 | ✅ |
| `index.test.ts` `packaged mode spawns the resolved sidecar hidden` (added) and the development assertion on spawn options | Wiring: command, args, `cwd`, `windowsHide`, `shell`, env | `index.ts` 51/51, 6/6 | ✅ |
| `tests/controllers/test_transaction_filters.py` (6 tests) | Moved unit tests, unchanged assertions | `transaction_filters.py` 96/96, 48/48 | ✅ |
| `tests/utilities/test_csv_profiles.py` (2 tests) | Moved unit tests | `csv_profiles.py` 30/30, 4/4 | ✅ |
| `test_main_configures_logging_before_serving` (added) | Order of `configure_logging` and `serve` | `sidecar/__main__.py` 59/59, 10/10 | ✅ |
| `test_conversion_pipeline_run.py` (modified) | `monkeypatch` targets now `transaction_filters` | `conversion_pipeline.py` 93/93, 16/16 | ✅ |
| CI `Desktop packaging smoke` (integration lane) | Frozen sidecar handshake (`protocol_version` `1.0`); packaged executable present | packaging build on `windows-latest` | ✅ |

**Not covered:** none of the added or changed production lines or branches.

---

## 6. Test Execution Metrics

| Metric | Value | Status |
|--------|-------|--------|
| Total Tests | 1323 pytest; 581 Jest | ✅ |
| Tests Passed | 1323 (100%); 581 (100%) | ✅ |
| Tests Failed | 0 | ✅ |
| Execution Time | pytest 10 s; Jest 4 s; CI run 1 min 56 s | ✅ Fast |
| Functions/Classes Tested | every new exported function has a direct test | ✅ |
| Test File Size | largest changed test file 501 logical lines | ✅ PASS (none at or above 700) |
| Code Coverage | Python 99.33% / 97.60%; TypeScript 100% / 100% | ✅ |

---

## 7. Code Quality Checks

**For Python:**

| Check | Command | Result | Status |
|-------|---------|--------|--------|
| Black Formatting | `poetry run black --check .` | 174 files unchanged | ✅ |
| Ruff Linting | `poetry run ruff check --no-fix` | All checks passed | ✅ |
| Pyright Type Checking | `poetry run pyright` | 0 errors, 0 warnings | ✅ |
| Lock consistency | `poetry check --lock` | exit 0 (pre-existing advisory warning) | ✅ |
| Pytest Tests | launcher `pytest tests/ --cov=quicken_helper --cov-branch` | 1323 passed | ✅ |

**For TypeScript:**

| Check | Command | Result | Status |
|-------|---------|--------|--------|
| Prettier | `npm run format:check` | all files formatted | ✅ |
| ESLint | `npm run lint` | 0 findings | ✅ |
| tsc | `npm run typecheck` | 0 errors | ✅ |
| dependency-cruiser | `npm run lint:arch` | 0 violations | ✅ |
| Jest | launcher `jest --coverage` | 581 passed; all per-file thresholds met | ✅ |

**For the workflow:**

| Check | Command | Result | Status |
|-------|---------|--------|--------|
| actionlint | CI `Workflow lint` step `Lint workflows (actionlint)` | success | ✅ |
| SHA pins | CI `Workflow lint` step `Require commit-SHA pinned actions` | success | ✅ |

**Notes:**
Static stages were read from the final-QC artifacts (12:33 and 12:34 UTC) and from CI run 47109545499; they were not re-run by the reviewer.

---

## CI Cross-check

| Check | Claimed outcome | Claimed figure | Head | Source |
|-------|-----------------|----------------|------|--------|
| quality-checks7 / Python 3.13 static | pass | Black, Ruff, Pyright, `poetry check --lock` success | 375d0dda539658f94b447d44772a836260273316 | CI run 47109545499 (`gh run view 47109545499 --json jobs`); `evidence/qa-gates/ci-run.2026-12-03T12-52.md` |
| quality-checks7 / Code Quality & Tests (3.13) | pass | step `Test (Pytest with coverage)` success | 375d0dda539658f94b447d44772a836260273316 | CI run 47109545499; local `final-qc-pytest.2026-12-03T12-33.md` (1323 passed) |
| Enforce Python coverage thresholds (step) | pass | local full run 99.33% line, 97.60% branch against 85% / 75% | 375d0dda539658f94b447d44772a836260273316 | CI run 47109545499 step conclusion success; `artifacts/python/coverage.json` |
| desktop / TypeScript toolchain | pass | Jest 581 passed locally; 100% / 100% | 375d0dda539658f94b447d44772a836260273316 | CI run 47109545499; `final-qc-jest.2026-12-03T12-34.md` |
| Workflow lint | pass | actionlint, SHA pins, dependabot schema success | 375d0dda539658f94b447d44772a836260273316 | CI run 47109545499 step conclusions |
| Desktop packaging smoke | pass | build, handshake, and packaged-executable steps success on `windows-latest` | 375d0dda539658f94b447d44772a836260273316 | CI run 47109545499 step conclusions; `runs-on: windows-latest` in `ci.yml` |
| CI full run | pass | success | 375d0dda539658f94b447d44772a836260273316 | CI run 47109545499 |
| CI Required Gate | pass | success | 375d0dda539658f94b447d44772a836260273316 | CI run 47109545499 |

The reviewed head from `git log -1` is `7f3ff41acda521b601881b5eb839e4bf7b52c0ee`. The CI run head `375d0dd` is its parent; `git diff --name-status 375d0dd..7f3ff41` lists only `A .dev/active/0050-desktop-packaging-tk-retirement/evidence/qa-gates/ci-run.2026-12-03T12-52.md`, a Markdown evidence file that no CI job reads as input. `artifacts/pr_context.summary.txt` was regenerated at head `7f3ff41` with merge base `2afadf2ba22c49ede8871a1185ca5ade17ba4515`. The run was a `workflow_dispatch` run; the pull-request run on the final head is verified at S9 before the merge.

---

## Evidence Location Compliance

- `git diff --name-status 2afadf2..HEAD` lists no path under `artifacts/` (reviewer run). All feature evidence is under `.dev/active/0050-desktop-packaging-tk-retirement/evidence/<kind>/` (`baseline`, `other`, `qa-gates`); the new CI-run record is under `evidence/qa-gates/`.
- `validate_evidence_locations.py --root .` could not run: the repository has no copy of the script. The manual diff scan replaces it. Verdict: PASS.

## Documentation Surface Check

`docs/documentation-estate/docs-profile.json` is absent on the branch head; the check is not applicable and produces no finding.

## Vendored Push-Down Exemptions

No `vendored-coverage-exemptions.json` beside either coverage output. `.push-down-manifest.json` is not in the branch diff. `collectCoverageFrom` and the pytest coverage configuration are unchanged; no `omit` or `exclude` entry was added. Verdict: PASS.

## Other Workflow Rules

- `modified-workflow-needs-green-run`: **satisfied**. `.github/workflows/ci.yml` is modified (new job `desktop-package-smoke`; `needs` of `full-run-marker` and `ci-required-gate` extended). Workflow `CI` run 47109545499 completed with conclusion `success` on `375d0dd`, a predecessor head with the same workflow file and the same code as the reviewed head. The previous `awaiting_ci` finding is closed. The orchestrator's S9 CI green gate remains responsible for `ci_gate.conclusion == "success"` with `ci_gate.head_sha` equal to the final PR head before DONE.
- Process-reduction ledger: `.dev/engineering/process-reductions/` is absent; not applicable.
- Tier classification: `quality-tiers.yml` is absent; not applicable.
- File-size baseline: both removed entries named deleted files; no entry added or increased.
- Epic owner constraints: no production file excluded from coverage; per-file thresholds met; Pyright strict and the 3.12 floor kept; tests deterministic with no temporary files; Python basenames unique; no account user name or host-specific path in added lines (test fixtures use synthetic paths); new dependencies listed with reasons in `pr-statements.2026-12-03T12-37.md` for the pull request body; the four Tk modules were edited only by deletion.
- Harness-managed files: four `.claude/agent-memory/` files are in the diff; none is a key of `.push-down-manifest.json`.
- Owner directives: the delegation carries no `Owner directives:` block; no decision is recorded.

---

## 8. Gaps and Exceptions

### Identified Gaps

- No blocking gap.
- Pending (not defects): AC-11 and AC-19 depend on the pull request body; no pull request exists yet. Their check-off, with the CI-dependent criteria, is owned by the item's orchestrator run at S9.
- Non-blocking: two Medium, three Low, and four Info notes in `code-review.2026-12-03T12-54.md`.

### Approved Exceptions

- Resolver module: a new `sidecar-command.ts` instead of extending `python-command.ts`, recorded in `deviation-resolver-module.2026-12-03T12-20.md` (the AC names the new path).
- Edits to two upstream sidecar test files required by the deletion, recorded in `deviation-sidecar-test-references.2026-12-03T12-13.md`.
- Name and route differences against the merged tree, recorded in `deviation-merged-tree.2026-12-03T12-06.md`.
- No baseline entry, production suppression, or coverage exclusion was added.

### Removed/Skipped Tests

- `tests/gui_viewers/` (11 test modules and `headless_tk.py`) removed with the Tk production modules per DPK-2; the six helper tests were moved to `tests/controllers/test_transaction_filters.py` and the two CSV tests to `tests/utilities/test_csv_profiles.py`. None skipped.

---

## 9. Summary of Changes

The branch removes the Tk interface, relocates its two toolkit-independent helpers with their tests, adds the Windows packaging build (PyInstaller sidecar, electron-builder shell) with a CI smoke job, routes packaged-mode sidecar start-up through a pure resolver, and updates the documentation. Local evidence shows every toolchain stage clean and every new or modified production file at 100% line and branch coverage, and CI run 47109545499 succeeded in every job, including `Desktop packaging smoke` on `windows-latest`.

---

## 10. Compliance Verdict

### Overall Status: ✅ PASS

All policy rows pass at head `7f3ff41`. The previous `awaiting_ci` item is closed by CI run 47109545499.

---

### Policy-by-Policy Summary

#### General Code Change Policy (Section 2)
- ✅ Before Making Changes: parity check recorded before deletion
- ⚠️ Design Principles: duplicate, unused `resolveSidecarCommand` in `python-command.ts` (non-blocking)
- ✅ Module & File Structure: largest changed covered file 501 logical lines; baseline emptied
- ✅ Naming, Docs, Comments
- ✅ Toolchain Execution: one clean final-QA pass; CI green
- ✅ Summarize & Document

#### Language-Specific Code Change Policy (Section 3)
- ✅ Python: Black, Ruff, Pyright strict clean; no suppression added
- ✅ TypeScript: no `any`, no suppression, boundaries clean

#### General Unit Test Policy (Section 1)
- ✅ Core Principles; ✅ Coverage & Scenarios; ✅ Test Structure; ✅ External Dependencies; ✅ Policy Audit

#### Language-Specific Unit Test Policy (Section 4)
- ✅ Python: mirrored, unique basenames, no temporary files
- ✅ TypeScript: Jest with per-file thresholds

---

### Metrics Summary

- ✅ 1323/1323 pytest and 581/581 Jest tests passing
- ✅ Python 99.33% / 97.60%; TypeScript 100% / 100%; every new or modified production file 100% / 100%
- ✅ File size: no changed covered file at or above 700 lines
- ✅ CI run 47109545499: all seven jobs success

---

### Recommendation

**Approve**

1. Open the pull request into `epic/gui-modernization-integration` with the text of `pr-statements.2026-12-03T12-37.md`.
2. At the S9 CI green gate, confirm the pull-request run on the final head and check off the pending criteria.

---

## Appendix A: Test Inventory

- Added: `tests/controllers/test_transaction_filters.py`, `tests/utilities/test_csv_profiles.py` (rename), `tests/desktop/main/sidecar-command.test.ts`
- Modified: `tests/controllers/test_conversion_pipeline_run.py`, `tests/controllers/test_conversion_pipeline_properties.py`, `tests/sidecar/test_sidecar_main.py`, `tests/sidecar/test_sidecar_convert_parity.py`, `tests/desktop/main/index.test.ts`
- Deleted: `tests/gui_viewers/` (12 files)

---

## Appendix B: Toolchain Commands Reference

**For Python:**
```bash
env -u VIRTUAL_ENV poetry run black --check .
env -u VIRTUAL_ENV poetry run ruff check --no-fix
env -u VIRTUAL_ENV poetry run pyright
env -u VIRTUAL_ENV poetry check --lock
env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/ --cov=quicken_helper --cov-branch --cov-report=term-missing
```

**For TypeScript:**
```bash
npm run format:check
npm run lint
npm run typecheck
npm run lint:arch
sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest --coverage
```

**Reviewer verification commands:**
```bash
git rev-parse HEAD
git diff --name-status dad1709..HEAD
git diff --name-status 375d0dd..HEAD
git diff --quiet dad1709 375d0dd -- .github desktop quicken_helper tests package.json pyproject.toml electron-builder.yml jest.config.cjs config
git show 375d0dd:.github/workflows/ci.yml   # runs-on of desktop-package-smoke
gh run view 47109545499 --json headSha,conclusion,status,event,jobs
gh run list --branch feature/desktop-packaging-tk-retirement-50
gh pr list --head feature/desktop-packaging-tk-retirement-50 --state all
```

---

**Audit Completed By:** feature-review agent  
**Audit Date:** 2026-12-03  
**Policy Version:** Current (as of audit date)
