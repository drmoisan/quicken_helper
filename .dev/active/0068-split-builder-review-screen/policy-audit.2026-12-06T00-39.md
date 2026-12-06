# Policy Compliance Audit: Split Builder and Review Screen (Issue #68)

---

**Audit Date:** 2026-12-06  
**Code Under Test:** base `origin/epic/all-in-one-helper-integration` at merge base `31e0ea028d6401993e8132d82cf971756691e0bc` and reviewed head `6ded9385437657705a1d644c12ea582d0212b9bf` (branch `feature/split-builder-review-screen-68-r2`, working tree clean); `git diff 31e0ea0..6ded938` lists 154 files, 14663 insertions, 147 deletions  
**Review Type:** First full review of the branch (epic #62 child 6 in fast mode with `child_ci: integration_only`, `review_mode: concurrent`; no pull request and no workflow run exist for this head)

**Coverage Metrics by Language:**

| Language | Files Changed | Tests | Test Result | Baseline Coverage | Post-Change Coverage | New Code Coverage |
|----------|--------------|-------|-------------|-------------------|---------------------|-------------------|
| Python (`.py`) | 18 production files added (15 in `quicken_helper/splits/`, `sidecar/handlers_review.py`, `sidecar/payloads_review.py`; `splits/__init__.py` has 0 statements), 3 production files modified (`sidecar/context.py`, `sidecar/dispatcher.py`, `storage/catalog.py`), 25 test and test-support files added or modified | 3276 tests | ✅ 3276 pass, 0 fail | 99.65% lines, 98.65% branches (`Phase 0 baseline`) | 99.69% lines, 98.73% branches (`final-qc-pytest.2026-12-06T00-36.md`; 10318/10350 lines, 2480/2512 branches) | 100% lines (1130/1130 statements of the new production files covered), 99.5% branches (221/222); the 3 modified production files 100% / 100% |
| TypeScript (`.ts`) | 7 production files added (`desktop/renderer/review/` 6, `desktop/shared/protocol/v1-review.ts`), 3 production files modified (`app.tsx`, `merge/useSidecarTask.ts`, `shared/protocol/v1-methods.ts`), 15 test and test-support files added or modified, `jest.config.cjs` modified | 810 tests in 84 suites | ✅ 810 pass, 0 fail | 100% lines, 100% branches (`Phase 0 baseline`) | 100% lines, 100% branches (`final-qc-jest.2026-12-06T00-36.md`; 2078/2078 lines, 1156/1156 branches) | 100% lines (179/179 lines of the 7 new production files covered), 100% branches (89/89) |
| JSON contracts (`.json`) | 24 added (7 method schemas, `review.schema.json`, 16 examples), 0 modified | Python and TypeScript contract tests | ✅ pass | N/A (data files) | N/A (data files) | N/A |
| Markdown and other | feature folder, 5 agent-memory files | N/A | N/A | N/A | N/A | N/A |

### Coverage Evidence Checklist

- Python baseline coverage artifact: `.dev/active/0068-split-builder-review-screen/evidence/baseline/pytest-baseline.2026-12-05T13-46.md` (full suite, 2990 passed, 99.65% / 98.65%)
- Python post-change coverage artifact: `.dev/active/0068-split-builder-review-screen/evidence/qa-gates/final-qc-pytest.2026-12-06T00-36.md` and `coverage-comparison.2026-12-06T00-36.md`; reviewer re-read of `artifacts/python/coverage.json` (totals 10318/10350 lines, 2480/2512 branches; every changed production file 0 missing lines; one partial branch in `splits/components.py`, 19/20)
- TypeScript baseline coverage artifact: `.dev/active/0068-split-builder-review-screen/evidence/baseline/jest-baseline.2026-12-05T13-46.md` (100% / 100%)
- TypeScript post-change coverage artifact: `.dev/active/0068-split-builder-review-screen/evidence/qa-gates/final-qc-jest.2026-12-06T00-36.md`; reviewer re-read of `artifacts/typescript/coverage/coverage-summary.json` (total 2078/2078 lines, 1156/1156 branches)
- PowerShell baseline coverage artifact: N/A - out of scope (no PowerShell file in the branch diff)
- PowerShell post-change coverage artifact: N/A - out of scope (no PowerShell file in the branch diff)
- Per-language comparison summary: section 1.2.1 below

Baseline coverage is read from the `Phase 0 baseline` artifacts. The final-QC confirmation pass ran on code head `35b390b`; `git diff --name-only 35b390b 6ded938` lists seven files, all Markdown under `.dev/active/0068-split-builder-review-screen/evidence/`, so the figures apply to the reviewed head.

**CI-proven checks:** none. No child pull request or workflow run exists (`child_ci: integration_only`); workflow `CI` first runs on the integration pull request into `main`.

---

## Executive Summary

The branch adds epic #62 child 6: the pure split builder and review store in `quicken_helper/splits/` (integer-cent allocator, components, reconciliation, memo rule, flag codes, fingerprint, model, one storage migration, repository, upstream adapter, review service), seven additive `review.*` sidecar methods with schemas, examples, and contract tests on both sides, and the renderer review view in `desktop/renderer/review/`.

The reviewer read the final-QA confirmation evidence (static toolchains, pytest, Jest, privacy tree scan, coverage comparison) as instructed and did not re-run format, lint, or type checks. The reviewer re-read both coverage files, measured the logical line count of every changed covered file, scanned the diff for evidence-location and coverage-exclusion violations, checked commit trailers over the range, and ran the privacy scanner in range mode. Every changed production file meets the thresholds; the lowest figure is `splits/components.py` branch 95.00%.

No blocking finding. The `Claude-Session` trailers on `607b4e2` and `632a174` are an owner-accepted, non-blocking deviation (AD-1, OD-27, OD-29); no other commit carries the trailer. The reviewer privacy range scan reports PRV006 on those two commit messages only, which is the same accepted deviation; it is recorded as a hand-off item for the integration pull request (section 8). One file is in the 700-line advisory tier.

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
- ✅ Executor helper scripts are recorded as `SCRATCH` and are not committed.
- ✅ No generated output (`artifacts/`, coverage files, `.sqlite`, `.db`, `.qif`, `.csv`, `.env`) is in the branch diff.

---

## Rejected Scope Narrowing

The delegation names the full branch diff from merge base `31e0ea0` to head `6ded938`, instructs the reviewer to read the final-QA evidence instead of re-running format, lint, and type checks, and states that two criteria marked `(pending integration CI)` are non-blocking under `child_ci: integration_only`. These statements select an evidence source and describe the epic's CI mode; they remove no file, language, or check from the audit. No caller text was rejected.

---

## 1. General Unit Test Policy Compliance

### 1.1 Core Principles

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Independence** - Tests run in any order | ✅ PASS | Full suite under `pytest -n auto` (3276 passed); Jest with parallel workers (810 passed). Each test builds its own in-memory database, fakes, and fake port. |
| **Isolation** - Each test targets single behavior | ✅ PASS | `tests/splits/` mirrors `quicken_helper/splits/`; sidecar and renderer tests mirror their modules. |
| **Fast Execution** - Tests complete quickly | ✅ PASS | pytest session 79.73 s for 3276 tests (confirmation pass); Jest 7 s launcher time for 810 tests. |
| **Determinism** - Consistent results | ✅ PASS | Injected clock in repository and service; Hypothesis `settings(derandomize=True, database=None, deadline=None)` in `test_allocation.py`, `test_builder_properties.py`, `test_memo.py`; reviewer grep of `tests/splits` for `tmp_path`, `tempfile`, `time.sleep`: 0 hits. |
| **Readability & Maintainability** - Clear structure | ✅ PASS | Descriptive test names with docstrings; shared builders in `split_factories.py`, `upstream_factories.py`, `review_fakes.py`, `review_harness.py`, `reviewViewFixtures.ts`. |

### 1.2 Coverage and Scenarios

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Baseline Coverage Documented** | ✅ PASS | **Baseline:** Python 99.65% lines, 98.65% branches; TypeScript 100% / 100%<br>**Artifact:** `evidence/baseline/pytest-baseline.2026-12-05T13-46.md`, `evidence/baseline/jest-baseline.2026-12-05T13-46.md` |
| **No Coverage Regression** | ✅ PASS | **Post-change coverage:** Python 99.69% / 98.73%; TypeScript 100% / 100%<br>**Change:** Python +0.04% lines, +0.08% branches; TypeScript +0.00% / +0.00%<br>**Status:** `coverage-comparison.2026-12-06T00-36.md` records no drop in any modified file |
| **Changed Files Meet Thresholds** | ✅ PASS | 21 of 21 changed Python production files and 10 of 10 changed TypeScript production files meet 85% line and 75% branch (root `CLAUDE.md`); lowest figure `splits/components.py` branch 95.00% (19/20). |
| **New Code Coverage ≥90%** | ✅ PASS | Python new production code 100% lines (1130/1130) and 99.5% branches (221/222); TypeScript 100% lines (179/179) and 100% branches (89/89). |
| **Comprehensive Coverage** | ✅ PASS | No uncovered line in any changed production file; one partial branch in `components.py`. |
| **Positive Flows** - Valid inputs | ✅ PASS | Allocation, grouping modes, memo forms, persistence, approval, edits, review view flows. |
| **Negative Flows** - Invalid inputs | ✅ PASS | Sub-cent input, unknown category, refund item edit, forbidden tag characters, malformed params (-32602), unknown keys (-32002). |
| **Edge Cases** - Boundary conditions | ✅ PASS | Zero weights, negative totals, ties, omitted operands, small and large negative residuals, null date. |
| **Error Handling** - Error paths | ✅ PASS | Storage outage (-32002 `storage`), database failure (-32003), settings errors, renderer error display. |
| **Concurrency** - If applicable | ✅ PASS | `test_review_methods_busy_during_build_task` (-32007) and `test_cancelled_build_keeps_earlier_transactions_committed`; no new thread or lock. |
| **State Transitions** - If applicable | ✅ PASS | SB21 transitions in service and repository tests; `test_unchanged_fingerprint_writes_nothing_and_keeps_approved`. |

### 1.2.1 Per-Language Coverage Comparison

- Python (`.py`): Baseline: 99.65% lines / 98.65% branches (from the `Phase 0 baseline` artifact) -> Post-change: 99.69% lines / 98.73% branches (full final-QC confirmation run; 10318/10350 lines, 2480/2512 branches). Change: +0.04% lines / +0.08% branches. New/changed-code coverage: 100% lines (1130/1130 statements of the new production files covered) and 99.5% branches (221/222) over the 18 new production files; the 3 modified production files 100% / 100%. New files: `handlers_review.py` 123/123 and 8/8, `payloads_review.py` 39/39 and 4/4, `splits/allocation.py` 45/45 and 16/16, `builder.py` 138/138 and 36/36, `components.py` 58/58 and 19/20, `errors.py` 8/8, `fingerprint.py` 25/25, `flags.py` 22/22, `memo.py` 32/32 and 10/10, `migrations.py` 27/27, `model.py` 165/165 and 48/48, `reconcile.py` 99/99 and 28/28, `repository.py` 98/98 and 12/12, `review_records.py` 79/79, `service.py` 114/114 and 26/26, `upstream.py` 58/58 and 14/14, `__init__.py` 0 statements. Modified files: `sidecar/context.py` 130/130 and 10/10, `sidecar/dispatcher.py` 98/98 and 24/24, `storage/catalog.py` 22/22 and 2/2. No regression on changed lines. Governing thresholds: 85% line and 75% branch (root `CLAUDE.md`). Disposition: PASS. Evidence: `evidence/baseline/pytest-baseline.2026-12-05T13-46.md`, `evidence/qa-gates/final-qc-pytest.2026-12-06T00-36.md`, `evidence/qa-gates/coverage-comparison.2026-12-06T00-36.md`.
- TypeScript (`.ts`): Baseline: 100% lines / 100% branches (from the `Phase 0 baseline` artifact) -> Post-change: 100% lines / 100% branches (2078/2078 lines, 1156/1156 branches). Change: +0.00% lines / +0.00% branches. New/changed-code coverage: 100% lines (179/179 new production lines covered) and 100% branches (89/89). New files: `v1-review.ts`, `reviewReducer.ts`, `reviewFormat.ts`, `ReviewView.tsx`, `ReviewRow.tsx`, `CategoryEditor.tsx`, `TagEditor.tsx` each 100% / 100%. Modified files: `app.tsx` (29/29, 18/18), `useSidecarTask.ts` (88/88, 30/30), `v1-methods.ts` (8/8, no branches) each 100% / 100%. No regression on changed lines. Governing thresholds: 85% line and 75% branch (root `CLAUDE.md`). Disposition: PASS. Evidence: `evidence/baseline/jest-baseline.2026-12-05T13-46.md`, `evidence/qa-gates/final-qc-jest.2026-12-06T00-36.md`.
- PowerShell, C#, Bash: zero changed files on the branch; no coverage verdict required.

### 1.3 Test Structure and Diagnostics

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Clear Failure Messages** | ✅ PASS | Plain value assertions on named fields. |
| **Arrange-Act-Assert Pattern** | ✅ PASS | Section comments in the new tests. |
| **Document Intent** | ✅ PASS | Docstring per Python test; Jest titles state the behavior. |

### 1.4 External Dependencies and Environment

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Avoid External Dependencies** | ✅ PASS | In-memory SQLite; fake upstream sources and fake renderer port; the PostgreSQL test change is `integration`-marked and runs in CI only. |
| **Use Mocks/Stubs** | ✅ PASS | Fakes at the order, categorizer, settings, and renderer port boundaries. |
| **Environment Stability** | ✅ PASS | No temporary file, wall-clock wait, or network call. |

### 1.5 Policy Audit Requirement

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Pre-submission Review** | ✅ PASS | This document; the executor self-review is `evidence/qa-gates/self-review.2026-12-06T00-26.md`. |

---

## 2. General Code Change Policy Compliance

### 2.1 Before Making Changes

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Clarify the objective** | ✅ PASS | `issue.md`, `spec.md` (SB1 to SB28), `user-story.md`. |
| **Read existing change plans** | ✅ PASS | `plan.2026-12-03T12-08.md` (preflight-cleared, `preflight-clearance.2026-12-05T14-20.md`); `upstream-reconciliation.2026-12-05T13-53.md`. |
| **Document the plan** | ✅ PASS | Every plan task P0-T1 to P5-T6 checked; task-check and phase-gate evidence per task and phase. |

### 2.2 Design Principles

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Simplicity first** | ✅ PASS | Pure allocation core in small modules; no inheritance hierarchy. |
| **Reusability** | ✅ PASS | `allocate_cents` is the single allocation primitive; the view reuses `callMethod`, `useMergeApi`, `useSidecarTask`, `createActionRunner`, `TaskStatusBar`. |
| **Extensibility** | ✅ PASS | `ReviewSources` of injected callables; split mode passed in. |
| **Separation of concerns** | ✅ PASS | `builder.py` and its helpers perform no I/O; SQL in `repository.py`; protocol mapping in `payloads_review.py` and `handlers_review.py`. |

### 2.3 Module & File Structure

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Cohesive modules** | ✅ PASS | `review_records.py` holds the record types so `repository.py` stays at 435 lines. |
| **At or below the 800-line hard limit** | ✅ PASS | Reviewer logical line counts over every added or modified covered file: `desktop/shared/protocol/v1-methods.ts` 757 (advisory Warning in the code review), `tests/desktop/contracts/protocol-v1.contract.test.ts` 649, `tests/sidecar/test_sidecar_handlers_review.py` 612, `tests/sidecar/sidecar_harness.py` 513; every other changed covered file is below 500. `config/file-size-baseline.json` is not in the diff. |
| **Public vs internal** | ✅ PASS | `__all__` lists and underscore-prefixed helpers. |
| **No circular dependencies** | ✅ PASS | Pyright clean; dependency-cruiser 0 violations (80 modules, 242 dependencies). |

### 2.4 Naming, Docs, and Comments

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Descriptive names** | ✅ PASS | No non-standard abbreviation found in the modules read. |
| **Docs/docstrings** | ✅ PASS | Module, class, and function docstrings in `service.py`, `builder.py`, `allocation.py`, `handlers_review.py` (read in full); TSDoc on exported renderer symbols. |
| **Comment why, not what** | ✅ PASS | Intent comments above loops, comprehensions, and branches in the modules read. |

### 2.5 After Making Changes - Toolchain Execution

| Requirement | Status | Evidence |
|------------|--------|----------|
| **1. Formatting** | ✅ PASS | **Command:** `poetry run black --check .`; `npm run format:check`<br>**Result:** 397 files unchanged; Prettier clean (`final-qc-python-static.2026-12-06T00-36.md`, `final-qc-typescript-static.2026-12-06T00-36.md`) |
| **2. Linting** | ✅ PASS | **Command:** `poetry run ruff check --no-fix`; `npm run lint`<br>**Result:** 0 findings |
| **3. Type checking** | ✅ PASS | **Command:** `poetry run pyright`; `npm run typecheck`<br>**Result:** 0 errors, 0 warnings, 0 informations; tsc exit 0 |
| **4. Architecture boundaries** | ✅ PASS | `npm run lint:arch` 0 violations |
| **5. Testing** | ✅ PASS | **Command:** launcher `pytest --cov --cov-branch --cov-report=term-missing`; launcher `jest --coverage`<br>**Result:** 3276 passed; 810 passed |
| **Full toolchain loop** | ✅ PASS | Pass 3 clean (`final-qc-*.2026-12-05T23-0x.md`) and a clean confirmation pass on `35b390b` (`*.2026-12-06T00-36.md`), including `npm run build:renderer`. |
| **Explicit reporting** | ✅ PASS | Commands and exit codes in each artifact. |

### 2.6 Summarize and Document

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Summarize changes** | ✅ PASS | Phase commit messages; self-review. |
| **Design choices explained** | ✅ PASS | Module docstrings cite the SB decisions and the reconciliation. |
| **Update supporting documents** | ✅ PASS | The plan and the Definition of Done hold no documentation item. `CLAUDE.md` `## Architecture` does not list `splits` (nor `categorization` or `categories` from earlier children); recorded as a Minor epic-level note in the code review, not a policy failure of this child. |
| **Provide next steps** | ✅ PASS | Section 10 below. |

---

## 3. Language-Specific Code Change Policy Compliance

### Section 3A: Python Code Change Policy Compliance

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Formatting with Black** | ✅ PASS | 397 files unchanged. |
| **Linting with Ruff** | ✅ PASS | `All checks passed!` |
| **Type checking with Pyright** | ✅ PASS | 0 errors, 0 warnings, 0 informations (strict). |
| **Testing with Pytest** | ✅ PASS | 3276 passed. |
| **Strong typing** | ✅ PASS | No `Any` in the production modules read; `allocate_cents` uses a constrained type parameter for its order keys. |
| **Suppressions** | ✅ PASS | Self-review spot check of added lines: 0 `noqa`, `type: ignore`, `pyright: ignore`, `eslint-disable`. |
| **Dataclasses for value objects** | ✅ PASS | Frozen dataclasses with `__post_init__` validation in `model.py` and `review_records.py`. |
| **Specific exceptions** | ✅ PASS | `SubCentAmountError`, `ReviewValidationError`, `ReviewStateError`, `ReviewStorageError`; `_mapped_errors` maps by type with no broad `except`. |
| **Logging over print** | ✅ PASS | Module loggers; flag reasons logged with transaction key and codes only. |
| **Assertions** | ✅ PASS | Two `assert` statements in `builder.py` are internal sanity checks (non-null order on the purchase path, exact magnitude sum), as the policy permits. |
| **New dependencies** | ✅ PASS | `pyproject.toml` and `poetry.lock` are not in the diff. |

### Section 3B: TypeScript Code Change Policy Compliance

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Prettier, ESLint, tsc** | ✅ PASS | Confirmation pass, all exit 0. |
| **Architecture boundaries** | ✅ PASS | `desktop/renderer/review/` imports renderer and shared modules only; 0 violations. |
| **Suppressions** | ✅ PASS | 0 `eslint-disable` and 0 `@ts-` tokens added. |
| **New dependencies** | ✅ PASS | `package.json` and `package-lock.json` are not in the diff. |
| **Money handling** | ✅ PASS | Amounts are rendered as received strings; `reviewSourceScan.test.ts` forbids `Number(` and `parseFloat` on amounts, `window`, index lookups, and Node or Electron imports in `desktop/renderer/review/`. |

### Section 3D: JSON Configuration Policy Compliance

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Schema validation** | ✅ PASS | `test_contract_completeness`, `test_every_example_validates`, and the Ajv contract tests (`protocol-v1-review.contract.test.ts`). |
| **Pre-existing contracts** | ✅ PASS | `git diff --name-status` shows every contract file as added (`A`); no existing schema changes. `test_preexisting_method_schemas_unchanged` and `test_common_split_definition_unchanged` pin this; `protocol_version` stays `1.0`. |
| **Synthetic examples** | ✅ PASS | Examples use `Example Store`, `txn-0001`, `-42.10`. |

---

## 4. Language-Specific Unit Test Policy Compliance

### Section 4A: Python Unit Test Policy Compliance

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Use Pytest** | ✅ PASS | pytest through the launcher. |
| **Coverage expectation** | ✅ PASS | Per-file figures meet thresholds; repository total from the final-QC artifact 99.69% line, 98.73% branch; CI step `Enforce Python coverage thresholds` pending integration CI (see `## CI Cross-check`). |
| **Organization** | ✅ PASS | `tests/splits/` and `tests/sidecar/` mirror production; unique basenames (`test_splits_*`). |
| **Property-based tests** | ✅ PASS | Hypothesis tests for allocation, builder sum and permutation invariance, and the memo bound. |
| **No temporary files** | ✅ PASS | None. |

### Section 4B: TypeScript Unit Test Policy Compliance

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Use Jest; mirrored layout** | ✅ PASS | `tests/desktop/renderer/review/` mirrors `desktop/renderer/review/`. |
| **Use the launcher** | ✅ PASS | 810 passed. |
| **Fake timers** | ✅ PASS | jsdom component tests with a fake port and fake timers. |
| **Per-file thresholds** | ✅ PASS | `jest.config.cjs` adds `reviewProductionFiles` (seven files) to `perFileThresholds`; no exclusion. |

---

## 5. Test Coverage Detail

| Module group | Tests | Lines Covered | Status |
|-----------|--------------|---------------|--------|
| `quicken_helper/splits/` (16 files) | `tests/splits/**` | 968/968 statements, 209/210 branches | ✅ |
| `quicken_helper/sidecar/handlers_review.py`, `payloads_review.py` | `test_sidecar_handlers_review.py`, `test_sidecar_payloads_review.py`, `test_sidecar_contract_review.py` | 162/162 statements, 12/12 branches | ✅ |
| `sidecar/context.py`, `dispatcher.py`, `storage/catalog.py` (modified) | `test_sidecar_context.py`, `test_sidecar_main.py`, `test_storage_catalog.py`, contract tests | 250/250 statements, 36/36 branches | ✅ |
| `desktop/renderer/review/` (6), `v1-review.ts`, `app.tsx`, `useSidecarTask.ts`, `v1-methods.ts` | `tests/desktop/renderer/review/**`, `app.test.tsx`, contract and method-map tests | 304/304 lines, 137/137 branches | ✅ |

**Not covered:** one branch of `quicken_helper/splits/components.py` (19/20). The `integration`-marked PostgreSQL test does not run locally.

---

## 6. Test Execution Metrics

| Metric | Value | Status |
|--------|-------|--------|
| Total Tests | 3276 pytest and 810 Jest | ✅ |
| Tests Passed | 100% | ✅ |
| Tests Failed | 0 | ✅ |
| Execution Time | pytest 79.73 s; Jest 7 s | ✅ Fast |
| Test File Size | largest changed test file 649 logical lines (`protocol-v1.contract.test.ts`); largest new test file 612 (`test_sidecar_handlers_review.py`) | ✅ PASS |
| Code Coverage | Python 99.69% / 98.73%; TypeScript 100% / 100% | ✅ |

---

## 7. Code Quality Checks

**For Python:**

| Check | Command | Result | Status |
|-------|---------|--------|--------|
| Black Formatting | `poetry run black --check .` | exit 0, 397 files unchanged (`final-qc-python-static.2026-12-06T00-36.md`) | ✅ |
| Ruff Linting | `poetry run ruff check --no-fix` | exit 0 | ✅ |
| Pyright Type Checking | `poetry run pyright` | 0 errors, 0 warnings, 0 informations | ✅ |
| Pytest Tests | launcher `pytest --cov --cov-branch --cov-report=term-missing` | 3276 passed (`final-qc-pytest.2026-12-06T00-36.md`) | ✅ |

**For TypeScript:**

| Check | Command | Result | Status |
|-------|---------|--------|--------|
| Prettier | `npm run format:check` | exit 0 (`final-qc-typescript-static.2026-12-06T00-36.md`) | ✅ |
| ESLint | `npm run lint` | exit 0 | ✅ |
| tsc | `npm run typecheck` | exit 0 | ✅ |
| dependency-cruiser | `npm run lint:arch` | 0 violations | ✅ |
| Vite build | `npm run build:renderer` | exit 0 | ✅ |
| Jest | launcher `jest --coverage` | 810 passed (`final-qc-jest.2026-12-06T00-36.md`) | ✅ |

**Reviewer runs (check-only):**

| Check | Command | Result | Status |
|-------|---------|--------|--------|
| Privacy scan, range mode to the review head | `python -m scripts.privacy.check_private_data --mode range --base 31e0ea028d6401993e8132d82cf971756691e0bc --head 6ded9385437657705a1d644c12ea582d0212b9bf` | EXIT 1; PRV006 session-link = 2 (commit messages of `607b4e2` and `632a174`); every other rule 0; baselined 0 | ⚠️ accepted deviation AD-1 (non-blocking) |
| Privacy scan, range mode over the integration branch | same, `--base origin/main --head origin/epic/all-in-one-helper-integration` | EXIT 1; PRV006 = 2 (commit messages of `2c0cb0c` and `4699bab` of #63) | ℹ️ pre-existing on the integration branch |
| Privacy scan, tree mode | executor confirmation pass `privacy-scan.2026-12-06T00-36.md` | EXIT 0; PRV001-PRV012 all 0; baselined 3; stale 0 | ✅ |
| Coverage re-read | `python -c` over `artifacts/python/coverage.json` and `artifacts/typescript/coverage/coverage-summary.json` | totals and per-file figures equal the final-QC artifacts | ✅ |
| Coverage freshness | `git diff --name-only 35b390b 6ded938` | 7 Markdown evidence files only | ✅ |
| Commit trailers | `git log --format='%h %(trailers:key=Claude-Session,valueonly)' 31e0ea0..HEAD` | trailer on `607b4e2` and `632a174` only; `6ded938` names the trailer key in body prose and carries no trailer line and no session URL (`git log --format=%B` session-URL count over the range: 2) | ✅ (AD-1 accepted) |
| Commit identity | `git log --format='%h %ae %s' 31e0ea0..HEAD` | 12 commits, GitHub noreply address | ✅ |
| File size | logical line count (`len(read().splitlines())`) over every added or modified covered file | maximum 757 (`v1-methods.ts`); none above 800 | ✅ |

The reviewer did not re-run format, lint, type checks, or the test suites, as the delegation directs; results are read from the final-QC confirmation artifacts, which the freshness check ties to the reviewed head.

---

## CI Cross-check

| Check | Claimed outcome | Claimed figure | Head | Source |
|-------|-----------------|----------------|------|--------|
| quality-checks7 / Python 3.13 static (local equivalent) | pass | Black 397 unchanged; Ruff 0; Pyright 0 errors | 35b390bfbc205d660d0106602bd7f26aea14335e (code head; reviewed head 6ded9385437657705a1d644c12ea582d0212b9bf adds Markdown only) | `final-qc-python-static.2026-12-06T00-36.md`; CI result pending (integration pull request) |
| quality-checks7 / Code Quality & Tests (3.13) (local equivalent) | pass | pytest 3276 passed | 35b390bfbc205d660d0106602bd7f26aea14335e | `final-qc-pytest.2026-12-06T00-36.md`; CI result pending |
| Enforce Python coverage thresholds (step, local equivalent) | pass | 99.69% line, 98.73% branch against 85% / 75% | 35b390bfbc205d660d0106602bd7f26aea14335e | `final-qc-pytest.2026-12-06T00-36.md`; reviewer re-read of `artifacts/python/coverage.json`; CI result pending |
| desktop / TypeScript toolchain (local equivalent) | pass | Prettier, ESLint, tsc, dependency-cruiser clean; Jest 810 passed; 100% / 100%; renderer build exit 0 | 35b390bfbc205d660d0106602bd7f26aea14335e | `final-qc-typescript-static.2026-12-06T00-36.md`, `final-qc-jest.2026-12-06T00-36.md`; CI result pending |
| Privacy scan (local equivalent) | fail | tree mode 0 findings; range mode PRV006 = 2 on the two accepted trailer commits | 6ded9385437657705a1d644c12ea582d0212b9bf | reviewer range run (section 7); `privacy-scan.2026-12-06T00-36.md`; the range-mode result is the owner-accepted deviation AD-1 and the integration branch already reports the same rule for #63 commits; hand-off item in section 8 |
| Desktop packaging smoke | fail | not run (no local equivalent run, no CI run) | 6ded9385437657705a1d644c12ea582d0212b9bf | Recorded as `fail` because no passing evidence exists; pending integration CI and non-blocking under `child_ci: integration_only`. `handlers_review.py` and `quicken_helper/splits/` use static imports only |
| Postgres integration (Linux) | fail | not run (`tests/storage/test_storage_postgres_integration.py` gains the split tables) | 6ded9385437657705a1d644c12ea582d0212b9bf | Recorded as `fail` because no passing evidence exists; pending integration CI and non-blocking |

The reviewed head from `git log -1` is `6ded9385437657705a1d644c12ea582d0212b9bf`.

---

## Evidence Location Compliance

- All evidence of this feature is under `.dev/active/0068-split-builder-review-screen/evidence/<kind>/` (`baseline/`, `other/`, `qa-gates/`). The reviewer scan of `git diff --name-only --diff-filter=AM 31e0ea0..HEAD` lists no path under `artifacts/baselines/`, `artifacts/qa/`, `artifacts/evidence/`, or `artifacts/coverage/`, and no path under `artifacts/` at all.
- `validate_evidence_locations.py` is not present in this repository (`scripts/dev_tools/validate_evidence_locations.py` absent); the manual diff scan replaces it. Verdict: PASS.

## Documentation Surface Check

`docs/documentation-estate/docs-profile.json` is absent on the branch head; the check is not applicable and produces no finding.

## Vendored Push-Down Exemptions

No `vendored-coverage-exemptions.json` beside either coverage output. `.push-down-manifest.json`, `config/`, and `pyproject.toml` are not in the branch diff. `jest.config.cjs` adds per-file threshold entries (`reviewProductionFiles`) and no `coveragePathIgnorePatterns` entry. No `omit` or `exclude` entry was added. Verdict: PASS.

## Agent-Memory Content Review

| File | Change | Tone | Personal data | Secrets | Status |
|------|--------|------|---------------|---------|--------|
| `.claude/agent-memory/atomic-executor/MEMORY.md` | 3 index lines | neutral | none | none | ✅ PASS |
| `.claude/agent-memory/atomic-executor/project_pytest_basename_collision.md` | new note | neutral, factual | none | none | ✅ PASS |
| `.claude/agent-memory/atomic-executor/project_record_lookup_lint_and_session_trailer.md` | new note | neutral, factual | none | none | ✅ PASS |
| `.claude/agent-memory/atomic-executor/project_sidecar_module_count_pin.md` | new note | neutral, factual | none | none | ✅ PASS |
| `.claude/agent-memory/atomic-planner/feedback_plan_design_traps.md` | one line | neutral | none | none | ✅ PASS |

The privacy range scan reports no finding in these files.

## Epic Owner Rules (`.dev/epics/all-in-one-helper/epic.md`)

| Rule | Status | Evidence |
|------|--------|----------|
| No personal data; synthetic fixtures only | ✅ PASS | Fixtures and examples use `Example Store`, `Example Widget`, `txn-0001`, `-42.10`; tree scan exit 0; range scan file content 0 findings. |
| Profile, database, and tokens outside the repository | ✅ PASS | No data or database file in the diff; the repository opens the orders database of the user data directory at run time. |
| Exact decimal money | ✅ PASS | Integer cents in the builder; `from_cents` builds `Decimal` from digit tuples; money columns use the child 1 money type; the renderer applies no numeric conversion. |
| No prompt blocks processing; uncertain results flagged | ✅ PASS | Closed SB12 flag set; unreconcilable orders are flagged without splits. |
| Noreply commits, no session link | ✅ PASS (owner-accepted non-blocking deviation) | Noreply address on all 12 commits. `Claude-Session` trailers on `607b4e2` and `632a174` only, accepted as AD-1 under OD-27 and OD-29 (`evidence/other/review-inputs.2026-12-06T00-30.md`). No other commit carries the trailer or a session URL. No history rewrite. |
| Per-file thresholds; no temporary files, waits, or network in tests | ✅ PASS | Sections 1.2 and 1.4. |

## Other Workflow Rules

- CI-dependent items (`Postgres integration (Linux)`, `Desktop packaging smoke`, `Privacy scan`, `CI Required Gate`) are non-blocking pending-integration-CI items under `child_ci: integration_only` and fast mode.
- Tier classification: `quality-tiers.yml` is absent; not applicable.
- File-size baseline: unchanged.
- Owner directives: the delegation carries OD-29 (`accept_nonblocking_deviation`); decision recorded in `artifacts/orchestration/owner-directive-decisions/a113f1f1e5f13b02b/OD-29.md` as honored.
- PR context: `artifacts/pr_context.summary.txt` was generated at 2026-12-06 00:39:21 UTC for head `6ded938`; it is current.

---

## 8. Gaps and Exceptions

### Identified Gaps

- Blocking: none.
- Hand-off item, non-blocking (accepted deviation AD-1): the privacy scanner flags the `Claude-Session` trailer as PRV006 in range mode. The CI `Privacy scan` job runs range mode over the pull request's own commits, so the integration pull request into `main` will report PRV006 for `607b4e2`, `632a174`, and the #63 commits `2c0cb0c` and `4699bab` already on the integration branch. `config/privacy-baseline.json` has no commit-message entry form. OD-29 accepts the trailers in history; how the CI job is to pass on the integration pull request (for example a scanner baseline for these four commit identifiers, or another owner-approved route) is an epic-level decision outside this child.
- Advisory Warning (non-blocking): `desktop/shared/protocol/v1-methods.ts` at 757 logical lines.
- Design observations recorded in `code-review.2026-12-06T00-39.md` (all non-blocking).
- Pending integration CI (non-blocking): the `spec.md` criterion on toolchains and CI green, and the Definition of Done item on Windows CI.

### Approved Exceptions

- AD-1: `Claude-Session` trailers on `607b4e2` and `632a174`, accepted by the owner under OD-27 and OD-29 (`evidence/other/review-inputs.2026-12-06T00-30.md`).

### Removed/Skipped Tests

- None. Existing tests changed only to add the review methods to counts and mirrors.

---

## 9. Summary of Changes

The branch adds the split builder of epic #62 child 6: an integer-cent largest-remainder allocator, item tax, residual tax, fee, shipping, deposit, and tip allocation, zero-tolerance reconciliation with a closed flag set, multi-charge and refund handling, the deterministic memo rule, the input fingerprint, one storage migration with four tables, the review repository and service, seven `review.*` sidecar methods with contracts on both sides, and the renderer review view with approve, approve-all-unflagged, category edit, and tag edit.

---

## 10. Compliance Verdict

### Overall Status: ✅ COMPLIANT

Toolchain, coverage, file-size, suppression, dependency, evidence-location, and content privacy checks pass on the reviewed head. The commit-trailer deviation is owner-accepted and non-blocking. No blocking finding.

---

### Policy-by-Policy Summary

#### General Code Change Policy (Section 2)
- ✅ Before Making Changes; ✅ Design Principles; ✅ Module & File Structure; ✅ Naming, Docs, Comments; ✅ Toolchain Execution; ✅ Summarize & Document

#### Language-Specific Code Change Policy (Section 3)
- ✅ Python; ✅ TypeScript; ✅ JSON contracts

#### General Unit Test Policy (Section 1)
- ✅ Core Principles; ✅ Coverage & Scenarios; ✅ Test Structure; ✅ External Dependencies; ✅ Policy Audit

#### Language-Specific Unit Test Policy (Section 4)
- ✅ Python; ✅ TypeScript

---

### Recommendation

**Ready for the child's DONE.**

1. Before the integration pull request into `main`, decide how the CI `Privacy scan` range-mode PRV006 findings on the four accepted trailer commits are handled.
2. On the integration pull request, confirm `Postgres integration (Linux)`, `Desktop packaging smoke`, `Privacy scan`, and `CI Required Gate`, then check off the two pending-CI items of `spec.md`.
3. Split `v1-methods.ts` by method family before the next child adds methods.

---

## Appendix A: Test Inventory

- Added Python tests: `tests/splits/` (`test_allocation.py`, `test_builder.py`, `test_builder_properties.py`, `test_components.py`, `test_fingerprint.py`, `test_flags.py`, `test_memo.py`, `test_reconcile.py`, `test_splits_migrations.py`, `test_splits_repository.py`, `test_splits_service.py`, `test_upstream.py`) with support modules `review_fakes.py`, `split_factories.py`, `upstream_factories.py`; `tests/sidecar/test_sidecar_contract_review.py`, `test_sidecar_handlers_review.py`, `test_sidecar_payloads_review.py` with `review_harness.py`, `review_methods.py`.
- Modified Python tests: `tests/sidecar/sidecar_harness.py`, `test_sidecar_context.py`, `test_sidecar_contract.py`, `test_sidecar_main.py`; `tests/storage/test_storage_catalog.py`, `test_storage_postgres_integration.py`, `test_storage_selection.py`.
- Added TypeScript tests: `tests/desktop/renderer/review/` (`CategoryEditor.test.tsx`, `ReviewRow.test.tsx`, `ReviewView.test.tsx`, `TagEditor.test.tsx`, `reviewFormat.test.ts`, `reviewReducer.test.ts`, `reviewSourceScan.test.ts`, `reviewViewFixtures.ts`); `tests/desktop/contracts/protocol-v1-review.contract.test.ts`, `reviewFixtures.ts`; `tests/desktop/shared/protocol/v1-review.test.ts`.
- Modified TypeScript tests: `tests/desktop/contracts/protocol-v1.contract.test.ts`, `tests/desktop/renderer/app.test.tsx`, `tests/desktop/shared/ipc/channels.test.ts`, `tests/desktop/shared/protocol/v1-methods.test.ts`.
- No test removed or skipped.

---

## Appendix B: Toolchain Commands Reference

**Reviewer verification commands:**
```bash
git rev-parse HEAD
git merge-base origin/epic/all-in-one-helper-integration HEAD
git diff --stat 31e0ea0..HEAD
git diff --name-status 31e0ea0..HEAD
git diff --name-only 35b390b HEAD
git log --format='%h %(trailers:key=Claude-Session,valueonly)' 31e0ea0..HEAD
git log --format='%h %ae %s' 31e0ea0..HEAD
git diff 31e0ea0..HEAD -- jest.config.cjs config .push-down-manifest.json pyproject.toml
env -u VIRTUAL_ENV poetry run python -m scripts.privacy.check_private_data --mode range --base 31e0ea028d6401993e8132d82cf971756691e0bc --head 6ded9385437657705a1d644c12ea582d0212b9bf
env -u VIRTUAL_ENV poetry run python -m scripts.privacy.check_private_data --mode range --base origin/main --head origin/epic/all-in-one-helper-integration
```

---

**Audit Completed By:** feature-review agent  
**Audit Date:** 2026-12-06  
**Policy Version:** Current (as of audit date)
