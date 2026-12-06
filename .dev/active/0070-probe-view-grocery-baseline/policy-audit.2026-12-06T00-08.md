# Policy Compliance Audit: Probe View and Grocery Baseline (Issue #70)

---

**Audit Date:** 2026-12-06  
**Code Under Test:** merge base `31e0ea028d6401993e8132d82cf971756691e0bc` of the base branch `origin/epic/all-in-one-helper-integration` and reviewed head `6cb664db43bae4c7db3b4328f7820f8a1377f6dc` (branch `feature/probe-view-grocery-baseline-70-exec-r1`); the diff between them lists the changed files (193 files, 24129 insertions, 155 deletions)  
**Review Type:** Initial full review (epic #62 child in fast mode with `child_ci: integration_only`; no child pull request and no workflow run exist for the branch)

**Coverage Metrics by Language:**

| Language | Files Changed | Tests | Test Result | Baseline Coverage | Post-Change Coverage | New Code Coverage |
|----------|--------------|-------|-------------|-------------------|---------------------|-------------------|
| Python (`.py`) | 72 Python files: 24 production files added, 5 production files modified (`sidecar/context.py`, `sidecar/dispatcher.py`, `storage/catalog.py`, `settings/model.py`, `settings/validation.py`), 43 test files added or modified | 3538 tests | ✅ 3538 pass, 0 fail | 99.65% lines, 98.65% branches (`Phase 0 baseline`) | 99.71% lines, 98.83% branches (`final-qc-pytest.2026-12-05T23-52.md`; 10890/10922 lines, 2613/2644 branches) | 100% lines (1689/1689 new production lines covered), 100% branches (354/354) |
| TypeScript (`.ts`) | 15 production files added (12 executable, 3 type-only), 2 production files modified (`app.tsx`, `v1-methods.ts`), 21 test files added or modified, `jest.config.cjs` modified | 930 tests in 87 suites | ✅ 930 pass, 0 fail | 100% lines, 100% branches (`Phase 0 baseline`) | 100% lines, 100% branches (`final-qc-jest.2026-12-05T23-52.md`; 2336/2336 lines, 1434/1434 branches) | 100% lines (437/437 new production lines covered), 100% branches (367/367) |
| JSON contracts (`.json`) | 20 added, 4 modified (`common.schema.json` additions only, two settings examples, the handshake example); 1 list resource added | Python and TypeScript contract tests | ✅ pass | N/A (data files) | N/A (data files) | N/A |
| Markdown and other | feature folder, 3 agent-memory files, `package.json` (one script line) | N/A | N/A | N/A | N/A | N/A |

### Coverage Evidence Checklist

- Python baseline coverage artifact: `.dev/active/0070-probe-view-grocery-baseline/evidence/baseline/pytest-baseline.2026-12-05T13-53.md` (full suite, 99.65% / 98.65%)
- Python post-change coverage artifact: `.dev/active/0070-probe-view-grocery-baseline/evidence/qa-gates/final-qc-pytest.2026-12-05T23-52.md` and `coverage-comparison.2026-12-05T23-52.md`; `artifacts/python/coverage.json` and `artifacts/python/lcov.info` (written 2026-12-05T23-49 UTC by the final full run; reviewer re-read: 10890/10922 lines, 2613/2644 branches)
- TypeScript baseline coverage artifact: `.dev/active/0070-probe-view-grocery-baseline/evidence/baseline/jest-baseline.2026-12-05T13-53.md` (100% / 100%)
- TypeScript post-change coverage artifact: `.dev/active/0070-probe-view-grocery-baseline/evidence/qa-gates/final-qc-jest.2026-12-05T23-52.md`; `artifacts/typescript/coverage/coverage-summary.json` and `lcov.info` (written by the same final run; reviewer re-read: 2336/2336 lines, 1434/1434 branches)
- PowerShell baseline coverage artifact: N/A - out of scope (no PowerShell file in the branch diff)
- PowerShell post-change coverage artifact: N/A - out of scope (no PowerShell file in the branch diff)
- Per-language comparison summary: section 1.2.1 below

Baseline coverage is read from the plan's `Phase 0 baseline` artifact, one run of the language's gate.

The final-QC pass ran on the code head `87c168720380a163435b4ec2fc5fa786798802ff`. `87c1687..6cb664d` adds feature-folder evidence and checks boxes in the plan, `spec.md`, and `user-story.md` only, so the final-QC figures apply to the reviewed head. No file under `quicken_helper/`, `desktop/`, or `tests/` is newer than `artifacts/python/coverage.json`.

**CI-proven checks:** none. No child pull request or workflow run exists (`child_ci: integration_only`); workflow `CI` first runs on the integration pull request. Format, lint, and type-check results are read from the final-QC static artifacts and were not re-run.

---

## Executive Summary

The branch adds the `probe.run` sidecar method and the QDX Probe view, the `quicken_helper/grocery/` package with storage through catalog migrations, five `grocery.*` sidecar methods with schemas and examples, five further `grocery` settings, and the Grocery Report view. Every toolchain stage of both languages is clean in the final pass, every changed production file measures 100% line and branch coverage, no file exceeds 800 logical lines, and one file is in the 700-line advisory tier (`desktop/shared/protocol/v1-methods.ts`, 784 lines, non-blocking Warning).

Four blocking findings are raised, all on the behavior of the composed feature rather than on a policy gate: `grocery-judgment-unreachable-in-app`, `bls-cache-returns-earlier-month`, `stale-grocery-rows-in-report`, and `startup-analysis-busies-sidecar`. Details and reproduction evidence are in `code-review.2026-12-06T00-08.md` and `remediation-inputs.2026-12-06T00-08.md`.

**Policy documents evaluated:**
- ✅ `.claude/rules/general-code-change.md`
- ✅ `.claude/rules/general-unit-test.md`
- ✅ `.claude/rules/quality-tiers.md` (not adopted: `quality-tiers.yml` is absent at the repository root on the base branch; tier classification not applicable)
- ✅ `.claude/rules/self-explanatory-code-commenting.md`
- ✅ `.claude/rules/tonality.md`

**Language-specific policies evaluated:**
- ✅ `.claude/rules/python.md` + `.claude/rules/python-suppressions.md`
- ✅ `.claude/rules/typescript.md` + `.claude/rules/typescript-suppressions.md`
- N/A `.claude/rules/powershell.md` (no `.ps1` or `.psm1` file in the branch diff)

**Temporary artifacts cleanup:**
- ✅ The executor's helper scripts live under the session scratch directory and are not committed.
- ✅ No generated output (`artifacts/`, coverage files, `.sqlite`, `.db`, `.qif`, `.csv`, `.env`) is in the branch diff.
- ✅ The reviewer's reproduction scripts are under the session scratch directory; one Jest reproduction file was created under `tests/desktop/renderer/`, run once, and deleted. `git status` shows only the review artifacts and four unchecked acceptance-criteria boxes.

---

## Rejected Scope Narrowing

The delegation names the branch diff from the merge base `31e0ea02` to the head `6cb664d` as the scope. No narrowing to a plan, task, phase, file subset, or language was requested, and no caller text was rejected.

The delegation states: "Classify any finding that depends only on integration CI as remediability `awaiting_ci`, not `autonomous`." This is a classification rule, not a scope narrowing. No blocking finding of this review depends only on integration CI; the CI-dependent items are recorded as non-blocking pending-integration-CI items, as in the earlier children of epic #62.

---

## 1. General Unit Test Policy Compliance

### 1.1 Core Principles

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Independence** - Tests run in any order | ✅ PASS | Each test builds its own fakes or in-memory database; the full suite passes under `pytest -n auto` and Jest parallel workers. |
| **Isolation** - Each test targets single behavior | ✅ PASS | One mirrored test file per module; one behavior per test, with parametrized matrices for units and error codes. |
| **Fast Execution** - Tests complete quickly | ✅ PASS | pytest 36.98 s for 3538 tests; Jest 4.047 s for 930 tests. |
| **Determinism** - Consistent results | ✅ PASS | Hypothesis with `derandomize=True` and `database=None`; injected clocks in `bls.py` and `repository.py`; no real timer or wall-clock read in the added tests (reviewer search of the diff). |
| **Readability & Maintainability** - Clear structure | ✅ PASS | Descriptive names, docstrings, Arrange-Act-Assert sections in the TypeScript tests. |

### 1.2 Coverage and Scenarios

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Baseline Coverage Documented** | ✅ PASS | **Baseline:** Python 99.65% lines, 98.65% branches; TypeScript 100% / 100%<br>**Artifact:** `evidence/baseline/pytest-baseline.2026-12-05T13-53.md`, `evidence/baseline/jest-baseline.2026-12-05T13-53.md` |
| **No Coverage Regression** | ✅ PASS | **Post-change coverage:** Python 99.71% / 98.83%; TypeScript 100% / 100%<br>**Change:** Python +0.06% lines, +0.18% branches; TypeScript +0.00% / +0.00%<br>**Status:** `coverage-comparison.2026-12-05T23-52.md` has no FAIL row |
| **Changed Files Meet Thresholds** | ✅ PASS | 29 of 29 changed Python production files and 14 of 14 changed executable TypeScript production files at 100% line and 100% branch against 85% line and 75% branch (root `CLAUDE.md`); reviewer re-read of both coverage files found no changed file below 100%. |
| **New Code Coverage ≥90%** | ✅ PASS | Python 100% lines (1689/1689) and 100% branches (354/354) over the 24 new production files; TypeScript 100% lines (437/437) and 100% branches (367/367) over the 12 new executable production files. |
| **Comprehensive Coverage** | ⚠️ PARTIAL | Every production module has a mirrored test file and no line or branch is uncovered. Four composed behaviors are untested and defective (blocking findings 1 to 4). |
| **Positive Flows** - Valid inputs | ✅ PASS | For example `test_research_example_buckets`, `test_list_match_precedes_judgment`, `test_probe_run_report_paths_follow_cli_derivation`, `invokes grocery.analysis.run once on open across a re-render`. |
| **Negative Flows** - Invalid inputs | ✅ PASS | For example `test_grocery_methods_reject_unknown_params`, `test_invalid_table_reported_and_ignored`, `test_model_rejects_non_decimal_or_negative_amount`. |
| **Edge Cases** - Boundary conditions | ⚠️ PARTIAL | Rounding, cache refresh boundary, date-range bounds, and orphan deposits are tested. No test asks the BLS source for two purchase months of one series (finding 2). |
| **Error Handling** - Error paths | ✅ PASS | `test_probe_run_maps_os_error_to_32003`, `test_probe_run_maps_bad_zip_to_32603`, `test_failure_falls_back_to_cache_then_none`, `test_grocery_methods_map_storage_unavailable_to_32002`. |
| **Concurrency** - If applicable | ⚠️ PARTIAL | `test_grocery_sync_method_is_busy_while_task_runs` and the cancellation tests exist. No test covers the other views while the automatic analysis task is open (finding 4). |
| **State Transitions** - If applicable | ⚠️ PARTIAL | Reducer transitions and incremental and `reanalyze` runs are tested. No test runs the service after a fallback judgment or after the item set changed (findings 1 and 3). |

### 1.2.1 Per-Language Coverage Comparison

- Python (`.py`): Baseline: 99.65% lines / 98.65% branches (from the `Phase 0 baseline` artifact) -> Post-change: 99.71% lines / 98.83% branches (full final-QC run; 10890/10922 lines, 2613/2644 branches). Change: +0.06% lines / +0.18% branches. New/changed-code coverage: 100% lines (1689/1689 new production lines covered) and 100% branches (354/354). New files: 24 added production files (21 under `quicken_helper/grocery/`, `sidecar/handlers_grocery.py`, `sidecar/handlers_probe.py`, `sidecar/payloads_grocery.py`), each 100% / 100%. Modified files: `sidecar/context.py`, `sidecar/dispatcher.py`, `storage/catalog.py`, `settings/model.py`, `settings/validation.py` each 100% / 100% (Phase 0 100% / 100%). No regression on changed lines. Governing thresholds: 85% line and 75% branch (root `CLAUDE.md`). Disposition: PASS. Evidence: `evidence/baseline/pytest-baseline.2026-12-05T13-53.md`, `evidence/qa-gates/final-qc-pytest.2026-12-05T23-52.md`, `evidence/qa-gates/coverage-comparison.2026-12-05T23-52.md`.
- TypeScript (`.ts`): Baseline: 100% lines / 100% branches (from the `Phase 0 baseline` artifact) -> Post-change: 100% lines / 100% branches (full final-QC run; 2336/2336 lines, 1434/1434 branches). Change: +0.00% lines / +0.00% branches. New/changed-code coverage: 100% lines (437/437 new production lines covered) and 100% branches (367/367). New files: five under `desktop/renderer/probe/` and seven under `desktop/renderer/grocery/`, each 100% / 100%; the type-only files `probeApi.ts`, `groceryApi.ts`, and `v1-grocery.ts` have no executable statement and no coverage entry. Modified files: `app.tsx`, `v1-methods.ts` each 100% / 100% (Phase 0 100% / 100%). No regression on changed lines. Governing thresholds: 85% line and 75% branch (root `CLAUDE.md`). Disposition: PASS. Evidence: `evidence/baseline/jest-baseline.2026-12-05T13-53.md`, `evidence/qa-gates/final-qc-jest.2026-12-05T23-52.md`, `evidence/qa-gates/coverage-comparison.2026-12-05T23-52.md`.
- PowerShell, C#, Bash: zero changed files on the branch; no coverage verdict required.

### 1.3 Test Structure and Diagnostics

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Clear Failure Messages** | ✅ PASS | Assertions compare exact decimal strings, key sets, and error codes. |
| **Arrange-Act-Assert Pattern** | ✅ PASS | Section markers in the TypeScript tests; the same order in the Python tests. |
| **Document Intent** | ✅ PASS | Test docstrings and `it(...)` titles state scenario and outcome. |

### 1.4 External Dependencies and Environment

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Avoid External Dependencies** | ✅ PASS | BLS requests go through an injected opener with canned payloads; storage tests use in-memory SQLite; the default opener is tested by patching `urlopen` in the production module. |
| **Use Mocks/Stubs** | ✅ PASS | `tests/grocery/grocery_fakes.py`, `fakeProbeApi.ts`, `fakeGroceryApi.ts`, an injected in-memory file store. |
| **Environment Stability** | ✅ PASS | Reviewer search of the test diff for `tmp_path`, `tempfile`, `mkdtemp`, `time.sleep`, `setTimeout`, `Date.now`, and `writeFileSync`: no match. |

### 1.5 Policy Audit Requirement

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Pre-submission Review** | ✅ PASS | This document is the policy audit for the reviewed head `6cb664d`. |

---

## 2. General Code Change Policy Compliance

### 2.1 Before Making Changes

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Clarify the objective** | ✅ PASS | Issue #70, `spec.md`, `user-story.md`. |
| **Read existing change plans** | ✅ PASS | `evidence/other/upstream-binding-map.2026-12-05T13-45.md`, `upstream-reconciliation.2026-12-05T13-46.md`, `plan-revision-decisions.2026-12-05T13-55.md`. |
| **Document the plan** | ✅ PASS | `plan.2026-12-03T12-09.md` (v1.6), every task checked against evidence. |

### 2.2 Design Principles

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Simplicity first** | ✅ PASS | Small pure modules; adapters are thin. |
| **Reusability** | ✅ PASS | Reuses the task runner, `ParamReader`, the upstream request builder, `upsert`, and the categories file store. |
| **Extensibility** | ✅ PASS | `Protocol` ports in `ports.py`; price sources form an ordered chain. |
| **Separation of concerns** | ⚠️ PARTIAL | Pure modules import no I/O module (`test_pure_grocery_modules_import_no_io_module`). The composed behavior depends on session state that the view's single start does not provide (finding 1), and the automatic task interferes with other views (finding 4). |

### 2.3 Module & File Structure

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Cohesive modules** | ✅ PASS | One concern per module under `quicken_helper/grocery/`. |
| **At or below the 800-line hard limit** | ✅ PASS | Logical line counts (reviewer measurement over every added or modified covered file): `desktop/shared/protocol/v1-methods.ts` 784 (advisory tier, non-blocking Warning in the code review), `tests/desktop/contracts/protocol-v1.contract.test.ts` 686, `tests/sidecar/test_sidecar_handlers_grocery.py` 593, `tests/sidecar/test_sidecar_contract.py` 571, `tests/sidecar/sidecar_harness.py` 526; largest new production module `quicken_helper/grocery/model.py` 485. No file above 800; `config/file-size-baseline.json` unchanged. |
| **Public vs internal** | ✅ PASS | `__all__` in each module; helpers are `_`-prefixed. |
| **No circular dependencies** | ✅ PASS | dependency-cruiser 0 violations (88 modules, 257 dependencies); Pyright clean. |

### 2.4 Naming, Docs, and Comments

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Descriptive names** | ✅ PASS | Domain names from the spec. |
| **Docs/docstrings** | ✅ PASS | Docstrings on every class and function in the inspected files; the executor's AST check reports 0 without a docstring. |
| **Comment why, not what** | ⚠️ PARTIAL | Loop intent and branch rationale comments are present. The comment at `line_analysis.py` line 219 states that a later run asks again after a low-confidence answer; the stored-line reuse in `analysis.py` prevents that (finding 1). |

### 2.5 After Making Changes - Toolchain Execution

| Requirement | Status | Evidence |
|------------|--------|----------|
| **1. Formatting** | ✅ PASS | **Command:** `poetry run black --check .`; `npm run format:check`<br>**Result:** 417 files unchanged; Prettier clean |
| **2. Linting** | ✅ PASS | **Command:** `poetry run ruff check --no-fix`; `npm run lint`<br>**Result:** 0 findings each |
| **3. Type checking** | ✅ PASS | **Command:** `poetry run pyright`; `npm run typecheck`<br>**Result:** 0 errors each |
| **4. Architecture boundaries** | ✅ PASS | **Command:** `npm run lint:arch`<br>**Result:** 0 violations |
| **5. Testing** | ✅ PASS | **Command:** launcher `pytest --cov=quicken_helper --cov=scripts --cov-branch`; launcher `jest --coverage`<br>**Result:** 3538 passed; 930 passed |
| **Full toolchain loop** | ✅ PASS | Second pass clean in every stage on head `87c1687` after one restart for the `common.schema.json` finding of P6-T6. |
| **Explicit reporting** | ⚠️ PARTIAL | Commands and exit codes are in each final-QC artifact. Check 4 of `invariants-privacy.2026-12-05T23-52.md` records 0 matches of `float`; the reviewer count is 6 non-money matches (Minor, non-blocking). |

### 2.6 Summarize and Document

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Summarize changes** | ✅ PASS | Commit messages name the task of each change. |
| **Design choices explained** | ✅ PASS | Spec `## Recorded Planner Decisions`; decision record D-R01 to D-R14; module docstrings. |
| **Update supporting documents** | ⚠️ PARTIAL | The feature folder is complete. `CLAUDE.md` `## Architecture` does not list the `grocery` package (Info, non-blocking; no plan task covers it). |
| **Provide next steps** | ✅ PASS | Section 10 below. |

---

## 3. Language-Specific Code Change Policy Compliance

### Section 3A: Python Code Change Policy Compliance

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Formatting with Black** | ✅ PASS | `final-qc-python-static.2026-12-05T23-52.md` |
| **Linting with Ruff** | ✅ PASS | `All checks passed!` |
| **Type checking with Pyright** | ✅ PASS | 0 errors, 0 warnings, 0 informations |
| **Testing with Pytest** | ✅ PASS | 3538 passed |
| **Strong typing** | ✅ PASS | No `Any` in production code (reviewer search of the diff: `Any` appears in two test modules only); no `# type: ignore`. |
| **Suppressions** | ✅ PASS | Two `# noqa: S310 - trusted HTTPS endpoint: api.bls.gov` comments in `bls.py`, in the pre-authorized format: HTTPS constants, a timeout, no user-supplied URL. No other suppression. |
| **Dataclasses for value objects** | ✅ PASS | Frozen dataclasses with `__post_init__` checks in `model.py`. |
| **Protocols/ABCs for interfaces** | ✅ PASS | `ports.py`, `UrlOpener`. |
| **Specific exceptions** | ✅ PASS | No broad `except`. |
| **Logging over print** | ✅ PASS | No `print(` in production files; counts and statuses only in log records. |
| **New dependencies** | ✅ PASS | `pyproject.toml` and `poetry.lock` unchanged. |

### Section 3B: TypeScript Code Change Policy Compliance

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Prettier, ESLint, tsc** | ✅ PASS | `final-qc-typescript-static.2026-12-05T23-52.md` |
| **Architecture boundaries** | ✅ PASS | The two view folders import renderer and shared modules only; `desktop/preload`, `desktop/main`, and `desktop/shared/ipc` are unchanged. |
| **Suppressions** | ✅ PASS | No `eslint-disable`, `@ts-` directive, or `any` in the added files. |
| **New dependencies** | ✅ PASS | `package-lock.json` unchanged; `package.json` changes the `package:sidecar` script only. |

### Section 3D: JSON Configuration Policy Compliance

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Schema validation** | ✅ PASS | `test_every_example_validates`, `test_dispatcher_messages_validate`, `test_contract_completeness`, `protocol-v1.contract.test.ts`. |
| **Strict JSON only** | ✅ PASS | Parsed by Python `json` and `JSON.parse` in the contract tests. |
| **Pre-existing contracts unchanged** | ✅ PASS | No pre-existing method schema changed; `common.schema.json` diff is 76 added lines in two hunks inside the `grocery` settings objects, 0 removed. |

---

## 4. Language-Specific Unit Test Policy Compliance

### Section 4A: Python Unit Test Policy Compliance

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Use Pytest** | ✅ PASS | pytest with Hypothesis and pytest-xdist, through the launcher. |
| **Coverage expectation** | ✅ PASS | Per-file 100%; repository total from the final-QC artifact 99.71% line, 98.83% branch; CI step `Enforce Python coverage thresholds` pending integration CI (see `## CI Cross-check`). |
| **Organization** | ✅ PASS | `tests/grocery/` and `tests/sidecar/` mirror the production packages. |
| **No temporary files** | ✅ PASS | None. |

### Section 4B: TypeScript Unit Test Policy Compliance

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Use Jest; mirrored layout** | ✅ PASS | `tests/desktop/renderer/probe/` and `tests/desktop/renderer/grocery/` mirror the view folders. |
| **Use the launcher** | ✅ PASS | `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest --coverage`; 930 passed. |
| **Fake timers** | ✅ PASS | No real timer in the added tests. |

---

## 5. Test Coverage Detail

| Module group | Tests | Lines Covered | Status |
|-----------|--------------|---------------|--------|
| `quicken_helper/grocery/` pure core (model, units, normalize, lists, list schema, buckets, baseline, report, analysis, line analysis) | `test_grocery_model.py`, `test_grocery_units.py`, `test_grocery_normalize.py`, `test_grocery_lists.py`, `test_grocery_list_schema.py`, `test_grocery_buckets.py`, `test_buckets_properties.py`, `test_grocery_baseline.py`, `test_grocery_report.py`, three analysis test modules | 100% lines and branches | ✅ |
| `quicken_helper/grocery/` I/O and adapters (lists store, overrides, BLS, repository, migrations, item source, judge, settings reader, wiring) | `test_grocery_lists_store.py`, `test_grocery_overrides.py`, `test_grocery_bls.py`, `test_grocery_repository.py`, `test_grocery_migrations.py`, `test_grocery_item_source.py`, `test_grocery_judge.py`, `test_grocery_grocery_settings.py`, `test_grocery_wiring.py` | 100% | ✅ |
| `quicken_helper/sidecar/` probe and grocery handlers, payloads, context, dispatcher | `test_sidecar_handlers_probe.py`, `test_sidecar_probe_parity.py`, `test_sidecar_handlers_grocery.py`, `test_sidecar_payloads_grocery.py`, `test_sidecar_context.py`, `test_sidecar_contract.py`, `test_sidecar_packaging_data.py` | 100% | ✅ |
| `quicken_helper/settings/`, `quicken_helper/storage/catalog.py` | `test_settings_model.py`, `test_settings_validation.py`, `test_sidecar_settings_handlers.py`, `test_storage_catalog.py`, `test_storage_selection.py` | 100% | ✅ |
| `desktop/renderer/probe/`, `desktop/renderer/grocery/`, `app.tsx`, `v1-methods.ts` | the 13 test files under `tests/desktop/renderer/probe/` and `grocery/`, `app.test.tsx`, `app.status-banner.test.tsx`, protocol and contract tests | 100% | ✅ |

**Not covered:** no uncovered line or branch. The untested behaviors are the ones of blocking findings 1 to 4.

---

## 6. Test Execution Metrics

| Metric | Value | Status |
|--------|-------|--------|
| Total Tests | 3538 pytest and 930 Jest | ✅ |
| Tests Passed | 100% | ✅ |
| Tests Failed | 0 | ✅ |
| Execution Time | pytest 36.98 s; Jest 4.047 s | ✅ Fast |
| Test File Size | largest changed test file 686 logical lines | ✅ PASS |
| Code Coverage | Python 99.71% / 98.83%; TypeScript 100% / 100% | ✅ |

---

## 7. Code Quality Checks

**For Python:**

| Check | Command | Result | Status |
|-------|---------|--------|--------|
| Black Formatting | `poetry run black --check .` | exit 0, 417 files unchanged | ✅ |
| Ruff Linting | `poetry run ruff check --no-fix` | exit 0 | ✅ |
| Pyright Type Checking | `poetry run pyright` | 0 errors, 0 warnings, 0 informations | ✅ |
| Pytest Tests | launcher `pytest --cov=quicken_helper --cov=scripts --cov-branch` | 3538 passed | ✅ |

**For TypeScript:**

| Check | Command | Result | Status |
|-------|---------|--------|--------|
| Prettier | `npm run format:check` | exit 0 | ✅ |
| ESLint | `npm run lint` | exit 0 | ✅ |
| tsc | `npm run typecheck` | exit 0 | ✅ |
| dependency-cruiser | `npm run lint:arch` | 0 violations | ✅ |
| Jest | launcher `jest --coverage` | 930 passed | ✅ |
| Renderer build | `npm run build:renderer` | built | ✅ |

**Reviewer runs (check-only):**

| Check | Command | Result | Status |
|-------|---------|--------|--------|
| Privacy scan, range mode to the review head | `env -u VIRTUAL_ENV poetry run python -m scripts.privacy.check_private_data --mode range --base 31e0ea028d6401993e8132d82cf971756691e0bc --head HEAD` | EXIT 0; PRV001-PRV012 all 0; baselined 0; stale 0 (generic rules; owner patterns not supplied locally) | ✅ |
| Privacy scan, tree mode | `env -u VIRTUAL_ENV poetry run python -m scripts.privacy.check_private_data --mode tree` | PRV001-PRV012 all 0; baselined 3; stale 0 | ✅ |
| Coverage re-read | read `artifacts/python/coverage.json` and `artifacts/typescript/coverage/coverage-summary.json` | figures match the final-QC artifacts; no changed production file below 100% | ✅ |
| Behavior reproductions | three scratch Python scripts and one Jest reproduction through the launcher | four defects reproduced (code review findings 1 to 4) | ❌ |

**Notes:**
Static stages were not re-run by the reviewer; their results are read from the final-QC artifacts on head `87c1687`.

---

## CI Cross-check

| Check | Claimed outcome | Claimed figure | Head | Source |
|-------|-----------------|----------------|------|--------|
| quality-checks7 / Python 3.13 static (local equivalent) | pass | Black 417 unchanged; Ruff 0; Pyright 0 errors | 6cb664db43bae4c7db3b4328f7820f8a1377f6dc | `final-qc-python-static.2026-12-05T23-52.md` on `87c1687`; `87c1687..6cb664d` changes feature-folder files only; CI result pending (integration pull request) |
| quality-checks7 / Code Quality & Tests (3.13) (local equivalent) | pass | pytest 3538 passed | 6cb664db43bae4c7db3b4328f7820f8a1377f6dc | `final-qc-pytest.2026-12-05T23-52.md`; CI result pending |
| Enforce Python coverage thresholds (step, local equivalent) | pass | 99.71% line, 98.83% branch against 85% / 75% | 6cb664db43bae4c7db3b4328f7820f8a1377f6dc | `final-qc-pytest.2026-12-05T23-52.md`; reviewer re-read of `artifacts/python/coverage.json`; CI result pending |
| desktop / TypeScript toolchain (local equivalent) | pass | Prettier, ESLint, tsc, dependency-cruiser clean; Jest 930 passed; 100% / 100%; renderer build exit 0 | 6cb664db43bae4c7db3b4328f7820f8a1377f6dc | `final-qc-typescript-static.2026-12-05T23-52.md`, `final-qc-jest.2026-12-05T23-52.md`; CI result pending |
| Privacy scan (local equivalent) | pass | range mode to `HEAD` and tree mode PRV001-PRV012 all 0 | 6cb664db43bae4c7db3b4328f7820f8a1377f6dc | `invariants-privacy.2026-12-05T23-52.md`; reviewer range and tree runs; owner-pattern leg pending CI |
| Desktop packaging smoke | fail | not run (`--collect-data quicken_helper.grocery` in the frozen sidecar; no local run) | 6cb664db43bae4c7db3b4328f7820f8a1377f6dc | `test_sidecar_packaging_data.py` checks the script text only. Recorded as `fail` because no passing evidence exists; it is pending integration CI, not a failed run |
| Postgres integration (Linux) | fail | not run (grocery migrations in `test_postgres_migrations_apply_once`; no local equivalent, no CI run) | 6cb664db43bae4c7db3b4328f7820f8a1377f6dc | Diff of `tests/storage/test_storage_postgres_integration.py`. Recorded as `fail` because no passing evidence exists; it is pending integration CI, not a failed run |

The reviewed head from `git log -1 --format=%H` is `6cb664db43bae4c7db3b4328f7820f8a1377f6dc`.

---

## Evidence Location Compliance

- All evidence files on the branch are under `.dev/active/0070-probe-view-grocery-baseline/evidence/<kind>/` (`baseline`, `qa-gates`, `other`). No path in the branch diff is under `artifacts/baselines/`, `artifacts/qa/`, `artifacts/evidence/`, or `artifacts/coverage/` (reviewer scan of `git diff --name-only`: no `artifacts/` path).
- `validate_evidence_locations.py` is not present in this repository; the manual diff scan replaces it. Verdict: PASS.
- Observation: the task-check artifacts are under `evidence/other/`, while the delegation refers to `evidence/task-checks/`; both are inside the canonical feature evidence tree.

## Documentation Surface Check

`docs/documentation-estate/docs-profile.json` is absent on the branch head; the check is not applicable and produces no finding.

## Vendored Push-Down Exemptions

No `vendored-coverage-exemptions.json` beside either coverage output. `.push-down-manifest.json` is not in the branch diff. `jest.config.cjs` adds per-file threshold entries only, and no `omit`, `exclude`, or `coveragePathIgnorePatterns` entry was added. Verdict: PASS.

## Agent-Memory Content Review

| File | Change | Tone | Personal data | Secrets | Status |
|------|--------|------|---------------|---------|--------|
| `.claude/agent-memory/atomic-executor/MEMORY.md` | two index lines | neutral | none | none | ✅ PASS |
| `.claude/agent-memory/atomic-executor/project_grocery_wiring_test_pitfalls.md` | new note on composing and testing lazy wiring | neutral, factual | none | none | ✅ PASS |
| `.claude/agent-memory/atomic-executor/project_test_purity_hook_urllib.md` | new note on the test purity hook | neutral, factual | none | none | ✅ PASS |

## Other Workflow Rules

- CI-dependent items (the owner-pattern leg of the `Privacy scan` job, `Desktop packaging smoke` for the grocery data file, the Postgres apply of the grocery migrations) are non-blocking pending-integration-CI items under `child_ci: integration_only` and fast mode, as for issues #63, #64, and #66. One acceptance criterion stays unchecked for the `Privacy scan` job.
- Phase 0 owner decisions: no review flag is stored on orders (grocery flags are in `grocery_item_analysis.flags` only); the item source reads stored orders only; the item rows and the summary of one transaction are written in one `Database.transaction()` block. No conflict found.
- Tier classification: `quality-tiers.yml` is absent; not applicable.
- File-size baseline: unchanged.
- Owner directives: the delegation carries no `Owner directives:` block; no decision is recorded.

---

## 8. Gaps and Exceptions

### Identified Gaps

- Blocking (4): `grocery-judgment-unreachable-in-app`, `bls-cache-returns-earlier-month`, `stale-grocery-rows-in-report`, `startup-analysis-busies-sidecar`; see `remediation-inputs.2026-12-06T00-08.md`.
- Non-blocking notes are listed in `code-review.2026-12-06T00-08.md` (one Major on the invalid list file, three Minor, three Info, one file-size Warning).
- Pending integration CI (non-blocking): `Privacy scan` with owner patterns, `Desktop packaging smoke`, `Postgres integration (Linux)`.

### Approved Exceptions

- None.

### Removed/Skipped Tests

- None.

---

## 9. Summary of Changes

The branch adds the QDX Probe view with `probe.run`, the grocery analysis package with its storage, five `grocery.*` sidecar methods with contracts, five further grocery settings, and the Grocery Report view for epic #62 child 8.

---

## 10. Compliance Verdict

### Overall Status: ⚠️ PARTIALLY COMPLIANT

Toolchain, coverage, file-size, suppression, dependency, evidence-location, and privacy checks pass. Four blocking correctness findings (all autonomous; one contained, three design scope) require remediation before the child is done.

---

### Policy-by-Policy Summary

#### General Code Change Policy (Section 2)
- ✅ Before Making Changes: objective, plan, and binding recorded
- ⚠️ Design Principles: composed behavior of the judgment path and of the automatic analysis
- ✅ Module & File Structure: no file above 800 lines; one advisory Warning
- ⚠️ Naming, Docs, Comments: one comment contradicts the behavior
- ✅ Toolchain Execution: clean final pass
- ⚠️ Summarize & Document: `CLAUDE.md` architecture list (non-blocking)

#### Language-Specific Code Change Policy (Section 3)
- ✅ Python; ✅ TypeScript; ✅ JSON contracts

#### General Unit Test Policy (Section 1)
- ✅ Core Principles; ⚠️ Coverage & Scenarios (four composed behaviors untested); ✅ Test Structure; ✅ External Dependencies; ✅ Policy Audit

#### Language-Specific Unit Test Policy (Section 4)
- ✅ Python; ✅ TypeScript

---

### Recommendation

**Remediate findings 1 to 4, then re-review.**

1. Plan and apply the fixes in `remediation-inputs.2026-12-06T00-08.md` (full remediation path), each with a test that fails before the fix.
2. Consider the non-blocking Major finding on the invalid list file in the same cycle.
3. On the integration pull request, confirm `Privacy scan`, `Desktop packaging smoke`, `Postgres integration (Linux)`, `desktop / TypeScript toolchain`, and `CI Required Gate`.

---

## Appendix A: Test Inventory

- Python tests added: `tests/grocery/` (5 support modules and 22 test modules), `tests/sidecar/` (`grocery_handler_support.py`, `test_sidecar_handlers_grocery.py`, `test_sidecar_handlers_probe.py`, `test_sidecar_payloads_grocery.py`, `test_sidecar_probe_parity.py`, `test_sidecar_packaging_data.py`).
- Python tests modified: `tests/sidecar/sidecar_harness.py`, `test_sidecar_context.py`, `test_sidecar_contract.py`, `test_sidecar_main.py`, `test_sidecar_settings_handlers.py`, `tests/settings/test_settings_model.py`, `test_settings_validation.py`, `tests/storage/test_storage_catalog.py`, `test_storage_postgres_integration.py`, `test_storage_selection.py`.
- TypeScript tests added: `tests/desktop/renderer/probe/` (4 test files and `fakeProbeApi.ts`), `tests/desktop/renderer/grocery/` (6 test files, `fakeGroceryApi.ts`, `groceryFixtures.ts`), `tests/desktop/contracts/grocery-fixtures.ts`. Modified: `protocol-v1.contract.test.ts`, `app.test.tsx`, `app.status-banner.test.tsx`, `channels.test.ts`, `v1-methods.test.ts`.
- No test removed or skipped.

---

## Appendix B: Toolchain Commands Reference

**Reviewer verification commands:**
```bash
git log --oneline 31e0ea028d6401993e8132d82cf971756691e0bc..HEAD
git diff --stat 31e0ea028d6401993e8132d82cf971756691e0bc..HEAD
git diff --name-status 31e0ea028d6401993e8132d82cf971756691e0bc..HEAD
env -u VIRTUAL_ENV poetry run python -m scripts.privacy.check_private_data --mode range --base 31e0ea028d6401993e8132d82cf971756691e0bc --head HEAD
env -u VIRTUAL_ENV poetry run python -m scripts.privacy.check_private_data --mode tree
env -u VIRTUAL_ENV poetry run python <scratch>/review/cov.py
env -u VIRTUAL_ENV poetry run python <scratch>/review/probe1.py
QUICKEN_HELPER_DATA_DIR=<scratch>/review/datadir env -u VIRTUAL_ENV poetry run python <scratch>/review/probe2.py
env -u VIRTUAL_ENV poetry run python <scratch>/review/probe3.py
sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest tests/desktop/renderer/zz-review-startup-order.test.tsx
date -u +%Y-%m-%dT%H-%M
```

---

**Audit Completed By:** feature-review agent  
**Audit Date:** 2026-12-06  
**Policy Version:** Current (as of audit date)
