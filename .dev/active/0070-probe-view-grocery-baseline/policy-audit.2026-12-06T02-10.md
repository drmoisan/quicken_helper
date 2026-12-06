# Policy Compliance Audit: Probe View and Grocery Baseline (Issue #70)

---

**Audit Date:** 2026-12-06  
**Code Under Test:** merge base `337f4ebd77681bc6b1e7e9e1abd90e5378ebdb0c` of the base branch `origin/epic/all-in-one-helper-integration` and reviewed head `2b84df60261e057cc1908cc1b19626918dc9cf02` (branch `feature/probe-view-grocery-baseline-70-exec-r1`); the diff between them lists the changed files (265 files, 28998 insertions, 161 deletions)  
**Review Type:** Re-audit (R4) after remediation cycle 1 (four findings of `remediation-inputs.2026-12-06T00-08.md`, plus optional FR-17) and remediation cycle 2 (integration-sync merge `21a21b6`, pin fix `cfa66ea`); epic #62 child in fast mode with `child_ci: integration_only`; no child pull request and no workflow run exist for the branch

**Coverage Metrics by Language:**

| Language | Files Changed | Tests | Test Result | Baseline Coverage | Post-Change Coverage | New Code Coverage |
|----------|--------------|-------|-------------|-------------------|---------------------|-------------------|
| Python (`.py`) | 77 Python files: 24 production files added, 6 production files modified (`categorization/exclusion.py`, `sidecar/context.py`, `sidecar/dispatcher.py`, `storage/catalog.py`, `settings/model.py`, `settings/validation.py`), 47 test files added or modified | 4041 tests | ✅ 4041 pass, 0 fail | 99.65% lines, 98.65% branches (`Phase 0 baseline`) | 99.75% lines, 98.92% branches (`final-qc-pytest.2026-12-06T01-52.md`; 12853/12885 lines, 3025/3058 branches) | 100% lines (1763/1763 new production lines covered), 100% branches (384/384) |
| TypeScript (`.ts`) | 15 production files added (12 executable, 3 type-only), 2 production files modified (`app.tsx`, `v1-methods.ts`), 22 test files added or modified, `jest.config.cjs` modified | 1039 tests in 100 suites | ✅ 1039 pass, 0 fail | 100% lines, 100% branches (`Phase 0 baseline`) | 100% lines, 100% branches (`final-qc-jest.2026-12-06T01-52.md`; 2629/2629 lines, 1576/1576 branches) | 100% lines (446/446 new production lines covered), 100% branches (376/376) |
| JSON contracts (`.json`) | 21 added, 5 modified (`common.schema.json` additions only, two settings examples, the handshake example, `package.json` one script line) | Python and TypeScript contract tests | ✅ pass | N/A (data files) | N/A (data files) | N/A |
| Markdown and other | feature folder (plans, evidence, earlier review artifacts), 8 agent-memory files | N/A | N/A | N/A | N/A | N/A |

### Coverage Evidence Checklist

- Python baseline coverage artifact: `.dev/active/0070-probe-view-grocery-baseline/evidence/baseline/pytest-baseline.2026-12-05T13-53.md` (full suite, 99.65% / 98.65%)
- Python post-change coverage artifact: `.dev/active/0070-probe-view-grocery-baseline/evidence/qa-gates/final-qc-pytest.2026-12-06T01-52.md` and `coverage-comparison.2026-12-06T01-52.md`; `artifacts/python/coverage.json` and `artifacts/python/lcov.info` (written by the final full run at 2026-12-06T01-51 UTC; reviewer re-read: 12853/12885 lines, 3025/3058 branches)
- TypeScript baseline coverage artifact: `.dev/active/0070-probe-view-grocery-baseline/evidence/baseline/jest-baseline.2026-12-05T13-53.md` (100% / 100%)
- TypeScript post-change coverage artifact: `.dev/active/0070-probe-view-grocery-baseline/evidence/qa-gates/final-qc-jest.2026-12-06T01-52.md`; `artifacts/typescript/coverage/coverage-summary.json` and `lcov.info` (written by the same final run; reviewer re-read: 2629/2629 lines, 1576/1576 branches)
- PowerShell baseline coverage artifact: N/A - out of scope (no PowerShell file in the branch diff)
- PowerShell post-change coverage artifact: N/A - out of scope (no PowerShell file in the branch diff)
- Per-language comparison summary: section 1.2.1 below

Baseline coverage is read from the plan's `Phase 0 baseline` artifact, one run of the language's gate.

The final-QC pass ran on the merged head `1767361`, whose code tree is that of `cfa66ea5143a2ffc487374c0f0ec989364c89d37`. `cfa66ea..2b84df6` adds feature-folder evidence and plan check marks only, so the final-QC figures apply to the reviewed head. No file under `quicken_helper/`, `desktop/`, `tests/`, or `scripts/` is newer than `artifacts/python/coverage.json` (reviewer `find -newer`: 0 files). The reviewer's two selection runs were made without coverage flags and did not rewrite either coverage file (modification times unchanged).

**CI-proven checks:** none. No child pull request or workflow run exists (`child_ci: integration_only`); workflow `CI` first runs on the integration pull request. Format, lint, and type-check results are read from the final-QC static artifacts and were not re-run.

---

## Executive Summary

