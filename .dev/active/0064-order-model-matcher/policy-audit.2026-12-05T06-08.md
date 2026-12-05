# Policy Compliance Audit: Order Model and Matcher (Issue #64)

---

**Audit Date:** 2026-12-05  
**Code Under Test:** merge base `e2066673b79942f9dc1fb5b0d5baf8a7da14205e` of the base branch `origin/epic/all-in-one-helper-integration` and reviewed head `cecc2f7a973bead9d7dc674a040168bc8f3f2fd7` (branch `feature/order-model-matcher-64-r1`); the diff between them lists the changed files (155 files, 13197 insertions, 127 deletions)  
**Review Type:** Initial full review (epic #62 child in fast mode with `child_ci: integration_only`; no child pull request and no workflow run exist for the branch)

**Coverage Metrics by Language:**

| Language | Files Changed | Tests | Test Result | Baseline Coverage | Post-Change Coverage | New Code Coverage |
|----------|--------------|-------|-------------|-------------------|---------------------|-------------------|
| Python (`.py`) | 62 Python files: 18 production files added, 4 production files modified (`sidecar/__init__.py`, `sidecar/context.py`, `sidecar/dispatcher.py`, `storage/catalog.py`), 32 test files added or modified | 2316 tests | ✅ 2316 pass, 0 fail | 99.42% lines, 97.90% branches (`Phase 0 baseline`) | 99.51% lines, 98.15% branches (`final-qc-pytest.2026-12-05T05-57.md`; 6247/6278 lines, 1594/1624 branches) | 100% lines (896/896 new production lines covered), 100% branches (192/192) |
| TypeScript (`.ts`) | 4 production files added, 3 production files modified, 10 test files added or modified, `jest.config.cjs` modified | 624 tests in 62 suites | ✅ 624 pass, 0 fail | 100% lines, 100% branches (`Phase 0 baseline`) | 100% lines, 100% branches (`final-qc-jest.2026-12-05T05-57.md`; 1631/1631 lines, 934/934 branches) | 100% lines (124/124 new production lines covered), 100% branches (53/53) |
| JSON contracts (`.json`) | 19 added, 1 modified (`common.schema.json`, additions only) | Python and TypeScript contract tests | ✅ pass | N/A (data files) | N/A (data files) | N/A |
| Markdown and other | `CLAUDE.md`, `docs/README.md`, feature folder, 3 agent-memory files | N/A | N/A | N/A | N/A | N/A |

### Coverage Evidence Checklist

- Python baseline coverage artifact: `.dev/active/0064-order-model-matcher/evidence/baseline/pytest-coverage-baseline.2026-12-04T23-21.md` (full suite, 99.42% / 97.90%)
- Python post-change coverage artifact: `.dev/active/0064-order-model-matcher/evidence/qa-gates/final-qc-pytest.2026-12-05T05-57.md` and `coverage-per-file.2026-12-05T05-57.md`; `artifacts/python/coverage.json` (written 2026-12-05T05-54 UTC by the final full run; reviewer re-read: 6247/6278 lines, 1594/1624 branches)
- TypeScript baseline coverage artifact: `.dev/active/0064-order-model-matcher/evidence/baseline/jest-coverage-baseline.2026-12-04T23-23.md` (100% / 100%)
- TypeScript post-change coverage artifact: `.dev/active/0064-order-model-matcher/evidence/qa-gates/final-qc-jest.2026-12-05T05-57.md`; `artifacts/typescript/coverage/coverage-summary.json` (written by the same final run)
- PowerShell baseline coverage artifact: N/A - out of scope (no PowerShell file in the branch diff)
- PowerShell post-change coverage artifact: N/A - out of scope (no PowerShell file in the branch diff)
- Per-language comparison summary: section 1.2.1 below

Baseline coverage is read from the plan's `Phase 0 baseline` artifact, one run of the language's gate.

The final-QC pass ran on the committed head `4effd53` plus the staged changes that commit `ff53c57` then recorded. `ff53c57..cecc2f7` adds one evidence `.md` file only, so the final-QC figures apply to the reviewed head.

**CI-proven checks:** none. No child pull request or workflow run exists (`child_ci: integration_only`); workflow `CI` first runs on the integration pull request. Format, lint, and type-check results are read from the final-QC static artifacts and were not re-run.

---

## Executive Summary

The branch adds the retailer-neutral order model (`quicken_helper/orders/`), the pure matcher (`quicken_helper/orders/matching/`), order and match persistence registered through the storage catalog, six `orders.*` sidecar methods with schemas and examples, and the Orders view in the renderer. Every toolchain stage of both languages is clean in the final pass, every changed production file measures 100% line and branch coverage, and no file is at or above the 700-line advisory tier.

One blocking finding is raised: `SidecarState.require_orders` caches the `OrdersBackend`, including its `Database` and its `sync_start`, for the lifetime of the sidecar process, and nothing resets it. After a `settings.update` that changes `storage.*`, `FoundationServices.update_settings` invalidates the storage selector, but the `orders.*` methods keep reading and writing the previously selected database, and a change of `orders.sync_start_date` is not applied until the sidecar restarts. Details are in `code-review.2026-12-05T06-08.md` and `remediation-inputs.2026-12-05T06-08.md`.

**Policy documents evaluated:**
- ✅ `.claude/rules/general-code-change.md`
- ✅ `.claude/rules/general-unit-test.md`
- ✅ `.claude/rules/quality-tiers.md` (not adopted: `quality-tiers.yml` is absent; tier classification not applicable)
- ✅ `.claude/rules/self-explanatory-code-commenting.md`
- ✅ `.claude/rules/tonality.md`

**Language-specific policies evaluated:**
- ✅ `.claude/rules/python.md` + `.claude/rules/python-suppressions.md`
- ✅ `.claude/rules/typescript.md` + `.claude/rules/typescript-suppressions.md`
- N/A `.claude/rules/powershell.md` (no `.ps1` or `.psm1` file in the branch diff)

**Temporary artifacts cleanup:**
- ✅ The executor's helper scripts live under the session scratch directory and are not committed.
- ✅ No generated output (`artifacts/`, coverage files, `.sqlite`, `.db`, `.qif`, `.csv`, `.env`) is in the branch diff.

---

## Rejected Scope Narrowing

The delegation names the branch diff from the merge base `e2066673` to the review head `cecc2f7` as the scope. No narrowing to a plan, task, phase, file subset, or language was requested, and no caller text was rejected.

---

## 1. General Unit Test Policy Compliance

### 1.1 Core Principles

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Independence** - Tests run in any order | ✅ PASS | Each repository test builds a new in-memory database (`tests/orders/conftest.py`, `tests/sidecar/orders_harness.py`); the full suite passes under `pytest -n auto`. |
| **Isolation** - Each test targets single behavior | ✅ PASS | One behavior per test; parametrized matrices for invariant checks and manual-pair reasons. |
| **Fast Execution** - Tests complete quickly | ✅ PASS | Full pytest run 26 s for 2316 tests; full Jest run 76 s including launcher start-up. |
| **Determinism** - Consistent results | ✅ PASS | Hypothesis with `derandomize=True` and `database=None`; injected clocks (`tests/orders/fake_clock.py`); Jest fake timers. |
| **Readability & Maintainability** - Clear structure | ✅ PASS | Descriptive names, docstrings, Arrange-Act-Assert sections. |

### 1.2 Coverage and Scenarios

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Baseline Coverage Documented** | ✅ PASS | **Baseline:** Python 99.42% lines, 97.90% branches; TypeScript 100% / 100%<br>**Artifact:** `evidence/baseline/pytest-coverage-baseline.2026-12-04T23-21.md`, `evidence/baseline/jest-coverage-baseline.2026-12-04T23-23.md` |
| **No Coverage Regression** | ✅ PASS | **Post-change coverage:** Python 99.51% / 98.15%; TypeScript 100% / 100%<br>**Change:** Python +0.09% lines, +0.25% branches; TypeScript +0.00% / +0.00%<br>**Status:** `--compare phase0` prints no FAIL in either language |
| **Changed Files Meet Thresholds** | ✅ PASS | 22 of 22 changed Python production files and 7 of 7 changed TypeScript production files at 100% line and 100% branch against 85% line and 75% branch (root `CLAUDE.md`). |
| **New Code Coverage ≥90%** | ✅ PASS | Python 100% lines (896/896) and 100% branches (192/192) over the 18 new production files; TypeScript 100% lines (124/124) and 100% branches (53/53) over the 4 new production files. |
| **Comprehensive Coverage** | ✅ PASS | Every production module has a mirrored test file; no uncovered line or branch in any changed production file. |
| **Positive Flows** - Valid inputs | ✅ PASS | For example `test_check_passes`, `test_upsert_inserts_new_order`, `test_run_persists_auto_pairs_and_reviews`, `lists orders with match status on mount`. |
| **Negative Flows** - Invalid inputs | ✅ PASS | For example `test_non_decimal_amount_raises_type_error`, `test_match_pair_reasons`, `test_readers_reject_unknown_and_invalid_params`. |
| **Edge Cases** - Boundary conditions | ✅ PASS | Window bounds (`test_charge_window_bounds`, `test_refund_window_bounds`), sync-start edge, one-cent perturbation, exponent-form decimals. |
| **Error Handling** - Error paths | ✅ PASS | `test_match_run_service_error_finishes_with_32603`, storage-not-ready -32002 tests, renderer alert tests. |
| **Concurrency** - If applicable | ✅ PASS | Cancellation and busy-gate tests (`test_match_run_cancel_mid_run`, `test_run_cancelled_before_persist_writes_nothing`). |
| **State Transitions** - If applicable | ⚠️ PARTIAL | Upsert, match, and reducer transitions are tested. No test covers the orders backend across a `settings.update` (storage change or sync-start change); see the blocking finding. |

### 1.2.1 Per-Language Coverage Comparison

- Python (`.py`): Baseline: 99.42% lines / 97.90% branches (from the `Phase 0 baseline` artifact) -> Post-change: 99.51% lines / 98.15% branches (full final-QC run; 6247/6278 lines, 1594/1624 branches). Change: +0.09% lines / +0.25% branches. New/changed-code coverage: 100% lines (896/896 new production lines covered) and 100% branches (192/192). New files: 18 added production files, each 100% / 100%. Modified files: `sidecar/__init__.py`, `sidecar/context.py`, `sidecar/dispatcher.py`, `storage/catalog.py` each 100% / 100% (Phase 0 100% / 100%). No regression on changed lines. Governing thresholds: 85% line and 75% branch (root `CLAUDE.md`). Disposition: PASS. Evidence: `evidence/baseline/pytest-coverage-baseline.2026-12-04T23-21.md`, `evidence/qa-gates/final-qc-pytest.2026-12-05T05-57.md`, `evidence/qa-gates/coverage-per-file.2026-12-05T05-57.md`.
- TypeScript (`.ts`): Baseline: 100% lines / 100% branches (from the `Phase 0 baseline` artifact) -> Post-change: 100% lines / 100% branches. Change: +0.00% lines / +0.00% branches. New/changed-code coverage: 100% lines (124/124 new production lines covered) and 100% branches (53/53). New files: `OrdersView.tsx`, `ordersFormat.ts`, `ordersReducer.ts`, `sources.ts` each 100% / 100%. Modified files: `app.tsx`, `useSidecarTask.ts`, `v1-methods.ts` each 100% / 100%. No regression on changed lines. Governing thresholds: 85% line and 75% branch (root `CLAUDE.md`). Disposition: PASS. Evidence: `evidence/baseline/jest-coverage-baseline.2026-12-04T23-23.md`, `evidence/qa-gates/final-qc-jest.2026-12-05T05-57.md`.
- PowerShell, C#, Bash: zero changed files on the branch; no coverage verdict required.

### 1.3 Test Structure and Diagnostics

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Clear Failure Messages** | ✅ PASS | Assertions compare full structures, so a failure prints the differing value. |
| **Arrange-Act-Assert Pattern** | ✅ PASS | Section markers in every new test. |
| **Document Intent** | ✅ PASS | Test docstrings and `it(...)` titles state scenario and outcome. |

### 1.4 External Dependencies and Environment

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Avoid External Dependencies** | ✅ PASS | In-memory SQLite only; inline QIF text through patched `open_for_read`; no network or subprocess. |
| **Use Mocks/Stubs** | ✅ PASS | Fakes at protocol boundaries (adapters, sources, reporters, Merge port). |
| **Environment Stability** | ✅ PASS | No temporary file or database file; forbidden-token search matches only three denylist literals in `test_matching_purity.py`. |

### 1.5 Policy Audit Requirement

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Pre-submission Review** | ✅ PASS | This document is the policy audit for the reviewed head `cecc2f7`. |

---

## 2. General Code Change Policy Compliance

### 2.1 Before Making Changes

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Clarify the objective** | ✅ PASS | Issue #64, `spec.md`, `user-story.md`. |
| **Read existing change plans** | ✅ PASS | Child 1 binding recorded in `evidence/baseline/child1-binding.2026-12-04T23-09.md`. |
| **Document the plan** | ✅ PASS | `plan.2026-12-03T12-07.md`, every task checked against evidence. |

### 2.2 Design Principles

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Simplicity first** | ✅ PASS | Small pure matching modules; SQLAlchemy Core only. |
| **Reusability** | ✅ PASS | Reuses `TaskManager`, `ParamReader`, `useSidecarTask`, `TaskStatusBar`, child 1 storage primitives. |
| **Extensibility** | ✅ PASS | `OrderSourceAdapter`, `TransactionSource` protocols; `ORDER_SOURCES` registry. |
| **Separation of concerns** | ⚠️ PARTIAL | Pure modules are separate from persistence and the sidecar (`test_pure_modules_import_no_storage_or_io`). The sidecar caches a storage-bound backend outside the foundation service that owns storage invalidation, so a settings change does not reach it (blocking finding). |

### 2.3 Module & File Structure

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Cohesive modules** | ✅ PASS | One concern per module (OD13 module set). |
| **At or below the 800-line hard limit** | ✅ PASS | Logical line counts (reviewer measurement): largest changed covered files `tests/desktop/contracts/protocol-v1.contract.test.ts` 555, `desktop/shared/protocol/v1-methods.ts` 514, `tests/sidecar/sidecar_harness.py` 502, `quicken_helper/orders/repository.py` 490. No file at or above 700 lines; `config/file-size-baseline.json` unchanged. |
| **Public vs internal** | ✅ PASS | Internal helpers are `_`-prefixed; `__all__` in each module. |
| **No circular dependencies** | ✅ PASS | dependency-cruiser 0 violations; `storage/catalog.py` imports `orders/migrations.py`, which imports only storage primitives (`test_migrations_module_imports_only_storage_primitives`). |

### 2.4 Naming, Docs, and Comments

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Descriptive names** | ✅ PASS | Domain names from the spec. |
| **Docs/docstrings** | ✅ PASS | Docstrings on every class and function in the inspected files. |
| **Comment why, not what** | ✅ PASS | Loop intent and branch rationale comments present after the [P6-T5] fix. |

### 2.5 After Making Changes - Toolchain Execution

| Requirement | Status | Evidence |
|------------|--------|----------|
| **1. Formatting** | ✅ PASS | **Command:** `poetry run black --check .`; `npm run format:check`<br>**Result:** 279 files unchanged; Prettier clean |
| **2. Linting** | ✅ PASS | **Command:** `poetry run ruff check --no-fix`; `npm run lint`<br>**Result:** 0 findings each |
| **3. Type checking** | ✅ PASS | **Command:** `poetry run pyright`; `npm run typecheck`<br>**Result:** 0 errors each |
| **4. Architecture boundaries** | ✅ PASS | **Command:** `npm run lint:arch`<br>**Result:** 0 violations (61 modules, 172 dependencies) |
| **5. Testing** | ✅ PASS | **Command:** launcher `pytest -n auto --cov=quicken_helper --cov-branch`; launcher `jest --coverage`<br>**Result:** 2316 passed; 624 passed |
| **Full toolchain loop** | ✅ PASS | Third pass clean in every stage after two restarts (`final-qa-restart.2026-12-05T05-18.md`, `final-qa-restart.2026-12-05T05-52.md`). |
| **Explicit reporting** | ✅ PASS | Commands and exit codes in each final-QC artifact. |

### 2.6 Summarize and Document

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Summarize changes** | ✅ PASS | Commit messages of `20d366c`, `4effd53`, `ff53c57`, `cecc2f7`. |
| **Design choices explained** | ✅ PASS | Spec OD1-OD13; plan `## Open Questions / Notes`; deviation record for the PostgreSQL variant. |
| **Update supporting documents** | ✅ PASS | `CLAUDE.md` `## Architecture`, `docs/README.md`, sidecar `Modules:` docstring. |
| **Provide next steps** | ✅ PASS | Section 10 below. |

---

## 3. Language-Specific Code Change Policy Compliance

### Section 3A: Python Code Change Policy Compliance

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Formatting with Black** | ✅ PASS | `final-qc-python-static.2026-12-05T05-57.md` |
| **Linting with Ruff** | ✅ PASS | `All checks passed!` |
| **Type checking with Pyright** | ✅ PASS | 0 errors, 0 warnings |
| **Testing with Pytest** | ✅ PASS | 2316 passed |
| **Strong typing** | ✅ PASS | No `Any`, `cast(`, `# type: ignore`, or `# noqa` in the new production files (self-review search; reviewer inspection of the matching, service, and handler modules). |
| **Dataclasses for value objects** | ✅ PASS | Frozen dataclasses for model and matching types. |
| **Protocols/ABCs for interfaces** | ✅ PASS | `OrderSourceAdapter`, `TransactionSource`. |
| **Specific exceptions** | ✅ PASS | `OrderInvariantError`, `OrderSourceError`, `ManualMatchError`; no broad `except`. |
| **Logging over print** | ✅ PASS | No `print(` in production files. |
| **Invariants at construction** | ✅ PASS | `Order.__post_init__` runs the checks. |
| **New dependencies** | ✅ PASS | `pyproject.toml` and `poetry.lock` unchanged. |

### Section 3B: TypeScript Code Change Policy Compliance

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Prettier, ESLint, tsc** | ✅ PASS | `final-qc-typescript-static.2026-12-05T05-57.md` |
| **Architecture boundaries** | ✅ PASS | `desktop/renderer/orders/` imports renderer and shared modules only. |
| **Suppressions** | ✅ PASS | No `eslint-disable`, `@ts-` directive, or `any` in the added files. |
| **New dependencies** | ✅ PASS | `package.json` and `package-lock.json` unchanged. |

### Section 3D: JSON Configuration Policy Compliance

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Schema validation** | ✅ PASS | `test_every_example_validates`, `test_dispatcher_messages_validate`, `protocol-v1.contract.test.ts`. |
| **Strict JSON only** | ✅ PASS | Parsed by Python `json` and `JSON.parse` in the contract tests. |
| **Pre-existing contracts unchanged** | ✅ PASS | `common.schema.json` diff removes no line; no pre-existing method or example file changed. |

---

## 4. Language-Specific Unit Test Policy Compliance

### Section 4A: Python Unit Test Policy Compliance

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Use Pytest** | ✅ PASS | pytest with Hypothesis and pytest-xdist, through the launcher. |
| **Coverage expectation** | ✅ PASS | Per-file 100%; repository total from the final-QC artifact 99.51% line, 98.15% branch; CI step `Enforce Python coverage thresholds` pending integration CI (see `## CI Cross-check`). |
| **Organization** | ✅ PASS | `tests/orders/`, `tests/orders/matching/`, `tests/sidecar/` mirror the production packages. |
| **No temporary files** | ✅ PASS | None. |

### Section 4B: TypeScript Unit Test Policy Compliance

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Use Jest; mirrored layout** | ✅ PASS | `tests/desktop/renderer/orders/` mirrors `desktop/renderer/orders/`. |
| **Use the launcher** | ✅ PASS | `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest --coverage`; 624 passed. |
| **Fake timers** | ✅ PASS | No real timers in the orders tests. |

---

## 5. Test Coverage Detail

| Module group | Tests | Lines Covered | Status |
|-----------|--------------|---------------|--------|
| `quicken_helper/orders/` model, invariants, adapter, transactions, QIF source | `test_model.py`, `test_model_properties.py`, `test_invariants.py`, `test_orders_adapter.py`, `test_transactions.py`, `test_qif_source.py` | 100% lines and branches | ✅ |
| `quicken_helper/orders/` schema, migrations, repositories, import | `test_migrations.py`, `test_orders_repository.py`, `test_match_repository.py`, `test_import_service.py` | 100% | ✅ |
| `quicken_helper/orders/matching/` | `test_targets.py`, `test_assign.py`, `test_match_properties.py`, `test_matching_purity.py`, `test_orders_match_service.py` | 100% | ✅ |
| `quicken_helper/sidecar/` orders handlers, payloads, context, dispatcher | `test_sidecar_handlers_orders.py`, `test_sidecar_handlers_orders_match.py`, `test_sidecar_payloads_orders.py`, `test_sidecar_orders_schema.py`, contract and dispatcher tests | 100% | ✅ |
| `desktop/renderer/orders/`, `app.tsx`, `v1-methods.ts`, `useSidecarTask.ts` | `OrdersView.test.tsx`, `OrdersView.pairing.test.tsx`, `ordersFormat.test.ts`, `ordersReducer.test.ts`, `sources.test.ts`, `app.test.tsx`, protocol tests | 100% | ✅ |

**Not covered:** no uncovered line or branch. The untested behavior is the orders backend after a settings change (blocking finding).

---

## 6. Test Execution Metrics

| Metric | Value | Status |
|--------|-------|--------|
| Total Tests | 2316 pytest and 624 Jest | ✅ |
| Tests Passed | 100% | ✅ |
| Tests Failed | 0 | ✅ |
| Execution Time | pytest 26 s; Jest 76 s (gate durations) | ✅ Fast |
| Test File Size | largest changed test file 555 logical lines | ✅ PASS |
| Code Coverage | Python 99.51% / 98.15%; TypeScript 100% / 100% | ✅ |

---

## 7. Code Quality Checks

**For Python:**

| Check | Command | Result | Status |
|-------|---------|--------|--------|
| Black Formatting | `poetry run black --check .` | exit 0, 279 files unchanged | ✅ |
| Ruff Linting | `poetry run ruff check --no-fix` | exit 0 | ✅ |
| Pyright Type Checking | `poetry run pyright` | 0 errors, 0 warnings, 0 informations | ✅ |
| Pytest Tests | launcher `pytest -n auto --cov=quicken_helper --cov-branch` | 2316 passed | ✅ |

**For TypeScript:**

| Check | Command | Result | Status |
|-------|---------|--------|--------|
| Prettier | `npm run format:check` | exit 0 | ✅ |
| ESLint | `npm run lint` | exit 0 | ✅ |
| tsc | `npm run typecheck` | exit 0 | ✅ |
| dependency-cruiser | `npm run lint:arch` | 0 violations | ✅ |
| Jest | launcher `jest --coverage` | 624 passed | ✅ |

**Reviewer runs (check-only):**

| Check | Command | Result | Status |
|-------|---------|--------|--------|
| Privacy scan, range mode to the review head | `env -u VIRTUAL_ENV poetry run python -m scripts.privacy.check_private_data --mode range --base e2066673b79942f9dc1fb5b0d5baf8a7da14205e --head cecc2f7` | EXIT 0; PRV001-PRV012 all 0; baselined 0; stale 0 (generic rules; owner patterns not supplied locally) | ✅ |
| Coverage re-read | read `artifacts/python/coverage.json` and `artifacts/typescript/coverage/coverage-summary.json` | figures match the final-QC artifacts | ✅ |

**Notes:**
The renderer build (`npm run build:renderer`) is not recorded in the final-QC static artifact; it runs in the CI job `desktop / TypeScript toolchain` on the integration pull request.

---

## CI Cross-check

| Check | Claimed outcome | Claimed figure | Head | Source |
|-------|-----------------|----------------|------|--------|
| quality-checks7 / Python 3.13 static (local equivalent) | pass | Black 279 unchanged; Ruff 0; Pyright 0 errors | cecc2f7a973bead9d7dc674a040168bc8f3f2fd7 | `final-qc-python-static.2026-12-05T05-57.md`; `ff53c57..cecc2f7` changes one evidence `.md` file; CI result pending (integration pull request) |
| quality-checks7 / Code Quality & Tests (3.13) (local equivalent) | pass | pytest 2316 passed | cecc2f7a973bead9d7dc674a040168bc8f3f2fd7 | `final-qc-pytest.2026-12-05T05-57.md`; CI result pending |
| Enforce Python coverage thresholds (step, local equivalent) | pass | 99.51% line, 98.15% branch against 85% / 75% | cecc2f7a973bead9d7dc674a040168bc8f3f2fd7 | `final-qc-pytest.2026-12-05T05-57.md`; CI result pending |
| desktop / TypeScript toolchain (local equivalent) | pass | Prettier, ESLint, tsc, dependency-cruiser clean; Jest 624 passed; 100% / 100% | cecc2f7a973bead9d7dc674a040168bc8f3f2fd7 | `final-qc-typescript-static.2026-12-05T05-57.md`, `final-qc-jest.2026-12-05T05-57.md`; renderer build pending CI |
| Privacy scan (local equivalent) | pass | range mode to `cecc2f7` and tree mode PRV001-PRV012 all 0 | cecc2f7a973bead9d7dc674a040168bc8f3f2fd7 | `privacy-range-scan.2026-12-05T06-03.md`; reviewer range run to `cecc2f7`; owner-pattern leg pending CI |
| Postgres integration (Linux) | fail | not run (orders migrations in `test_postgres_migrations_apply_once`; no local equivalent, no CI run) | cecc2f7a973bead9d7dc674a040168bc8f3f2fd7 | `deviation-postgres-variant.2026-12-04T23-48.md`. Recorded as `fail` because no passing evidence exists; it is pending integration CI, not a failed run |

The reviewed head from `git rev-parse HEAD` is `cecc2f7a973bead9d7dc674a040168bc8f3f2fd7`.

---

## Evidence Location Compliance

- All evidence files on the branch are under `.dev/active/0064-order-model-matcher/evidence/<kind>/`. No path in the branch diff is under `artifacts/baselines/`, `artifacts/qa/`, `artifacts/evidence/`, or `artifacts/coverage/` (reviewer scan of `git diff --name-only`: no `artifacts/` path).
- `validate_evidence_locations.py` is not present in this repository; the manual diff scan replaces it. Verdict: PASS.

## Documentation Surface Check

`docs/documentation-estate/docs-profile.json` is absent on the branch head; the check is not applicable and produces no finding.

## Vendored Push-Down Exemptions

No `vendored-coverage-exemptions.json` beside either coverage output. `.push-down-manifest.json` is not in the branch diff. `jest.config.cjs` adds per-file threshold entries only, and no `omit`, `exclude`, or `coveragePathIgnorePatterns` entry was added. Verdict: PASS.

## Agent-Memory Content Review

| File | Change | Tone | Personal data | Secrets | Status |
|------|--------|------|---------------|---------|--------|
| `.claude/agent-memory/atomic-executor/MEMORY.md` | one index line | neutral | none | none | ✅ PASS |
| `.claude/agent-memory/atomic-executor/project_storage_catalog_registration.md` | new note on catalog registration | neutral, factual | none | none | ✅ PASS |
| `.claude/agent-memory/atomic-planner/feedback_plan_design_traps.md` | one bullet | neutral | none | none | ✅ PASS |

## Other Workflow Rules

- CI-dependent items (Postgres migration apply in the integration lane, the owner-pattern leg of the `Privacy scan` job, the renderer build) are non-blocking pending-integration-CI items under `child_ci: integration_only` and fast mode, as for issue #63.
- Tier classification: `quality-tiers.yml` is absent; not applicable.
- File-size baseline: unchanged.
- Owner directives: the delegation carries no `Owner directives:` block; no decision is recorded.

---

## 8. Gaps and Exceptions

### Identified Gaps

- Blocking (1): `orders-backend-stale-after-settings-update` — the cached `OrdersBackend` keeps the database and `sync_start` of its first use after a `settings.update`; see `remediation-inputs.2026-12-05T06-08.md`.
- Non-blocking notes are listed in `code-review.2026-12-05T06-08.md`.
- Pending integration CI (non-blocking): `Postgres integration (Linux)`, `Privacy scan` with owner patterns, renderer build.

### Approved Exceptions

- No PostgreSQL variant of the orders repository tests: child 1 provides no PostgreSQL test engine factory (`evidence/other/deviation-postgres-variant.2026-12-04T23-48.md`, approved deviation).

### Removed/Skipped Tests

- None. The test split at the first final-QA restart moved tests without change.

---

## 9. Summary of Changes

The branch adds the order model, order persistence, the order-to-transaction matcher, six `orders.*` sidecar methods with contracts, and the Orders view for epic #62 child 3.

---

## 10. Compliance Verdict

### Overall Status: ⚠️ PARTIALLY COMPLIANT

Toolchain, coverage, file-size, suppression, dependency, evidence-location, and privacy checks pass. One blocking correctness finding (autonomous, contained) requires remediation before the child is done.

---

### Policy-by-Policy Summary

#### General Code Change Policy (Section 2)
- ✅ Before Making Changes: objective, plan, and binding recorded
- ⚠️ Design Principles: stale cached orders backend after a settings change
- ✅ Module & File Structure: largest covered file 555 lines
- ✅ Naming, Docs, Comments: complete
- ✅ Toolchain Execution: clean final pass
- ✅ Summarize & Document: complete

#### Language-Specific Code Change Policy (Section 3)
- ✅ Python; ✅ TypeScript; ✅ JSON contracts

#### General Unit Test Policy (Section 1)
- ✅ Core Principles; ⚠️ Coverage & Scenarios (settings-change state transition untested); ✅ Test Structure; ✅ External Dependencies; ✅ Policy Audit

#### Language-Specific Unit Test Policy (Section 4)
- ✅ Python; ✅ TypeScript

---

### Recommendation

**Remediate finding 1, then re-review.**

1. Make the orders backend follow storage invalidation and the current `orders.sync_start_date` (see `remediation-inputs.2026-12-05T06-08.md`), with sidecar tests for both.
2. On the integration pull request, confirm `Postgres integration (Linux)`, `Privacy scan`, `desktop / TypeScript toolchain`, and `CI Required Gate`.

---

## Appendix A: Test Inventory

- Python tests added: `tests/orders/` (conftest, fake_clock, strategies, match_strategies, and 11 test modules), `tests/orders/matching/` (5 test modules), `tests/sidecar/` (`orders_harness.py`, `test_sidecar_handlers_orders.py`, `test_sidecar_handlers_orders_match.py`, `test_sidecar_orders_schema.py`, `test_sidecar_payloads_orders.py`).
- Python tests modified: `tests/sidecar/sidecar_harness.py`, `test_sidecar_contract.py`, `test_sidecar_dispatcher.py`, `test_sidecar_main.py`, `tests/storage/test_storage_catalog.py`, `test_storage_postgres_integration.py`, `test_storage_selection.py`.
- TypeScript tests added: `tests/desktop/renderer/orders/` (`OrdersView.test.tsx`, `OrdersView.pairing.test.tsx`, `ordersFormat.test.ts`, `ordersReducer.test.ts`, `sources.test.ts`, `ordersViewFixtures.ts`). Modified: `protocol-v1.contract.test.ts`, `app.test.tsx`, `channels.test.ts`, `v1-methods.test.ts`, `fake-quicken-helper-api.ts`.
- No test removed or skipped.

---

## Appendix B: Toolchain Commands Reference

**Reviewer verification commands:**
```bash
git rev-parse HEAD
git diff --name-status e2066673b79942f9dc1fb5b0d5baf8a7da14205e..HEAD
git show --stat cecc2f7
env -u VIRTUAL_ENV poetry run python -m scripts.privacy.check_private_data --mode range --base e2066673b79942f9dc1fb5b0d5baf8a7da14205e --head cecc2f7
env -u VIRTUAL_ENV poetry run python <scratch>/cov64.py
python <scratch>/lc.py <scratch>/changed.txt
date -u +%Y-%m-%dT%H-%M
```

---

**Audit Completed By:** feature-review agent  
**Audit Date:** 2026-12-05  
**Policy Version:** Current (as of audit date)
