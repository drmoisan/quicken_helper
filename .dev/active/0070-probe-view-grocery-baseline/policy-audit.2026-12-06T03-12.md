# Policy Compliance Audit: Probe View and Grocery Baseline (Issue #70)

---

**Audit Date:** 2026-12-06  
**Code Under Test:** merge base `ed1222128dbf7eddd84ddfe135d66a0e1b672bc3` (the tip of the base branch `origin/epic/all-in-one-helper-integration`, contained in the head) and reviewed head `f634de2b8798628961c84d407ef938e3224e48b6` (branch `feature/probe-view-grocery-baseline-70-exec-r2`); the diff between them lists the changed files (303 files, 31793 insertions, 169 deletions). Merged code head: `8adba9c00d9fd63e0e71e2d85dd4d8fa3808bde6`  
**Review Type:** Re-audit (R5) after remediation cycle 3 (fast-mode merge conflict: merge `8adba9c` of the integration tip with children #65, #68, and #69); epic #62 child in fast mode with `child_ci: integration_only`; no child pull request and no workflow run exist for the branch

**Coverage Metrics by Language:**

| Language | Files Changed | Tests | Test Result | Baseline Coverage | Post-Change Coverage | New Code Coverage |
|----------|--------------|-------|-------------|-------------------|---------------------|-------------------|
| Python (`.py`) | 30 production files (24 added; 6 modified: `categorization/exclusion.py`, `sidecar/context.py`, `sidecar/dispatcher.py`, `storage/catalog.py`, `settings/model.py`, `settings/validation.py`) and their test files under `tests/grocery/`, `tests/sidecar/`, `tests/storage/`, `tests/settings/`, `tests/categorization/` | 4343 tests | ✅ 4343 pass, 0 fail | 99.65% lines, 98.65% branches (`Phase 0 baseline`) | 99.76% lines, 98.77% branches (`final-qc-pytest.2026-12-06T02-53.md`; 14156/14190 lines, 3297/3338 branches) | 100% lines (2244/2244 statements of the 30 changed production files covered), 100% branches |
| TypeScript (`.ts`) | 15 production files added (12 executable, 3 type-only), 2 production files modified (`app.tsx`, `v1-methods.ts`), test files under `tests/desktop/`, `jest.config.cjs` modified | 1265 tests in 121 suites | ✅ 1265 pass, 0 fail | 100% lines, 100% branches (`Phase 0 baseline`) | 100% lines, 100% branches (`final-qc-jest.2026-12-06T02-53.md`; 3456/3456 lines, 2054/2054 branches) | 100% lines (485/485 lines of the 14 changed executable production files covered), 100% branches |
| JSON contracts (`.json`) | 21 added, 5 modified (`common.schema.json` additions only, two settings examples, the handshake example, `package.json` one script line) | Python and TypeScript contract tests | ✅ pass | N/A (data files) | N/A (data files) | N/A |
| Markdown and other | feature folder (plans, evidence, earlier review artifacts), 9 agent-memory files | N/A | N/A | N/A | N/A | N/A |

### Coverage Evidence Checklist

- Python baseline coverage artifact: `.dev/active/0070-probe-view-grocery-baseline/evidence/baseline/pytest-baseline.2026-12-05T13-53.md` (full suite, 99.65% / 98.65%)
- Python post-change coverage artifact: `.dev/active/0070-probe-view-grocery-baseline/evidence/qa-gates/final-qc-pytest.2026-12-06T02-53.md` and `coverage-comparison.2026-12-06T02-58.md`; `artifacts/python/coverage.json` and `artifacts/python/lcov.info` (written by the final full run at 2026-12-06T02-53 UTC; reviewer re-read: 14156/14190 lines, 3297/3338 branches)
- TypeScript baseline coverage artifact: `.dev/active/0070-probe-view-grocery-baseline/evidence/baseline/jest-baseline.2026-12-05T13-53.md` (100% / 100%)
- TypeScript post-change coverage artifact: `.dev/active/0070-probe-view-grocery-baseline/evidence/qa-gates/final-qc-jest.2026-12-06T02-53.md`; `artifacts/typescript/coverage/coverage-summary.json` and `lcov.info` (written by the same final run; reviewer re-read: 3456/3456 lines, 2054/2054 branches)
- PowerShell baseline coverage artifact: N/A - out of scope (no PowerShell file in the branch diff)
- PowerShell post-change coverage artifact: N/A - out of scope (no PowerShell file in the branch diff)
- Per-language comparison summary: section 1.2.1 below

Baseline coverage is read from the plan's `Phase 0 baseline` artifact, one run of the language's gate.

The final-QC pass ran with commit `42fc23e` checked out, whose code tree is that of the merge commit `8adba9c00d9fd63e0e71e2d85dd4d8fa3808bde6`. `8adba9c..f634de2` changes 28 files, all under the feature folder (reviewer `git diff --name-only`: no path outside `.dev/active/0070-probe-view-grocery-baseline/` and `.claude/agent-memory/`), so the final-QC figures apply to the reviewed head. No `.py`, `.ts`, `.tsx`, or `.json` file under `quicken_helper/`, `desktop/`, `tests/`, or `scripts/` is newer than either coverage report (reviewer modification-time scan: 0 files). The reviewer's two selection runs were made without coverage flags and did not rewrite either coverage file (modification times unchanged).

**CI-proven checks:** none. No child pull request or workflow run exists (`child_ci: integration_only`); workflow `CI` first runs on the integration pull request. Format, lint, and type-check results are read from the final-QC static artifacts and were not re-run.

---

## Executive Summary

The branch adds the `probe.run` sidecar method and the QDX Probe view, the `quicken_helper/grocery/` package with storage through catalog migrations, five `grocery.*` sidecar methods with schemas and examples, five further `grocery` settings, and the Grocery Report view. In remediation cycle 3 the branch merged the integration tip, which now carries children #65, #68, and #69 (Target and Walmart order sync and receipt import), with a keep-both resolution of 12 conflicted files.

The merge resolution dropped no registration, dispatcher entry, catalog entry, method name, or test of either side. The reviewer compared every file that differs from both merge parents with each parent: every removed line is a count pin, a docstring or comment that names a count, a test title that names a count or the main-only method set, or the type-only declarations that moved to the integration tip's `v1-categorize.ts`. The count pins equal the values the reviewer derived from the merged tree (57 method schema files, 63 schema files, 52 renderer allowlist entries, 27 sidecar modules, 6 migration providers with the grocery provider last).

Every toolchain stage of both languages is clean in the final pass on the merged code tree, every changed production file measures 100% line and branch coverage, no file exceeds 800 logical lines, and three files are in the 700-line advisory tier (non-blocking Warnings).

No blocking finding remains. One acceptance criterion (S-25) stays unchecked because it includes the CI `Privacy scan` job, which runs on the integration pull request. One evidence statement of this cycle is inaccurate without changing a gate result, and one cross-feature start-up interaction with the #69 sync is handed to the epic (both in the code review, non-blocking).

**Policy documents evaluated:**
- ✅ `.claude/rules/general-code-change.md`
- ✅ `.claude/rules/general-unit-test.md`
- ✅ `.claude/rules/quality-tiers.md` (not adopted: `quality-tiers.yml` is absent at the repository root; tier classification not applicable)
- ✅ `.claude/rules/architecture-boundaries.md`
- ✅ `.claude/rules/tonality.md`

**Language-specific policies evaluated:**
- ✅ `.claude/rules/python.md` + `.claude/rules/python-suppressions.md`
- ✅ `.claude/rules/typescript.md` + `.claude/rules/typescript-suppressions.md`
- N/A `.claude/rules/powershell.md` (no `.ps1` or `.psm1` file in the branch diff)

**Temporary artifacts cleanup:**
- ✅ The executor's helper scripts live under the session scratch directory and are not committed.
- ✅ No generated output (`artifacts/`, coverage files, `.sqlite`, `.db`, `.qif`, `.csv`, `.env`, list backup, or merge leftover) is in the branch diff.
- ✅ The reviewer's scripts are under the session scratch directory. `git status` showed a clean tree before the review artifacts were written.

---

## Rejected Scope Narrowing

The delegation names the diff from the merge base of `origin/epic/all-in-one-helper-integration` and `HEAD` as the scope. No narrowing to a plan, task, phase, file subset, or language was requested, and no caller text was rejected.

The delegation states: "Read format, lint, and type results from the final-QC static artifacts rather than re-running them." This matches the evidence model of the review and skips no check: the results of all three steps are evaluated in sections 2.5 and 7. It is not a scope narrowing.

The delegation lists items to verify in particular (registrations of #65, #68, #69, and #70; minimal change to merged code of other features; the agent-memory union; the `v1-methods.ts` size; the final QA evidence; commit messages). They were verified in addition to the full audit, not in place of it.

---

## 1. General Unit Test Policy Compliance

### 1.1 Core Principles

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Independence** - Tests run in any order | ✅ PASS | Each test builds its own fakes or in-memory database; the full suite passes under `pytest -n auto` and Jest parallel workers. |
| **Isolation** - Each test targets single behavior | ✅ PASS | One mirrored test file per module; the merge kept every test function and `it` case of both sides (no test definition among the removed lines against either parent, apart from two renamed titles). |
| **Fast Execution** - Tests complete quickly | ✅ PASS | pytest 35 s for 4343 tests; Jest 5 s for 1265 tests. |
| **Determinism** - Consistent results | ✅ PASS | Injected clocks; derandomized Hypothesis; the App-level start-up test delivers each answer itself and uses no timer. The merge added no timer or wall-clock read to this branch's tests. |
| **Readability & Maintainability** - Clear structure | ✅ PASS | Descriptive names, docstrings, Arrange-Act-Assert sections. |

### 1.2 Coverage and Scenarios

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Baseline Coverage Documented** | ✅ PASS | **Baseline:** Python 99.65% lines, 98.65% branches; TypeScript 100% / 100%<br>**Artifact:** `evidence/baseline/pytest-baseline.2026-12-05T13-53.md`, `evidence/baseline/jest-baseline.2026-12-05T13-53.md` |
| **No Coverage Regression** | ✅ PASS | **Post-change coverage:** Python 99.76% / 98.77%; TypeScript 100% / 100%<br>**Change:** Python +0.11% lines, +0.12% branches; TypeScript +0.00% / +0.00%<br>**Status:** `coverage-comparison.2026-12-06T02-58.md` has no FAIL row |
| **Changed Files Meet Thresholds** | ✅ PASS | 30 of 30 changed Python production files and 14 of 14 changed executable TypeScript production files at 100% line and 100% branch against 85% line and 75% branch (root `CLAUDE.md`); reviewer re-read of both coverage files found no changed file below 100%. |
| **New Code Coverage ≥90%** | ✅ PASS | Python 100% lines (2244/2244 statements of the changed production files); TypeScript 100% lines (485/485) over the changed executable production files; 100% branches in both. |
| **Comprehensive Coverage** | ✅ PASS | Every production module has a mirrored test file; the composed-behavior tests of cycle 1 are unchanged and pass on the merged head. |
| **Positive Flows** - Valid inputs | ✅ PASS | For example `test_run_without_loaded_qif_sends_one_judgment_request`, `test_research_example_buckets`. |
| **Negative Flows** - Invalid inputs | ✅ PASS | For example `test_correct_is_refused_while_the_list_file_is_invalid`, `test_grocery_methods_reject_unknown_params`; `isAllowedMethod` rejects the two main-only sync methods. |
| **Edge Cases** - Boundary conditions | ✅ PASS | `test_cached_earlier_month_does_not_answer_a_later_published_month`, `test_bounded_run_keeps_stored_transactions_outside_the_range`. |
| **Error Handling** - Error paths | ✅ PASS | `test_failed_request_writes_no_marker`, `test_failed_store_keeps_the_previous_rows`, and the error mapping tests of the handlers. |
| **Concurrency** - If applicable | ✅ PASS | `no view shows a busy error after start-up` and `the analysis start waits when another task is running` pass with the merged `App`, whose Orders view now mounts the Target, Walmart, and receipt panels of #69. |
| **State Transitions** - If applicable | ✅ PASS | Reducer tests of the `opening` and `waiting` phases; service tests that run twice with changed inputs. |

### 1.2.1 Per-Language Coverage Comparison

- Python (`.py`): Baseline: 99.65% lines / 98.65% branches (from the `Phase 0 baseline` artifact) -> Post-change: 99.76% lines / 98.77% branches (full final-QC run; 14156/14190 lines, 3297/3338 branches). Change: +0.11% lines / +0.12% branches. New/changed-code coverage: 100% lines (2244/2244 statements of the 30 changed production files covered) and 100% branches. New files: 24 added production files (21 under `quicken_helper/grocery/`, `sidecar/handlers_grocery.py`, `sidecar/handlers_probe.py`, `sidecar/payloads_grocery.py`), each 100% / 100%. Modified files: `categorization/exclusion.py` (58/58, 12/12), `sidecar/context.py` (153/153, 12/12), `sidecar/dispatcher.py` (103/103, 24/24), `storage/catalog.py` (24/24, 2/2), `settings/model.py` (62/62, 2/2), `settings/validation.py` (81/81, 14/14), each 100% / 100% (Phase 0 100% / 100%). No regression on changed lines. Governing thresholds: 85% line and 75% branch (root `CLAUDE.md`). Disposition: PASS. Evidence: `evidence/baseline/pytest-baseline.2026-12-05T13-53.md`, `evidence/qa-gates/final-qc-pytest.2026-12-06T02-53.md`, `evidence/qa-gates/coverage-comparison.2026-12-06T02-58.md`.
- TypeScript (`.ts`): Baseline: 100% lines / 100% branches (from the `Phase 0 baseline` artifact) -> Post-change: 100% lines / 100% branches (full final-QC run; 3456/3456 lines, 2054/2054 branches). Change: +0.00% lines / +0.00% branches. New/changed-code coverage: 100% lines (485/485 lines of the 14 changed executable production files covered) and 100% branches. New files: five under `desktop/renderer/probe/` and seven under `desktop/renderer/grocery/`, each 100% / 100%; the type-only files `probeApi.ts`, `groceryApi.ts`, and `v1-grocery.ts` have no executable statement and no coverage entry. Modified files: `app.tsx` (31/31, 18/18), `v1-methods.ts` (8/8, 0/0), each 100% / 100% (Phase 0 100% / 100%). No regression on changed lines. Governing thresholds: 85% line and 75% branch (root `CLAUDE.md`). Disposition: PASS. Evidence: `evidence/baseline/jest-baseline.2026-12-05T13-53.md`, `evidence/qa-gates/final-qc-jest.2026-12-06T02-53.md`, `evidence/qa-gates/coverage-comparison.2026-12-06T02-58.md`.
- PowerShell, C#, Bash: zero changed files on the branch; no coverage verdict required.

### 1.3 Test Structure and Diagnostics

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Clear Failure Messages** | ✅ PASS | Assertions compare exact decimal strings, key sets, request lists, sorted method lists, and error codes. |
| **Arrange-Act-Assert Pattern** | ✅ PASS | Section markers in the Python and TypeScript tests, including the merged pin tests. |
| **Document Intent** | ✅ PASS | Test docstrings and `it(...)` titles state scenario and outcome; titles and docstrings that name a count were updated to the merged count. |

### 1.4 External Dependencies and Environment

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Avoid External Dependencies** | ✅ PASS | Injected opener for BLS requests, in-memory SQLite, recording fakes. The reviewer's selection run with `QUICKEN_HELPER_DATA_DIR` set to an empty scratch directory left that directory empty. |
| **Use Mocks/Stubs** | ✅ PASS | `tests/grocery/grocery_fakes.py`, `BusyRuleBridge` over `FakeQuickenHelperApi`; the bridge fake of `probeApiAdapter.test.ts` gained the two `retailerSync` members that the #69 bridge type requires. |
| **Environment Stability** | ✅ PASS | The merge added no temporary file, timer, or wall-clock read to the tests of this branch. |

### 1.5 Policy Audit Requirement

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Pre-submission Review** | ✅ PASS | This document is the policy audit for the reviewed head `f634de2`. |

---

## 2. General Code Change Policy Compliance

### 2.1 Before Making Changes

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Clarify the objective** | ✅ PASS | Issue #70, `spec.md`, `user-story.md`; `remediation-inputs.2026-12-06T02-25.md`. |
| **Read existing change plans** | ✅ PASS | `remediation-plan.2026-12-06T02-25.md` (binding decisions: keep both sides, ordering rule, derived pins, file-size rule). |
| **Document the plan** | ✅ PASS | Every task of the cycle 3 plan is checked against evidence under `evidence/other/` and `evidence/qa-gates/`. |

### 2.2 Design Principles

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Simplicity first** | ✅ PASS | The merge adds registrations only; no behavior of either side was rewritten. |
| **Reusability** | ✅ PASS | The merged `v1-methods.ts` takes the integration tip's `v1-categorize.ts` and keeps no second copy of those declarations. |
| **Extensibility** | ✅ PASS | Tables keep their ordering rule; `grocery_migrations.register`, `PROBE_HANDLERS`, and `GROCERY_HANDLERS` stay last. |
| **Separation of concerns** | ✅ PASS | No file under `desktop/main`, `desktop/preload`, `desktop/shared/ipc`, `quicken_helper/orders/`, `quicken_helper/splits/`, `quicken_helper/categories/`, or `quicken_helper/credentials/` is in the branch diff. |

### 2.3 Module & File Structure

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Cohesive modules** | ✅ PASS | One concern per module under `quicken_helper/grocery/`. |
| **At or below the 800-line hard limit** | ✅ PASS | Reviewer logical line counts over the covered files of the branch diff: `desktop/shared/protocol/v1-methods.ts` 778, `tests/sidecar/test_sidecar_contract.py` 725, `tests/desktop/contracts/protocol-v1.contract.test.ts` 704 (three advisory-tier Warnings in the code review), `quicken_helper/sidecar/context.py` 626. No file above 800; `config/file-size-baseline.json` is not in the branch diff. |
| **Public vs internal** | ✅ PASS | `__all__` in each module; helpers are `_`-prefixed. |
| **No circular dependencies** | ✅ PASS | dependency-cruiser 0 violations (122 modules, 390 dependencies); Pyright clean. |

### 2.4 Naming, Docs, and Comments

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Descriptive names** | ✅ PASS | Domain names from the spec. |
| **Docs/docstrings** | ✅ PASS | The dispatcher module docstring names all 57 served methods by family; `SidecarServices` documents `run_probe` and `grocery_service` beside the fields of the integration tip. |
| **Comment why, not what** | ⚠️ PARTIAL | Carried, non-blocking: in `exclusion.py` the comment above `_CONSTRUCTION_TOKEN` and the `TypeError` text still name `classify_item` as the only constructor (Minor). |

### 2.5 After Making Changes - Toolchain Execution

| Requirement | Status | Evidence |
|------------|--------|----------|
| **1. Formatting** | ✅ PASS | **Command:** `poetry run black --check .`; `npm run format:check`<br>**Result:** 526 files unchanged; Prettier clean |
| **2. Linting** | ✅ PASS | **Command:** `poetry run ruff check --no-fix`; `npm run lint`<br>**Result:** 0 findings each |
| **3. Type checking** | ✅ PASS | **Command:** `poetry run pyright`; `npm run typecheck`<br>**Result:** 0 errors each |
| **4. Architecture boundaries** | ✅ PASS | **Command:** `npm run lint:arch`<br>**Result:** 0 violations |
| **5. Testing** | ✅ PASS | **Command:** launcher `pytest --cov=quicken_helper --cov=scripts --cov-branch --cov-report=term-missing`; launcher `jest --coverage`<br>**Result:** 4343 passed; 1265 passed |
| **Full toolchain loop** | ✅ PASS | One clean pass of every stage on the merged code tree, no restart (`final-qc-*.2026-12-06T02-52.md`, `final-qc-*.2026-12-06T02-53.md`, `local-final-qc.2026-12-06T02-59.md` with `Head: 8adba9c00d9fd63e0e71e2d85dd4d8fa3808bde6` and `EXIT_CODE: 0`). |
| **Explicit reporting** | ⚠️ PARTIAL | Commands, exit codes, and `Head:` lines are in each final-QC artifact. One statement of `final-qc-jest.2026-12-06T02-53.md` (section `Start-up busy re-run`) is inaccurate: it says the retailer panels send no sidecar request at mount, while `useRetailerSync` reads `orders.sync.status` at mount. The gate result is unaffected, because both start-up tests pass with those requests included (Minor, non-blocking; code review). |

### 2.6 Summarize and Document

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Summarize changes** | ✅ PASS | The merge commit message lists the conflicted files by group and the pins. |
| **Design choices explained** | ✅ PASS | `## Binding Decisions` of the cycle 3 plan. |
| **Update supporting documents** | ⚠️ PARTIAL | The feature folder is complete. `CLAUDE.md` `## Architecture` does not list the `grocery` package (Info, non-blocking; carried). |
| **Provide next steps** | ✅ PASS | Section 10 below. |

---

## 3. Language-Specific Code Change Policy Compliance

### Section 3A: Python Code Change Policy Compliance

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Formatting with Black** | ✅ PASS | `final-qc-python-static.2026-12-06T02-52.md` |
| **Linting with Ruff** | ✅ PASS | `All checks passed!` |
| **Type checking with Pyright** | ✅ PASS | 0 errors, 0 warnings, 0 informations |
| **Testing with Pytest** | ✅ PASS | 4343 passed |
| **Strong typing** | ✅ PASS | No `Any` in production code; the merge added no `# type: ignore`. |
| **Suppressions** | ✅ PASS | Unchanged since the previous audit: two `# noqa: S310` comments in `bls.py` in the pre-authorized format; the merge added none on this branch's side. |
| **Specific exceptions** | ✅ PASS | No broad `except`. |
| **New dependencies** | ✅ PASS | `pyproject.toml` and `poetry.lock` are not in the branch diff. |

### Section 3B: TypeScript Code Change Policy Compliance

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Prettier, ESLint, tsc** | ✅ PASS | `final-qc-typescript-static.2026-12-06T02-52.md` |
| **Architecture boundaries** | ✅ PASS | `desktop/preload`, `desktop/main`, and `desktop/shared/ipc` are not in the branch diff; 0 violations. |
| **Suppressions** | ✅ PASS | No `eslint-disable`, `@ts-` directive, or `any` in the lines the merge resolution added. |
| **New dependencies** | ✅ PASS | `package-lock.json` is not in the branch diff; `package.json` changes the `package:sidecar` script line only. |

### Section 3D: JSON Configuration Policy Compliance

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Schema validation** | ✅ PASS | `test_every_example_validates`, `test_dispatcher_messages_validate`, `test_contract_completeness` (63 schema files), `protocol-v1.contract.test.ts`. |
| **Strict JSON only** | ✅ PASS | Parsed by Python `json` and `JSON.parse` in the contract tests. |
| **Pre-existing contracts unchanged** | ✅ PASS | No method schema of the merge base is modified, deleted, or renamed, including those of #65, #68, and #69; `common.schema.json` differs by 76 added lines and 0 removed. |

---

## 4. Language-Specific Unit Test Policy Compliance

### Section 4A: Python Unit Test Policy Compliance

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Use Pytest** | ✅ PASS | pytest with Hypothesis and pytest-xdist, through the launcher. |
| **Coverage expectation** | ✅ PASS | Per-file 100%; repository total from the final-QC artifact 99.76% line, 98.77% branch; CI step `Enforce Python coverage thresholds` pending integration CI (see `## CI Cross-check`). |
| **Organization** | ✅ PASS | `tests/grocery/`, `tests/sidecar/`, and `tests/categorization/` mirror the production packages. |
| **No temporary files** | ✅ PASS | None. |

### Section 4B: TypeScript Unit Test Policy Compliance

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Use Jest; mirrored layout** | ✅ PASS | `tests/desktop/renderer/probe/`, `tests/desktop/renderer/grocery/`, and `tests/desktop/renderer/app.startup-busy.test.tsx` mirror the renderer tree. |
| **Use the launcher** | ✅ PASS | `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest --coverage`; 1265 passed. |
| **Fake timers** | ✅ PASS | No real timer in the tests of this branch. |

---

## 5. Test Coverage Detail

| Module group | Tests | Lines Covered | Status |
|-----------|--------------|---------------|--------|
| `quicken_helper/grocery/` (21 modules) | the test modules under `tests/grocery/` | 100% lines and branches | ✅ |
| `quicken_helper/categorization/exclusion.py` | `tests/categorization/test_exclusion.py` | 100% | ✅ |
| `quicken_helper/sidecar/` probe and grocery handlers, payloads, context, dispatcher | `test_sidecar_handlers_probe.py`, `test_sidecar_probe_parity.py`, `test_sidecar_handlers_grocery.py`, `test_sidecar_payloads_grocery.py`, `test_sidecar_context.py`, `test_sidecar_contract.py`, `test_sidecar_dispatcher.py`, `test_sidecar_main.py`, `test_sidecar_packaging_data.py` | 100% | ✅ |
| `quicken_helper/settings/`, `quicken_helper/storage/catalog.py` | `test_settings_model.py`, `test_settings_validation.py`, `test_sidecar_settings_handlers.py`, `test_storage_catalog.py`, `test_storage_selection.py` | 100% | ✅ |
| `desktop/renderer/probe/`, `desktop/renderer/grocery/`, `app.tsx`, `v1-methods.ts` | the test files under `tests/desktop/renderer/probe/` and `grocery/`, `app.test.tsx`, `app.status-banner.test.tsx`, `app.startup-busy.test.tsx`, protocol and contract tests | 100% | ✅ |

**Not covered:** no uncovered line or branch in a changed production file.

---

## 6. Test Execution Metrics

| Metric | Value | Status |
|--------|-------|--------|
| Total Tests | 4343 pytest and 1265 Jest | ✅ |
| Tests Passed | 100% | ✅ |
| Tests Failed | 0 | ✅ |
| Execution Time | pytest 35 s; Jest 5 s | ✅ Fast |
| Test File Size | largest changed test file 725 logical lines | ✅ PASS |
| Code Coverage | Python 99.76% / 98.77%; TypeScript 100% / 100% | ✅ |

---

## 7. Code Quality Checks

**For Python:**

| Check | Command | Result | Status |
|-------|---------|--------|--------|
| Black Formatting | `poetry run black --check .` | exit 0, 526 files unchanged | ✅ |
| Ruff Linting | `poetry run ruff check --no-fix` | exit 0 | ✅ |
| Pyright Type Checking | `poetry run pyright` | 0 errors, 0 warnings, 0 informations | ✅ |
| Pytest Tests | launcher `pytest --cov=quicken_helper --cov=scripts --cov-branch --cov-report=term-missing` | 4343 passed | ✅ |

**For TypeScript:**

| Check | Command | Result | Status |
|-------|---------|--------|--------|
| Prettier | `npm run format:check` | exit 0 | ✅ |
| ESLint | `npm run lint` | exit 0 | ✅ |
| tsc | `npm run typecheck` | exit 0 | ✅ |
| dependency-cruiser | `npm run lint:arch` | 0 violations | ✅ |
| Jest | launcher `jest --coverage` | 1265 passed | ✅ |
| Renderer build | `npm run build:renderer` | built (89 modules) | ✅ |

**Reviewer runs (check-only):**

| Check | Command | Result | Status |
|-------|---------|--------|--------|
| Privacy scan, range mode to the review head | `env -u VIRTUAL_ENV poetry run python -m scripts.privacy.check_private_data --mode range --base ed1222128dbf7eddd84ddfe135d66a0e1b672bc3 --head HEAD` | EXIT 0; PRV001-PRV012 all 0; baselined 0; stale 0 (generic rules; owner patterns not supplied locally) | ✅ |
| Coverage re-read | scratch script over `artifacts/python/coverage.json` and `artifacts/typescript/coverage/coverage-summary.json` | figures match the final-QC artifacts; no changed production file below 100% | ✅ |
| Derived counts on the merged tree | scratch script: schema files, sidecar modules, method names of `v1-methods.ts` and `v1-review.ts`, `MIGRATION_PROVIDERS` | 57 method schemas, 63 schema files, 27 sidecar modules, 57 TypeScript method names equal to the schema stems, 6 providers with the grocery provider last, 12 handler tables spread in the dispatcher | ✅ |
| Python selection for the merged registrations | launcher `pytest` over `tests/sidecar`, `tests/storage`, and `tests/grocery/test_grocery_migrations.py`, with the data directory set to an empty scratch directory | 1003 passed; the scratch data directory stayed empty | ✅ |
| Jest selection for start-up, probe, protocol, and contract tests | launcher `jest` over `app.startup-busy.test.tsx`, `app.test.tsx`, `tests/desktop/renderer/probe`, `tests/desktop/shared`, `tests/desktop/contracts` | 18 suites, 154 passed | ✅ |
| Merge parents comparison | `git diff -U0` of each of the 22 files that differ from both parents, against `6877160` and against `ed12221` | removed lines are count pins, count-naming docstrings, comments and titles, and the type declarations now imported from `v1-categorize.ts` | ✅ |
| Commit messages | `git log -1 --format=%B` of each of the five commits of `334ac09..HEAD` | no `Claude-Session` line and no session link; each ends with one `Co-Authored-By` line | ✅ |

**Notes:**
Static stages were not re-run by the reviewer; their results are read from the final-QC artifacts on the merged code tree.

---

## CI Cross-check

No child CI run exists: the child has no pull request and dispatches no workflow (`child_ci: integration_only`). Every row below is local evidence; the CI result of each check is pending integration CI.

| Check | Claimed outcome | Claimed figure | Head | Source |
|-------|-----------------|----------------|------|--------|
| quality-checks7 / Python 3.13 static (local equivalent) | pass | Black 526 unchanged; Ruff 0; Pyright 0 errors | f634de2b8798628961c84d407ef938e3224e48b6 | `final-qc-python-static.2026-12-06T02-52.md` on the code tree of `8adba9c`; `8adba9c..f634de2` changes feature-folder files only; pending integration CI |
| quality-checks7 / Code Quality & Tests (3.13) (local equivalent) | pass | pytest 4343 passed | f634de2b8798628961c84d407ef938e3224e48b6 | `final-qc-pytest.2026-12-06T02-53.md`; pending integration CI |
| Enforce Python coverage thresholds (step, local equivalent) | pass | 99.76% line, 98.77% branch against 85% / 75% | f634de2b8798628961c84d407ef938e3224e48b6 | `final-qc-pytest.2026-12-06T02-53.md`; reviewer re-read of `artifacts/python/coverage.json`; pending integration CI |
| desktop / TypeScript toolchain (local equivalent) | pass | Prettier, ESLint, tsc, dependency-cruiser clean; Jest 1265 passed; 100% / 100%; renderer build exit 0 | f634de2b8798628961c84d407ef938e3224e48b6 | `final-qc-typescript-static.2026-12-06T02-52.md`, `final-qc-jest.2026-12-06T02-53.md`; pending integration CI |
| Privacy scan (local equivalent) | pass | range mode to `HEAD` and tree mode PRV001-PRV012 all 0 | f634de2b8798628961c84d407ef938e3224e48b6 | `invariants-privacy.2026-12-06T02-58.md`; reviewer range run; owner-pattern leg (S-25) pending integration CI |
| Desktop packaging smoke | fail | not run (no local run of the frozen sidecar) | f634de2b8798628961c84d407ef938e3224e48b6 | `test_sidecar_packaging_data.py` checks the script text only. Recorded as `fail` because no passing evidence exists; it is pending integration CI, not a failed run |
| Postgres integration (Linux) | fail | not run (merged provider tuple of six packages; no local equivalent, no CI run) | f634de2b8798628961c84d407ef938e3224e48b6 | Diff of `tests/storage/test_storage_postgres_integration.py` (expected versions hold `quicken_helper.grocery` and `quicken_helper.orders.adapters`). Recorded as `fail` because no passing evidence exists; it is pending integration CI, not a failed run |

The reviewed head from `git log -1 --format=%H` is `f634de2b8798628961c84d407ef938e3224e48b6`.

---

## Evidence Location Compliance

- All evidence files on the branch are under `.dev/active/0070-probe-view-grocery-baseline/evidence/<kind>/` (`baseline`, `remediation-baseline`, `qa-gates`, `other`). No path in the branch diff is under `artifacts/baselines/`, `artifacts/qa/`, `artifacts/evidence/`, or `artifacts/coverage/` (reviewer scan of the changed-path list: no match).
- `validate_evidence_locations.py` is not present in this repository; the manual diff scan replaces it. Verdict: PASS.

## Documentation Surface Check

`docs/documentation-estate/docs-profile.json` is absent on the branch head; the check is not applicable and produces no finding.

## Vendored Push-Down Exemptions

No `vendored-coverage-exemptions.json` beside either coverage output. `.push-down-manifest.json` is not in the branch diff. `jest.config.cjs` differs from the integration tip by 26 added lines and 0 removed (the two threshold lists of this branch and their two spreads) and from the pre-merge branch by 28 added lines and 0 removed (the `retailerSyncProductionFiles` list of #69 and its spread); no `omit`, `exclude`, or `coveragePathIgnorePatterns` entry was added. Verdict: PASS.

## Agent-Memory Content Review

| File | Change | Tone | Personal data | Secrets | Status |
|------|--------|------|---------------|---------|--------|
| `.claude/agent-memory/feature-review/project_all_in_one_epic_review_checks.md` | union of both merge sides: 2 lines added against the branch parent, 4 against the integration tip, 0 removed against either; one frontmatter block | neutral, factual | none | none | ✅ PASS |
| `.claude/agent-memory/feature-review/MEMORY.md` | index line of the union file | neutral | none | none | ✅ PASS |
| `.claude/agent-memory/atomic-executor/MEMORY.md` | index lines of both sides (5 added against the branch parent, 4 against the tip, 0 removed) | neutral | none | none | ✅ PASS |
| `.claude/agent-memory/atomic-executor/project_*.md` (four files) | reviewed in the earlier audits; unchanged by the merge | neutral, factual | none | none | ✅ PASS |
| `.claude/agent-memory/atomic-planner/feedback_plan_design_traps.md` | entries of both sides (0 removed against either parent) | neutral, factual | none | none | ✅ PASS |
| `.claude/agent-memory/orchestrator/project_commit_memory_before_final_review.md` | this branch's entry | neutral, factual | none | none | ✅ PASS |

## Other Workflow Rules

- CI-dependent items (the owner-pattern leg of the `Privacy scan` job, `Desktop packaging smoke`, the Postgres apply of the merged provider tuple) are non-blocking pending-integration-CI items under `child_ci: integration_only` and fast mode. One acceptance criterion (S-25) stays unchecked for the `Privacy scan` job.
- Design-mode item DM-1: exactly one upstream file is in the branch diff, `quicken_helper/categorization/exclusion.py`.
- Merged code of other features: against the integration tip, the production files of other features differ only by this branch's registrations (`dispatcher.py` two imports, two spreads, and the docstring count; `catalog.py` one import and one tuple entry; `context.py` three imports, two fields, and their docstring; `v1-methods.ts` the grocery and probe entries and the grocery settings types; `jest.config.cjs` two lists). No file under `desktop/main`, `desktop/preload`, `desktop/shared/ipc`, `desktop/renderer/orders`, or `quicken_helper/orders` is in the branch diff.
- Commit trailers: none of the five commits of `334ac09..HEAD` holds a `Claude-Session` line or a session link; the range-mode privacy scan over `ed12221..HEAD` reports PRV006 = 0.
- Owner directives: the delegation carries OD-29 (`accept_nonblocking_deviation`). It is honored: the trailer deviation in the earlier commit history is recorded as accepted and is not a finding. Decision line: `OWNER-DIRECTIVE-DECISION: OD-29 | accept_nonblocking_deviation | honored | 2026-12-06T03:04:38Z | The Claude-Session trailers already in the commit history are recorded as a non-blocking deviation in earlier reviews; this review does not raise them as a blocker and checks that commits after 334ac09 carry no such trailer.`
- Tier classification: `quality-tiers.yml` is absent; not applicable.
- File-size baseline: unchanged.

---

## 8. Gaps and Exceptions

### Identified Gaps

- Blocking: none.
- Non-blocking notes are listed in `code-review.2026-12-06T03-12.md` (one Medium epic hand-off, five Minor, five Info, three file-size Warnings).
- Pending integration CI (non-blocking): `Privacy scan` with owner patterns (S-25), `Desktop packaging smoke`, `Postgres integration (Linux)`.

### Approved Exceptions

- OD-29: the commit-trailer deviation in the earlier commit history is accepted by the owner. No commit of `334ac09..HEAD` carries it.

### Removed/Skipped Tests

- None removed or skipped by the merge. Two test titles were renamed to the merged meaning: `METHOD_NAMES lists the fifty-seven v1 methods` and `renderer allowlist equals method map keys minus main-only methods` (the latter now also asserts the five main-only method names).

---

## 9. Summary of Changes

The branch adds the QDX Probe view with `probe.run`, the grocery analysis package with its storage, five `grocery.*` sidecar methods with contracts, five further grocery settings, and the Grocery Report view for epic #62 child 8, merged with the registrations of children #65, #68, and #69.

---

## 10. Compliance Verdict

### Overall Status: ✅ COMPLIANT

Toolchain, coverage, file-size, suppression, dependency, evidence-location, and privacy checks pass on the merged head. The merge kept both sides in every union file, and the pins match the merged tree. No blocking finding remains; the open items are non-blocking notes and three checks pending integration CI.

---

### Policy-by-Policy Summary

#### General Code Change Policy (Section 2)
- ✅ Before Making Changes: objective, plan, and binding decisions recorded
- ✅ Design Principles: registrations only; no behavior rewritten
- ✅ Module & File Structure: no file above 800 lines; three advisory Warnings
- ⚠️ Naming, Docs, Comments: one stale comment and error text in `exclusion.py` (non-blocking)
- ⚠️ Toolchain Execution: clean final pass; one inaccurate evidence sentence (non-blocking)
- ⚠️ Summarize & Document: `CLAUDE.md` architecture list (non-blocking)

#### Language-Specific Code Change Policy (Section 3)
- ✅ Python; ✅ TypeScript; ✅ JSON contracts

#### General Unit Test Policy (Section 1)
- ✅ Core Principles; ✅ Coverage & Scenarios; ✅ Test Structure; ✅ External Dependencies; ✅ Policy Audit

#### Language-Specific Unit Test Policy (Section 4)
- ✅ Python; ✅ TypeScript

---

### Recommendation

**Accept the child as done; confirm the pending checks on the integration pull request.**

1. On the integration pull request, confirm `Privacy scan` (then check S-25), `Desktop packaging smoke`, `Postgres integration (Linux)`, `desktop / TypeScript toolchain`, and `CI Required Gate`.
2. At the epic level, decide how the #69 start-up sync and the #70 start-up analysis share the single task slot of the sidecar (code review, Medium hand-off).
3. Split `desktop/shared/protocol/v1-methods.ts` (778 lines) before it reaches the hard limit.

---

## Appendix A: Test Inventory

- Python tests added: `tests/grocery/` (support modules and test modules), `tests/sidecar/` (`grocery_handler_support.py`, `test_sidecar_handlers_grocery.py`, `test_sidecar_handlers_probe.py`, `test_sidecar_payloads_grocery.py`, `test_sidecar_probe_parity.py`, `test_sidecar_packaging_data.py`).
- Python tests modified: `tests/categorization/test_exclusion.py`, `tests/sidecar/sidecar_harness.py`, `test_sidecar_context.py`, `test_sidecar_contract.py`, `test_sidecar_dispatcher.py`, `test_sidecar_main.py`, `test_sidecar_settings_handlers.py`, `tests/settings/test_settings_model.py`, `test_settings_validation.py`, `tests/storage/test_storage_catalog.py`, `test_storage_postgres_integration.py`, `test_storage_selection.py`.
- TypeScript tests added: `tests/desktop/renderer/probe/` (4 test files and `fakeProbeApi.ts`), `tests/desktop/renderer/grocery/` (6 test files, `fakeGroceryApi.ts`, `groceryFixtures.ts`), `tests/desktop/contracts/grocery-fixtures.ts`, `tests/desktop/renderer/app.startup-busy.test.tsx`. Modified: `protocol-v1.contract.test.ts`, `app.test.tsx`, `app.status-banner.test.tsx`, `channels.test.ts`, `v1-methods.test.ts`.
- No test removed or skipped.

---

## Appendix B: Toolchain Commands Reference

**Reviewer verification commands:**
```bash
git log --format='%h %p | %s' 334ac09..HEAD --first-parent
git diff --shortstat ed12221..HEAD
git diff --name-status ed12221..HEAD
git diff -U0 6877160 8adba9c -- <each file that differs from both parents>
git diff -U0 ed12221 8adba9c -- <each file that differs from both parents>
env -u VIRTUAL_ENV poetry run python -m scripts.privacy.check_private_data --mode range --base ed1222128dbf7eddd84ddfe135d66a0e1b672bc3 --head HEAD
python <scratch>/issue-70/review3/m1.py overview
python <scratch>/issue-70/review3/m1.py removed
python <scratch>/issue-70/review3/m1.py sizes
python <scratch>/issue-70/review3/m2.py
QUICKEN_HELPER_DATA_DIR=<scratch>/issue-70/review3/datadir env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/sidecar tests/storage tests/grocery/test_grocery_migrations.py -q
sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest tests/desktop/renderer/app.startup-busy.test.tsx tests/desktop/renderer/app.test.tsx tests/desktop/renderer/probe tests/desktop/shared tests/desktop/contracts
date -u +%Y-%m-%dT%H-%M
```

---

**Audit Completed By:** feature-review agent  
**Audit Date:** 2026-12-06  
**Policy Version:** Current (as of audit date)