The branch adds the `probe.run` sidecar method and the QDX Probe view, the `quicken_helper/grocery/` package with storage through catalog migrations, five `grocery.*` sidecar methods with schemas and examples, five further `grocery` settings, and the Grocery Report view. Since the first review it also holds the fixes of remediation cycle 1 and the merge of the integration tip (children #65 and #68).

The four blocking findings of the first review are closed in the delivered code, each with tests that exercise the composed behavior: the reviewer's first-review reproductions now show the corrected behavior, and the committed tests of each fix pass on the reviewed head. The keep-both merge resolution dropped no registration and no test of either side, and the count pins match the merged set. The upstream function `eligible_from_stored_result` (decision DM-1) is additive: the diff of `quicken_helper/categorization/exclusion.py` removes docstring lines only, and no existing test of `tests/categorization/` changed.

Every toolchain stage of both languages is clean in the final pass on the merged code tree, every changed production file measures 100% line and branch coverage, no file exceeds 800 logical lines, and one file is in the 700-line advisory tier (`desktop/shared/protocol/v1-methods.ts`, 795 lines, non-blocking Warning).

No blocking finding remains. One acceptance criterion (S-25) stays unchecked because it includes the CI `Privacy scan` job, which runs on the integration pull request.

**Policy documents evaluated:**
- ✅ `.claude/rules/general-code-change.md`
- ✅ `.claude/rules/general-unit-test.md`
- ✅ `.claude/rules/quality-tiers.md` (not adopted: `quality-tiers.yml` is absent at the repository root; tier classification not applicable)
- ✅ `.claude/rules/self-explanatory-code-commenting.md`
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

The delegation names the full branch diff from the merge base `337f4eb` to the head `2b84df6` as the scope and states "Do not narrow the scope." No narrowing to a plan, task, phase, file subset, or language was requested, and no caller text was rejected.

The delegation states: "Read the static-step results from those artifacts; do not re-run format, lint, or type checks." This matches the evidence model of the review (static results are read from the final-QC artifacts) and skips no check: the results of all three steps are evaluated in sections 2.5 and 7. It is not a scope narrowing.

The delegation lists four items to verify specifically. They were verified in addition to the full audit, not in place of it.

---

## 1. General Unit Test Policy Compliance

### 1.1 Core Principles

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Independence** - Tests run in any order | ✅ PASS | Each test builds its own fakes or in-memory database; the full suite passes under `pytest -n auto` and Jest parallel workers. |
| **Isolation** - Each test targets single behavior | ✅ PASS | One mirrored test file per module; the remediation tests are in four new files, one per composed behavior. |
| **Fast Execution** - Tests complete quickly | ✅ PASS | pytest 35 s for 4041 tests; Jest 5 s for 1039 tests. |
| **Determinism** - Consistent results | ✅ PASS | Injected clocks in `bls.py` and `repository.py`; derandomized Hypothesis; the App-level start-up test delivers each answer itself and uses no timer (reviewer search of the added lines: no real timer or wall-clock read). |
| **Readability & Maintainability** - Clear structure | ✅ PASS | Descriptive names, docstrings, Arrange-Act-Assert sections. |

### 1.2 Coverage and Scenarios

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Baseline Coverage Documented** | ✅ PASS | **Baseline:** Python 99.65% lines, 98.65% branches; TypeScript 100% / 100%<br>**Artifact:** `evidence/baseline/pytest-baseline.2026-12-05T13-53.md`, `evidence/baseline/jest-baseline.2026-12-05T13-53.md` |
| **No Coverage Regression** | ✅ PASS | **Post-change coverage:** Python 99.75% / 98.92%; TypeScript 100% / 100%<br>**Change:** Python +0.10% lines, +0.27% branches; TypeScript +0.00% / +0.00%<br>**Status:** `coverage-comparison.2026-12-06T01-52.md` has no FAIL row |
| **Changed Files Meet Thresholds** | ✅ PASS | 30 of 30 changed Python production files and 14 of 14 changed executable TypeScript production files at 100% line and 100% branch against 85% line and 75% branch (root `CLAUDE.md`); reviewer re-read of both coverage files found no changed file below 100%. |
| **New Code Coverage ≥90%** | ✅ PASS | Python 100% lines (1763/1763) and 100% branches (384/384) over the 24 new production files; TypeScript 100% lines (446/446) and 100% branches (376/376) over the 12 new executable production files. |
| **Comprehensive Coverage** | ✅ PASS | Every production module has a mirrored test file. The four composed behaviors that the first review found untested now have tests: `test_grocery_analysis_rejudge.py`, `test_grocery_wiring_judgment.py`, `test_grocery_analysis_reconcile.py`, the two-month tests of `test_grocery_bls.py`, and `app.startup-busy.test.tsx`. |
| **Positive Flows** - Valid inputs | ✅ PASS | For example `test_run_without_loaded_qif_sends_one_judgment_request`, `test_stored_result_without_exclusion_gives_an_eligible_item`, `test_research_example_buckets`. |
| **Negative Flows** - Invalid inputs | ✅ PASS | For example `test_stored_result_with_exclusion_reason_gives_none`, `test_correct_is_refused_while_the_list_file_is_invalid`, `test_grocery_methods_reject_unknown_params`. |
| **Edge Cases** - Boundary conditions | ✅ PASS | `test_cached_earlier_month_does_not_answer_a_later_published_month`, `test_unpublished_purchase_month_requests_once_inside_refresh_age`, `test_marker_without_cached_month_is_requested`, `test_bounded_run_keeps_stored_transactions_outside_the_range` (both range ends). |
| **Error Handling** - Error paths | ✅ PASS | `test_failed_request_writes_no_marker`, `test_failed_store_keeps_the_previous_rows`, `test_invalid_backup_falls_back_to_default`, and the error mapping tests of the handlers. |
| **Concurrency** - If applicable | ✅ PASS | `no view shows a busy error after start-up` and `the analysis start waits when another task is running` model the dispatcher busy rule at `App` level; `test_grocery_sync_method_is_busy_while_task_runs` covers the sidecar side. |
| **State Transitions** - If applicable | ✅ PASS | Reducer tests of the `opening` and `waiting` phases; service tests that run twice with a changed judge, a changed item set, and a changed transaction key. |

### 1.2.1 Per-Language Coverage Comparison

- Python (`.py`): Baseline: 99.65% lines / 98.65% branches (from the `Phase 0 baseline` artifact) -> Post-change: 99.75% lines / 98.92% branches (full final-QC run; 12853/12885 lines, 3025/3058 branches). Change: +0.10% lines / +0.27% branches. New/changed-code coverage: 100% lines (1763/1763 new production lines covered) and 100% branches (384/384). New files: 24 added production files (21 under `quicken_helper/grocery/`, `sidecar/handlers_grocery.py`, `sidecar/handlers_probe.py`, `sidecar/payloads_grocery.py`), each 100% / 100%. Modified files: `categorization/exclusion.py` (58/58, 12/12), `sidecar/context.py` (146/146, 12/12), `sidecar/dispatcher.py` (101/101, 24/24), `storage/catalog.py` (23/23, 2/2), `settings/model.py` (62/62, 2/2), `settings/validation.py` (81/81, 14/14), each 100% / 100% (Phase 0 100% / 100%). No regression on changed lines. Governing thresholds: 85% line and 75% branch (root `CLAUDE.md`). Disposition: PASS. Evidence: `evidence/baseline/pytest-baseline.2026-12-05T13-53.md`, `evidence/qa-gates/final-qc-pytest.2026-12-06T01-52.md`, `evidence/qa-gates/coverage-comparison.2026-12-06T01-52.md`.
- TypeScript (`.ts`): Baseline: 100% lines / 100% branches (from the `Phase 0 baseline` artifact) -> Post-change: 100% lines / 100% branches (full final-QC run; 2629/2629 lines, 1576/1576 branches). Change: +0.00% lines / +0.00% branches. New/changed-code coverage: 100% lines (446/446 new production lines covered) and 100% branches (376/376). New files: five under `desktop/renderer/probe/` and seven under `desktop/renderer/grocery/`, each 100% / 100%; the type-only files `probeApi.ts`, `groceryApi.ts`, and `v1-grocery.ts` have no executable statement and no coverage entry. Modified files: `app.tsx` (31/31, 18/18), `v1-methods.ts` (8/8, 0/0), each 100% / 100% (Phase 0 100% / 100%). No regression on changed lines. Governing thresholds: 85% line and 75% branch (root `CLAUDE.md`). Disposition: PASS. Evidence: `evidence/baseline/jest-baseline.2026-12-05T13-53.md`, `evidence/qa-gates/final-qc-jest.2026-12-06T01-52.md`, `evidence/qa-gates/coverage-comparison.2026-12-06T01-52.md`.
- PowerShell, C#, Bash: zero changed files on the branch; no coverage verdict required.

### 1.3 Test Structure and Diagnostics

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Clear Failure Messages** | ✅ PASS | Assertions compare exact decimal strings, key sets, request lists, and error codes. |
| **Arrange-Act-Assert Pattern** | ✅ PASS | Section markers in the Python and TypeScript tests of both cycles. |
| **Document Intent** | ✅ PASS | Test docstrings and `it(...)` titles state scenario and outcome. |

### 1.4 External Dependencies and Environment

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Avoid External Dependencies** | ✅ PASS | BLS requests go through an injected opener with canned payloads; storage tests use in-memory SQLite; the model client is a recording fake. The reviewer's selection run with `QUICKEN_HELPER_DATA_DIR` set to an empty scratch directory left that directory empty. |
| **Use Mocks/Stubs** | ✅ PASS | `tests/grocery/grocery_fakes.py` (the fake repository gained `delete_transactions` with the port), `FakeCategorizerLlm`, `BusyRuleBridge` over `FakeQuickenHelperApi`. |
| **Environment Stability** | ✅ PASS | Reviewer search of the added lines of the branch diff for `tmp_path`, `tempfile`, `mkdtemp`, `time.sleep`, `setTimeout`, `Date.now`, and `writeFileSync`: no match. |

### 1.5 Policy Audit Requirement

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Pre-submission Review** | ✅ PASS | This document is the policy audit for the reviewed head `2b84df6`. |

---

## 2. General Code Change Policy Compliance

### 2.1 Before Making Changes

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Clarify the objective** | ✅ PASS | Issue #70, `spec.md`, `user-story.md`; the two remediation-inputs files. |
| **Read existing change plans** | ✅ PASS | `remediation-plan.2026-12-06T00-08.md` (binding decisions and DM-1), `remediation-plan.2026-12-06T01-18.md`. |
| **Document the plan** | ✅ PASS | Every task of both remediation plans is checked against evidence under `evidence/other/` and `evidence/qa-gates/`. |

### 2.2 Design Principles

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Simplicity first** | ✅ PASS | The fixes are local: one reuse rule in `_reusable_lines`, one marker row in the existing price cache, one port operation, two reducer phases. |
| **Reusability** | ✅ PASS | The checked-month marker reuses the price-cache operations; no table or migration was added. |
| **Extensibility** | ✅ PASS | `GroceryRepository` gained `delete_transactions` in the port, the SQL adapter, and the fake in one task. |
| **Separation of concerns** | ✅ PASS | The eligibility decision stays in the upstream module (`eligible_from_stored_result`); the grocery package does not import the construction token and constructs no transaction. The reducer change is inside the grocery view; `OrdersView.tsx` is not in the branch diff. |

### 2.3 Module & File Structure

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Cohesive modules** | ✅ PASS | One concern per module under `quicken_helper/grocery/`. |
| **At or below the 800-line hard limit** | ✅ PASS | Logical line counts (reviewer measurement over the 117 added or modified covered files): `desktop/shared/protocol/v1-methods.ts` 795 (advisory tier, non-blocking Warning in the code review), `tests/desktop/contracts/protocol-v1.contract.test.ts` 692, `tests/sidecar/test_sidecar_contract.py` 604, `tests/sidecar/test_sidecar_handlers_grocery.py` 593, `quicken_helper/sidecar/context.py` 586, `tests/grocery/test_grocery_bls.py` 570; largest grocery production module `bls.py` 491. No file above 800; `config/file-size-baseline.json` is not in the branch diff. |
| **Public vs internal** | ✅ PASS | `__all__` in each module, including the new export in `exclusion.py`; helpers are `_`-prefixed. |
| **No circular dependencies** | ✅ PASS | dependency-cruiser 0 violations (98 modules, 299 dependencies); Pyright clean. |

### 2.4 Naming, Docs, and Comments

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Descriptive names** | ✅ PASS | Domain names from the spec. |
| **Docs/docstrings** | ✅ PASS | Docstrings on every class and function in the inspected files, updated for the changed behavior (`BlsPriceSource`, `GroceryAnalysisService`, `OrderAnalyzer`, `FileGroceryListStore`). |
| **Comment why, not what** | ⚠️ PARTIAL | Decision comments are present at each new branch. The contradiction the first review found in `line_analysis.py` is resolved. In `exclusion.py` the comment above `_CONSTRUCTION_TOKEN` and the `TypeError` text still name `classify_item` as the only constructor (Minor, non-blocking). |

### 2.5 After Making Changes - Toolchain Execution

| Requirement | Status | Evidence |
|------------|--------|----------|
| **1. Formatting** | ✅ PASS | **Command:** `poetry run black --check .`; `npm run format:check`<br>**Result:** 478 files unchanged; Prettier clean |
| **2. Linting** | ✅ PASS | **Command:** `poetry run ruff check --no-fix`; `npm run lint`<br>**Result:** 0 findings each |
| **3. Type checking** | ✅ PASS | **Command:** `poetry run pyright`; `npm run typecheck`<br>**Result:** 0 errors each |
| **4. Architecture boundaries** | ✅ PASS | **Command:** `npm run lint:arch`<br>**Result:** 0 violations |
| **5. Testing** | ✅ PASS | **Command:** launcher `pytest --cov=quicken_helper --cov=scripts --cov-branch --cov-report=term-missing`; launcher `jest --coverage`<br>**Result:** 4041 passed; 1039 passed |
| **Full toolchain loop** | ✅ PASS | One clean pass of every stage on the merged code tree, no restart (`final-qc-*.2026-12-06T01-52.md`). |
| **Explicit reporting** | ✅ PASS | Commands, exit codes, and `Head:` lines are in each final-QC artifact. The `float` count that the first review found inaccurate is corrected in `invariants-privacy.2026-12-06T01-57.md` (6 matches, none on a money or price path). |

### 2.6 Summarize and Document

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Summarize changes** | ✅ PASS | Commit messages name the tasks; the merge commit lists the conflicted files and the pins. |
| **Design choices explained** | ✅ PASS | `## Binding Decisions` and `## Design-Mode Items` of the cycle 1 plan; module docstrings. |
| **Update supporting documents** | ⚠️ PARTIAL | The feature folder is complete. `CLAUDE.md` `## Architecture` does not list the `grocery` package (Info, non-blocking; carried from the first review). |
| **Provide next steps** | ✅ PASS | Section 10 below. |

---

## 3. Language-Specific Code Change Policy Compliance

### Section 3A: Python Code Change Policy Compliance

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Formatting with Black** | ✅ PASS | `final-qc-python-static.2026-12-06T01-52.md` |
| **Linting with Ruff** | ✅ PASS | `All checks passed!` |
| **Type checking with Pyright** | ✅ PASS | 0 errors, 0 warnings, 0 informations |
| **Testing with Pytest** | ✅ PASS | 4041 passed |
| **Strong typing** | ✅ PASS | No `Any` in production code; no `# type: ignore` in the added lines. |
| **Suppressions** | ✅ PASS | Two `# noqa: S310 - trusted HTTPS endpoint: api.bls.gov` comments in `bls.py`, in the pre-authorized format. No other suppression in the added lines of the branch diff (reviewer search). |
| **Dataclasses for value objects** | ✅ PASS | Frozen dataclasses with `__post_init__` checks in `model.py`; `EligibleItem` still raises without the construction token. |
| **Protocols/ABCs for interfaces** | ✅ PASS | `ports.py`, `UrlOpener`. |
| **Specific exceptions** | ✅ PASS | No broad `except`. |
| **Logging over print** | ✅ PASS | Log records carry counts and exception type names only (`test_removed_count_is_logged_without_data`). |
| **New dependencies** | ✅ PASS | `pyproject.toml` and `poetry.lock` are not in the branch diff. |

### Section 3B: TypeScript Code Change Policy Compliance

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Prettier, ESLint, tsc** | ✅ PASS | `final-qc-typescript-static.2026-12-06T01-52.md` |
| **Architecture boundaries** | ✅ PASS | `desktop/preload`, `desktop/main`, and `desktop/shared/ipc` are not in the branch diff. |
| **Suppressions** | ✅ PASS | No `eslint-disable`, `@ts-` directive, or `any` in the added lines. |
| **New dependencies** | ✅ PASS | `package-lock.json` is not in the branch diff; `package.json` changes the `package:sidecar` script line only. |

### Section 3D: JSON Configuration Policy Compliance

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Schema validation** | ✅ PASS | `test_every_example_validates`, `test_dispatcher_messages_validate`, `test_contract_completeness` (57 schema files), `protocol-v1.contract.test.ts`. |
| **Strict JSON only** | ✅ PASS | Parsed by Python `json` and `JSON.parse` in the contract tests. |
| **Pre-existing contracts unchanged** | ✅ PASS | No method schema of the merge base is modified, deleted, or renamed, including those of #65 and #68; `common.schema.json` differs by 76 added lines and 0 removed. |

---

## 4. Language-Specific Unit Test Policy Compliance

### Section 4A: Python Unit Test Policy Compliance

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Use Pytest** | ✅ PASS | pytest with Hypothesis and pytest-xdist, through the launcher. |
| **Coverage expectation** | ✅ PASS | Per-file 100%; repository total from the final-QC artifact 99.75% line, 98.92% branch; CI step `Enforce Python coverage thresholds` pending integration CI (see `## CI Cross-check`). |
| **Organization** | ✅ PASS | `tests/grocery/`, `tests/sidecar/`, and `tests/categorization/` mirror the production packages. |
| **No temporary files** | ✅ PASS | None; the list backup file is exercised through the injected in-memory file seams. |

### Section 4B: TypeScript Unit Test Policy Compliance

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Use Jest; mirrored layout** | ✅ PASS | `tests/desktop/renderer/probe/`, `tests/desktop/renderer/grocery/`, and `tests/desktop/renderer/app.startup-busy.test.tsx` mirror the renderer tree. |
| **Use the launcher** | ✅ PASS | `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest --coverage`; 1039 passed. |
| **Fake timers** | ✅ PASS | No real timer in the added tests. |

---

## 5. Test Coverage Detail

| Module group | Tests | Lines Covered | Status |
|-----------|--------------|---------------|--------|
| `quicken_helper/grocery/` pure core | `test_grocery_model.py`, `test_grocery_units.py`, `test_grocery_normalize.py`, `test_grocery_lists.py`, `test_grocery_list_schema.py`, `test_grocery_buckets.py`, `test_buckets_properties.py`, `test_grocery_baseline.py`, `test_grocery_report.py`, five analysis test modules (including `test_grocery_analysis_reconcile.py` and `test_grocery_analysis_rejudge.py`) | 100% lines and branches | ✅ |
| `quicken_helper/grocery/` I/O and adapters | `test_grocery_lists_store.py`, `test_grocery_overrides.py`, `test_grocery_bls.py`, `test_grocery_repository.py`, `test_grocery_migrations.py`, `test_grocery_item_source.py`, `test_grocery_judge.py`, `test_grocery_grocery_settings.py`, `test_grocery_wiring.py`, `test_grocery_wiring_judgment.py` | 100% | ✅ |
| `quicken_helper/categorization/exclusion.py` | `tests/categorization/test_exclusion.py` (four added tests; no existing test changed) | 100% | ✅ |
| `quicken_helper/sidecar/` probe and grocery handlers, payloads, context, dispatcher | `test_sidecar_handlers_probe.py`, `test_sidecar_probe_parity.py`, `test_sidecar_handlers_grocery.py`, `test_sidecar_payloads_grocery.py`, `test_sidecar_context.py`, `test_sidecar_contract.py`, `test_sidecar_main.py`, `test_sidecar_packaging_data.py` | 100% | ✅ |
| `quicken_helper/settings/`, `quicken_helper/storage/catalog.py` | `test_settings_model.py`, `test_settings_validation.py`, `test_sidecar_settings_handlers.py`, `test_storage_catalog.py`, `test_storage_selection.py` | 100% | ✅ |
| `desktop/renderer/probe/`, `desktop/renderer/grocery/`, `app.tsx`, `v1-methods.ts` | the test files under `tests/desktop/renderer/probe/` and `grocery/`, `app.test.tsx`, `app.status-banner.test.tsx`, `app.startup-busy.test.tsx`, protocol and contract tests | 100% | ✅ |

**Not covered:** no uncovered line or branch in a changed production file.

---

## 6. Test Execution Metrics

| Metric | Value | Status |
|--------|-------|--------|
| Total Tests | 4041 pytest and 1039 Jest | ✅ |
| Tests Passed | 100% | ✅ |
| Tests Failed | 0 | ✅ |
| Execution Time | pytest 35 s; Jest 5 s | ✅ Fast |
| Test File Size | largest changed test file 692 logical lines | ✅ PASS |
| Code Coverage | Python 99.75% / 98.92%; TypeScript 100% / 100% | ✅ |

---

## 7. Code Quality Checks

**For Python:**

| Check | Command | Result | Status |
|-------|---------|--------|--------|
| Black Formatting | `poetry run black --check .` | exit 0, 478 files unchanged | ✅ |
| Ruff Linting | `poetry run ruff check --no-fix` | exit 0 | ✅ |
| Pyright Type Checking | `poetry run pyright` | 0 errors, 0 warnings, 0 informations | ✅ |
| Pytest Tests | launcher `pytest --cov=quicken_helper --cov=scripts --cov-branch --cov-report=term-missing` | 4041 passed | ✅ |

**For TypeScript:**

| Check | Command | Result | Status |
|-------|---------|--------|--------|
| Prettier | `npm run format:check` | exit 0 | ✅ |
| ESLint | `npm run lint` | exit 0 | ✅ |
| tsc | `npm run typecheck` | exit 0 | ✅ |
| dependency-cruiser | `npm run lint:arch` | 0 violations | ✅ |
| Jest | launcher `jest --coverage` | 1039 passed | ✅ |
| Renderer build | `npm run build:renderer` | built | ✅ |

**Reviewer runs (check-only):**

| Check | Command | Result | Status |
|-------|---------|--------|--------|
| Privacy scan, range mode to the review head | `env -u VIRTUAL_ENV poetry run python -m scripts.privacy.check_private_data --mode range --base 337f4ebd77681bc6b1e7e9e1abd90e5378ebdb0c --head HEAD` | EXIT 0; PRV001-PRV012 all 0; baselined 0; stale 0 (generic rules; owner patterns not supplied locally) | ✅ |
| Privacy scan, tree mode | `env -u VIRTUAL_ENV poetry run python -m scripts.privacy.check_private_data --mode tree` | PRV001-PRV012 all 0; baselined 3; stale 0 | ✅ |
| Coverage re-read | scratch script over `artifacts/python/coverage.json` and `artifacts/typescript/coverage/coverage-summary.json` | figures match the final-QC artifacts; no changed production file below 100% | ✅ |
| Python selection for the fixes and the merged registrations | launcher `pytest` over `tests/grocery`, `tests/categorization/test_exclusion.py`, four `tests/sidecar` modules, and `tests/storage/test_storage_catalog.py`, with the data directory set to an empty scratch directory | 669 passed; the scratch data directory stayed empty | ✅ |
| Jest selection for start-up, grocery, protocol, and contract tests | launcher `jest` over `app.startup-busy.test.tsx`, `app.test.tsx`, `tests/desktop/renderer/grocery`, `tests/desktop/shared`, `tests/desktop/contracts` | 18 suites, 163 passed | ✅ |
| First-review reproductions | the reviewer's scratch scripts `probe1.py` and `probe3.py` of the first review, unchanged | corrected behavior for findings 1, 2, and 3 (details in the code review) | ✅ |
| Merge parents comparison | `git diff -U0` of each conflicted file against `337f4eb` and against the pre-merge head `cfd0462` | removed lines are count pins, one docstring, and comments only | ✅ |

**Notes:**
Static stages were not re-run by the reviewer; their results are read from the final-QC artifacts on the merged code tree.

---

## CI Cross-check

No child CI run exists: the child has no pull request and dispatches no workflow (`child_ci: integration_only`). Every row below is local evidence; the CI result of each check is pending integration CI.

| Check | Claimed outcome | Claimed figure | Head | Source |
|-------|-----------------|----------------|------|--------|
| quality-checks7 / Python 3.13 static (local equivalent) | pass | Black 478 unchanged; Ruff 0; Pyright 0 errors | 2b84df60261e057cc1908cc1b19626918dc9cf02 | `final-qc-python-static.2026-12-06T01-52.md` on the code tree of `cfa66ea`; `cfa66ea..2b84df6` changes feature-folder files only; pending integration CI |
| quality-checks7 / Code Quality & Tests (3.13) (local equivalent) | pass | pytest 4041 passed | 2b84df60261e057cc1908cc1b19626918dc9cf02 | `final-qc-pytest.2026-12-06T01-52.md`; pending integration CI |
| Enforce Python coverage thresholds (step, local equivalent) | pass | 99.75% line, 98.92% branch against 85% / 75% | 2b84df60261e057cc1908cc1b19626918dc9cf02 | `final-qc-pytest.2026-12-06T01-52.md`; reviewer re-read of `artifacts/python/coverage.json`; pending integration CI |
| desktop / TypeScript toolchain (local equivalent) | pass | Prettier, ESLint, tsc, dependency-cruiser clean; Jest 1039 passed; 100% / 100%; renderer build exit 0 | 2b84df60261e057cc1908cc1b19626918dc9cf02 | `final-qc-typescript-static.2026-12-06T01-52.md`, `final-qc-jest.2026-12-06T01-52.md`; pending integration CI |
| Privacy scan (local equivalent) | pass | range mode to `HEAD` and tree mode PRV001-PRV012 all 0 | 2b84df60261e057cc1908cc1b19626918dc9cf02 | `invariants-privacy.2026-12-06T01-57.md`; reviewer range and tree runs; owner-pattern leg (S-25) pending integration CI |
| Desktop packaging smoke | fail | not run (`--collect-data quicken_helper.grocery` in the frozen sidecar; no local run) | 2b84df60261e057cc1908cc1b19626918dc9cf02 | `test_sidecar_packaging_data.py` checks the script text only. Recorded as `fail` because no passing evidence exists; it is pending integration CI, not a failed run |
| Postgres integration (Linux) | fail | not run (grocery migrations and the new delete statements; no local equivalent, no CI run) | 2b84df60261e057cc1908cc1b19626918dc9cf02 | Diff of `tests/storage/test_storage_postgres_integration.py`. Recorded as `fail` because no passing evidence exists; it is pending integration CI, not a failed run |

The reviewed head from `git log -1 --format=%H` is `2b84df60261e057cc1908cc1b19626918dc9cf02`.

---

## Evidence Location Compliance

- All evidence files on the branch are under `.dev/active/0070-probe-view-grocery-baseline/evidence/<kind>/` (`baseline`, `remediation-baseline`, `qa-gates`, `other`). No path in the branch diff is under `artifacts/baselines/`, `artifacts/qa/`, `artifacts/evidence/`, or `artifacts/coverage/` (reviewer scan of `git diff --name-status`: no `artifacts/` path).
- `validate_evidence_locations.py` is not present in this repository; the manual diff scan replaces it. Verdict: PASS.

## Documentation Surface Check

`docs/documentation-estate/docs-profile.json` is absent on the branch head; the check is not applicable and produces no finding.

## Vendored Push-Down Exemptions

No `vendored-coverage-exemptions.json` beside either coverage output. `.push-down-manifest.json` is not in the branch diff. `jest.config.cjs` adds per-file threshold entries only (26 added lines against the integration tip, 0 removed; the entries of #68 are kept), and no `omit`, `exclude`, or `coveragePathIgnorePatterns` entry was added. Verdict: PASS.

## Agent-Memory Content Review

| File | Change | Tone | Personal data | Secrets | Status |
|------|--------|------|---------------|---------|--------|
| `.claude/agent-memory/atomic-executor/MEMORY.md` | four index lines | neutral | none | none | ✅ PASS |
| `.claude/agent-memory/atomic-executor/project_app_request_order_tests.md` | new note on App-level request-order tests | neutral, factual | none | none | ✅ PASS |
| `.claude/agent-memory/atomic-executor/project_integration_sync_merge_pins.md` | new note on pins that merge cleanly to a wrong value | neutral, factual | none | none | ✅ PASS |
| `.claude/agent-memory/atomic-executor/project_grocery_wiring_test_pitfalls.md`, `project_test_purity_hook_urllib.md` | reviewed in the first audit; unchanged since | neutral, factual | none | none | ✅ PASS |
| `.claude/agent-memory/atomic-planner/feedback_plan_design_traps.md` | one added entry on integration-sync merge plans | neutral, factual | none | none | ✅ PASS |
| `.claude/agent-memory/feature-review/MEMORY.md`, `project_all_in_one_epic_review_checks.md` | union of both merge sides (the #68 and #70 review notes) | neutral, factual | none | none | ✅ PASS |

## Other Workflow Rules

- CI-dependent items (the owner-pattern leg of the `Privacy scan` job, `Desktop packaging smoke` for the grocery data file, the Postgres apply of the grocery migrations and delete statements) are non-blocking pending-integration-CI items under `child_ci: integration_only` and fast mode. One acceptance criterion (S-25) stays unchecked for the `Privacy scan` job.
- Design-mode item DM-1: exactly one upstream file is in the branch diff, `quicken_helper/categorization/exclusion.py`; no file under `quicken_helper/orders/`, `quicken_helper/splits/`, `quicken_helper/categories/`, or `quicken_helper/credentials/` is changed.
- Commit trailers: none of the 33 commits of `337f4eb..HEAD` holds a `Claude-Session` line (reviewer search of the commit messages); the range-mode privacy scan reports PRV006 = 0. The commits of both cycles end with a `Co-Authored-By` line that names the model, which follows the owner rule.
- Owner directives: the delegation carries OD-29 (`accept_nonblocking_deviation`). It is honored: the trailer deviation in the earlier commit history is recorded as accepted and is not a finding. Decision line: `OWNER-DIRECTIVE-DECISION: OD-29 | accept_nonblocking_deviation | honored | 2026-12-06T02:03:26Z | The commit-trailer deviation in the earlier commit history is already recorded as non-blocking in the prior reviews; this review records it as an accepted deviation and not as a finding, and still checks the commits made after the directive against the rule.`
- Tier classification: `quality-tiers.yml` is absent; not applicable.
- File-size baseline: unchanged.

---

## 8. Gaps and Exceptions

### Identified Gaps

- Blocking: none.
- Non-blocking notes are listed in `code-review.2026-12-06T02-10.md` (four Minor, five Info, one file-size Warning).
- Pending integration CI (non-blocking): `Privacy scan` with owner patterns (S-25), `Desktop packaging smoke`, `Postgres integration (Linux)`.

### Approved Exceptions

- OD-29: the commit-trailer deviation in the earlier commit history is accepted by the owner. No commit of the reviewed range carries it.

### Removed/Skipped Tests

- None removed or skipped. Two tests that asserted the defective behavior were replaced by tests of the corrected behavior, as the cycle 1 plan states: `test_fresh_earlier_month_is_used_without_request` by `test_fresh_earlier_month_without_marker_is_requested`, and `test_eligibility_is_none_without_a_loaded_transaction` by `test_eligibility_is_built_from_the_stored_result_without_a_loaded_transaction`.

---

## 9. Summary of Changes

The branch adds the QDX Probe view with `probe.run`, the grocery analysis package with its storage, five `grocery.*` sidecar methods with contracts, five further grocery settings, and the Grocery Report view for epic #62 child 8, with the fixes of the four first-review findings and the merged registrations of children #65 and #68.

---

## 10. Compliance Verdict

### Overall Status: ✅ COMPLIANT

Toolchain, coverage, file-size, suppression, dependency, evidence-location, and privacy checks pass on the merged head. The four first-review findings are closed. No blocking finding remains; the open items are non-blocking notes and three checks pending integration CI.

---

### Policy-by-Policy Summary

#### General Code Change Policy (Section 2)
- ✅ Before Making Changes: objective, plans, and binding decisions recorded
- ✅ Design Principles: fixes are local and keep the upstream guard
- ✅ Module & File Structure: no file above 800 lines; one advisory Warning
- ⚠️ Naming, Docs, Comments: one stale comment and error text in `exclusion.py` (non-blocking)
- ✅ Toolchain Execution: clean final pass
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
2. Split `desktop/shared/protocol/v1-methods.ts` (795 lines) before the next change that adds a method to it.
3. Consider the non-blocking notes of the code review in a later change.

---

## Appendix A: Test Inventory

- Python tests added: `tests/grocery/` (support modules and test modules, including `test_grocery_analysis_reconcile.py`, `test_grocery_analysis_rejudge.py`, and `test_grocery_wiring_judgment.py` from cycle 1), `tests/sidecar/` (`grocery_handler_support.py`, `test_sidecar_handlers_grocery.py`, `test_sidecar_handlers_probe.py`, `test_sidecar_payloads_grocery.py`, `test_sidecar_probe_parity.py`, `test_sidecar_packaging_data.py`).
- Python tests modified: `tests/categorization/test_exclusion.py`, `tests/sidecar/sidecar_harness.py`, `test_sidecar_context.py`, `test_sidecar_contract.py`, `test_sidecar_main.py`, `test_sidecar_settings_handlers.py`, `tests/settings/test_settings_model.py`, `test_settings_validation.py`, `tests/storage/test_storage_catalog.py`, `test_storage_postgres_integration.py`, `test_storage_selection.py`.
- TypeScript tests added: `tests/desktop/renderer/probe/` (4 test files and `fakeProbeApi.ts`), `tests/desktop/renderer/grocery/` (6 test files, `fakeGroceryApi.ts`, `groceryFixtures.ts`), `tests/desktop/contracts/grocery-fixtures.ts`, `tests/desktop/renderer/app.startup-busy.test.tsx`. Modified: `protocol-v1.contract.test.ts`, `app.test.tsx`, `app.status-banner.test.tsx`, `channels.test.ts`, `v1-methods.test.ts`.
- No test removed or skipped.

---

## Appendix B: Toolchain Commands Reference

**Reviewer verification commands:**
```bash
git log --oneline 337f4ebd77681bc6b1e7e9e1abd90e5378ebdb0c..HEAD
git diff --stat 337f4ebd77681bc6b1e7e9e1abd90e5378ebdb0c..HEAD
git diff --name-status 337f4ebd77681bc6b1e7e9e1abd90e5378ebdb0c..HEAD
git diff -U0 337f4eb HEAD -- <conflicted files>
git diff -U0 cfd0462 HEAD -- <conflicted files>
env -u VIRTUAL_ENV poetry run python -m scripts.privacy.check_private_data --mode range --base 337f4ebd77681bc6b1e7e9e1abd90e5378ebdb0c --head HEAD
env -u VIRTUAL_ENV poetry run python -m scripts.privacy.check_private_data --mode tree
env -u VIRTUAL_ENV poetry run python <scratch>/review-r4/cov.py
env -u VIRTUAL_ENV poetry run python <scratch>/review/probe1.py
env -u VIRTUAL_ENV poetry run python <scratch>/review/probe3.py
QUICKEN_HELPER_DATA_DIR=<scratch>/review-r4/datadir env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/grocery tests/categorization/test_exclusion.py tests/sidecar/test_sidecar_context.py tests/sidecar/test_sidecar_contract.py tests/sidecar/test_sidecar_main.py tests/sidecar/test_sidecar_handlers_grocery.py tests/storage/test_storage_catalog.py -q
sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest tests/desktop/renderer/app.startup-busy.test.tsx tests/desktop/renderer/app.test.tsx tests/desktop/renderer/grocery tests/desktop/shared tests/desktop/contracts
date -u +%Y-%m-%dT%H-%M
```

---

**Audit Completed By:** feature-review agent  
**Audit Date:** 2026-12-06  
**Policy Version:** Current (as of audit date)
