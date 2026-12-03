# Policy Compliance Audit: QIF Account Block Round Trip (Issue #36)

---

**Audit Date:** 2026-12-03  
**Code Under Test:** merge base `d0be7ed8473c065208ff5795942e2c86ed9441bf` of the base branch `origin/main` and reviewed head `9d6cfc3a92fa8878b700dfdf607995e42bdcbc68` (branch `bug/qif-account-block-round-trip-36`, pull request #37); the diff between them lists the changed files  
**Review Type:** First review

**Coverage Metrics by Language:**

| Language | Files Changed | Tests | Test Result | Baseline Coverage | Post-Change Coverage | New Code Coverage |
|----------|--------------|-------|-------------|-------------------|---------------------|-------------------|
| Python (`.py`) | 9 files (3 production modified; 2 test files added, 4 test files modified) | 889 tests (857 at the `Phase 0 baseline`) | ✅ 889 pass, 0 fail | 94.24% lines (4005/4250), 91.19% branches (1200/1316) | 94.26% lines (4025/4270), 91.33% branches (1211/1326) PASS: `qif_file_parser_emitter.py` 98.20% / 91.53%, `q_transaction.py` 100.00% / 100.00%, `qif_writer.py` 98.33% / 96.23%; no surviving line or branch lost coverage against the `Phase 0 baseline` | 100% lines (114/114 added production lines covered; `coverage-per-file.2026-12-03T01-36.md` `--changed-lines`) |
| Markdown (feature folder, `.dev/potential/`) | 42 files | N/A | N/A (documentation) | N/A | N/A | N/A |

### Coverage Evidence Checklist

- TypeScript baseline coverage artifact: N/A - out of scope (no TypeScript file in the branch diff)
- TypeScript post-change coverage artifact: N/A - out of scope (no TypeScript file in the branch diff)
- PowerShell baseline coverage artifact: N/A - out of scope (no PowerShell file in the branch diff)
- PowerShell post-change coverage artifact: N/A - out of scope (no PowerShell file in the branch diff)
- Python baseline coverage artifact: `.dev/active/0036-qif-account-block-round-trip/evidence/baseline/pytest-coverage-baseline.2026-12-03T01-12.md`
- Python post-change coverage artifact: `.dev/active/0036-qif-account-block-round-trip/evidence/qa-gates/final-qc-pytest.2026-12-03T01-35.md` (full suite with coverage; reviewer cross-read of `artifacts/python/coverage.json`, totals 4025/4270 lines and 1211/1326 branches, and of the per-file summaries of the three modified production files)
- Per-language comparison summary: `.dev/active/0036-qif-account-block-round-trip/evidence/qa-gates/coverage-per-file.2026-12-03T01-36.md` and section 1.2.1 below

Baseline coverage is read from the plan's `Phase 0 baseline` artifact, one run of the language's gate.

**CI-proven checks:** Format, lint, and type-check results are read from the final-QA artifacts and CI run 47013836003 at the reviewed head and are not re-run during the review. Each CI check the review relies on is recorded in `## CI Cross-check`.

---

## Executive Summary

The branch fixes the account-block classification defect in `QifFileParserEmitter._is_account_list` (structural scan to the first `^` and a transaction-type header test), normalizes dates and writes tags in `legacy_write`, and reduces `QTransaction.is_valid` to the date-only rule. It modifies three production files, adds two test files, modifies four test files, and adds the feature records and the promoted potential entry (`git diff --name-status d0be7ed..9d6cfc3`, reviewer run).

**Policy documents evaluated:**
- ✅ `.claude/rules/general-code-change.md`
- ✅ `.claude/rules/general-unit-test.md`
- ✅ `.claude/rules/quality-tiers.md` (not adopted: `quality-tiers.yml` is absent; tier classification not applicable)
- ✅ `.claude/rules/self-explanatory-code-commenting.md`
- ✅ `.claude/rules/tonality.md`

**Language-specific policies evaluated:**
- ✅ `.claude/rules/python.md` + `.claude/rules/python-suppressions.md`
- N/A `.claude/rules/powershell.md` (no PowerShell file in the branch diff)
- N/A Bash: shfmt + shellcheck + bats (no `.sh` or `.bats` file in the branch diff)

Toolchain results: the final QA loop records Black (155 files unchanged), Ruff (all checks passed), and Pyright (0 errors) in one pass, and the full pytest suite with 889 passed. Repository-wide coverage is 94.26% line and 91.33% branch (Phase 0: 94.24% and 91.19%). CI run 47013836003 at the reviewed head passes all five checks; the reviewer confirmed this with `gh api .../actions/runs/47013836003` (`head_sha` equal to the reviewed head, conclusion `success`) and `gh pr view 37 --json headRefOid,statusCheckRollup`, and read the log lines `889 passed in 10.75s`, `Line coverage 94.26% (threshold 85% from CLAUDE.md)`, and `Branch coverage 91.33% (threshold 75% from CLAUDE.md)` from the run log.

No blocking finding. Non-blocking items are listed in section 8 and in `code-review.2026-12-03T01-47.md`.

**Temporary artifacts cleanup:**
- ✅ No temporary or one-time script was added to the repository; the coverage, scope, and static helpers lived in the session scratch directory (`SCRATCH/issue-36-*.py`, `SCRATCH/issue-36-*.sh`). The reviewer's two read-only probe scripts also live in the scratch directory.
- ✅ No ongoing tooling script was added.
- Scripts created during development: scratch-only; none in the branch diff.

---

## Rejected Scope Narrowing

None. The delegation prompt lists items to check in particular (the structural `_is_account_list`, the relaxed `is_valid` and the `to_dict` consumers, the date and tag forms in `legacy_write`, intentional test updates, unit-test policy, suppressions, test locations, file sizes, and the labeling of Quicken statements), but it does not narrow the audit. The audit covers the full branch diff against `origin/main` (51 paths: 9 Python files and 42 Markdown record files).

---

## 1. General Unit Test Policy Compliance

### 1.1 Core Principles

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Independence** - Tests run in any order | ✅ PASS | Every added test builds its own parser, transactions, and `io.StringIO`; no module-level mutable state and no `monkeypatch` is needed. The suite passed under `-n auto` locally (889) and in CI (889). |
| **Isolation** - Each test targets single behavior | ✅ PASS | One behavior per test; the classification, date, and tag matrices use `pytest.mark.parametrize` with readable ids (`n-t-d`, `one-record-cat-offset-4`, `iso-text`, `split-tag`). |
| **Fast Execution** - Tests complete quickly | ✅ PASS | Full suite 889 tests: `889 passed in 10.75s` in CI; final-QA duration 8 s. |
| **Determinism** - Consistent results | ✅ PASS | Fixed in-memory text and fixed `date` values; no clock read, randomness, or host state. Strings are built with `\n` and never read from files, so the Linux static job and the Windows test job see the same input. |
| **Readability & Maintainability** - Clear structure | ✅ PASS | Module docstrings state scope and isolation ("no file is read or written"); every added test has a docstring; `# Arrange`, `# Act`, `# Assert` sections. |

### 1.2 Coverage and Scenarios

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Baseline Coverage Documented** | ✅ PASS | **Baseline:** 94.24% lines, 91.19% branches, with per-file figures for the three files<br>**Command:** `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov=quicken_helper --cov-branch --cov-report=term-missing`<br>**Artifact:** `evidence/baseline/pytest-coverage-baseline.2026-12-03T01-12.md`<br>**Timestamp:** 2026-12-03 01:12 |
| **No Coverage Regression** | ✅ PASS | **Post-change coverage:** 94.26% lines (4025/4270), 91.33% branches (1211/1326)<br>**Change:** +0.02% lines, +0.14% branches against the `Phase 0 baseline`<br>**Status:** `coverage-per-file.2026-12-03T01-36.md` `--compare phase0` reports `FAIL count: 0`; the `REMOVED` entries are lines inside replaced hunks. `--changed-lines` checked 114 added lines with 0 uncovered. |
| **Changed Files Meet Thresholds** | ✅ PASS | **Post-change coverage:** per modified production file (reviewer read of `artifacts/python/coverage.json`): `qif_file_parser_emitter.py` 273/278 lines, 108/118 branches (missing lines 486, 490, 492, 496, 537, all outside the changed hunks); `q_transaction.py` 115/115, 56/56; `qif_writer.py` 235/239, 102/106 (missing lines 142, 183, 186, 188, outside the changed hunks).<br>**Thresholds:** 85% line, 75% branch (root `CLAUDE.md` `## Coverage Thresholds`, governing under the threshold precedence)<br>**Status:** every modified file meets both thresholds; no production file is added. |
| **New Code Coverage ≥90%** | ✅ PASS | 100% lines (114/114 added production lines covered; `--changed-lines`). |
| **Comprehensive Coverage** | ✅ PASS | `_is_transaction_type_header` and every exit of `_is_account_list` (`^` followed by a transaction header, `^` followed by another line, `^` at end of input, `!` before `^`, end of input before `^`) are exercised by `test_qif_file_parser_emitter_account_blocks.py`; `_qif_date_text` (parsed and unparseable) and `_category_tag_text` (tag with and without category, category only, neither) by `test_qif_writer_dates_tags.py` and the existing writer tests; `is_valid` and `to_dict` by the updated matrices and `test_to_dict_accepts_uncategorized_zero_amount`. |
| **Positive Flows** - Valid inputs | ✅ PASS | `test_bank_round_trip_through_account_block`, `test_emit_transactions_two_accounts_reparse`, `test_investment_security_survives_emit_and_reparse`, `test_parse_full_file_with_account_list_and_register`, `test_legacy_write_writes_tags`, `test_legacy_write_merge_shaped_excel_split`. |
| **Negative Flows** - Invalid inputs | ✅ PASS | `test_account_list_stays_account` controls (unterminated record before a header, end of input before `^`, non-transaction header after `^`); `test_legacy_write_normalizes_date[unparseable-control]`; `test_to_dict_rejects_invalid_transaction` (sentinel date). |
| **Edge Cases** - Boundary conditions | ✅ PASS | `N` only; lower-case `!type:bank`; `CCard`, `Invst`, `Oth A`; one-record list at end of input; `!Type:Cat` at offsets 4 and 5; two-digit-year `01/02'25`; `date` object; `L/Trip` with no category. |
| **Error Handling** - Error paths | ✅ PASS | `ValueError` from `to_dict` with `match="Must have a date"`; unparseable date text written unchanged. |
| **Concurrency** - If applicable | N/A | The changed modules have no concurrent code path. |
| **State Transitions** - If applicable | N/A | The changed functions are stateless transformations. |

### 1.2.1 Per-Language Coverage Comparison

- Python (`.py`): Baseline: 94.24% lines / 91.19% branches (from the `Phase 0 baseline` artifact) -> Post-change: 94.26% lines / 91.33% branches. Change: +0.02% lines / +0.14% branches. New/changed-code coverage: 100% lines (114/114 added production lines covered). Modified files: three modified production files, each at or above 85% line and 75% branch; no surviving line or branch lost coverage (`--compare phase0` FAIL count 0). Governing thresholds: 85% line and 75% branch (root `CLAUDE.md` `## Coverage Thresholds` at the reviewed head). Disposition: PASS. Evidence: `evidence/baseline/pytest-coverage-baseline.2026-12-03T01-12.md`, `evidence/qa-gates/final-qc-pytest.2026-12-03T01-35.md`, `evidence/qa-gates/coverage-per-file.2026-12-03T01-36.md`, CI run 47013836003 step `Enforce Python coverage thresholds`.
- TypeScript, PowerShell, C#: zero changed files on the branch; no coverage verdict required.

### 1.3 Test Structure and Diagnostics

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Clear Failure Messages** | ✅ PASS | Assertion messages name the input (`f"no account list expected for {lines!r}"`); exact-text comparison in the Merge test; exact line lists for dates. |
| **Arrange-Act-Assert Pattern** | ✅ PASS | `# Arrange`, `# Act`, `# Assert` (or `# Act / Assert`) sections in every added test. |
| **Document Intent** | ✅ PASS | Descriptive names in `test_<unit>_<behavior>` form and a docstring on every added test. One updated test name is narrower than its rows (code review, Info). |

### 1.4 External Dependencies and Environment

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Avoid External Dependencies** | ✅ PASS | Reviewer scan of the added lines under `tests/` and `quicken_helper/` for `tmp_path`, `tempfile`, `NamedTemporary`, `open(`, `noqa`, `type: ignore`, `pragma`, `omit`, and `exclude`: no match. Writer tests call `qif_writer.legacy_write` with `io.StringIO`; parser tests parse in-memory text. |
| **Use Mocks/Stubs** | ✅ PASS | No mock is needed: the parser, model, and writer are pure on in-memory data. |
| **Environment Stability** | ✅ PASS | No host dependence; local and Windows CI runs report the same 889 passes and totals. |

### 1.5 Policy Audit Requirement

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Pre-submission Review** | ✅ PASS | This document is the required policy audit for pull request #37 at the reviewed head. |

---

## 2. General Code Change Policy Compliance

### 2.1 Before Making Changes

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Clarify the objective** | ✅ PASS | `issue.md` (Work Mode `full-bug`), `spec.md` AC-1 to AC-17, research file `research/2026-12-03T00-50-qif-account-block-round-trip-research.md`. |
| **Read existing change plans** | ✅ PASS | `plan.2026-12-02T19-44.md`; preflight record `evidence/other/preflight-fixes.2026-12-03T01-08.md`. |
| **Document the plan** | ✅ PASS | Task checks `evidence/other/task-check.P1-T1` to `P3-T3`, phase gates P1 to P3, final-QA artifacts, scope check, and self-review. |

### 2.2 Design Principles

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Simplicity first** | ✅ PASS | `_is_account_list` is one linear scan with two exits; `is_valid` is one comparison; each writer concern is one small helper. |
| **Reusability** | ✅ PASS | The transaction-type test reuses `_SECTION_NORMALIZE`; the date helper reuses the existing `to_date` and `default_date`; `_category_tag_text` serves both the `L` and `S` lines. |
| **Extensibility** | ✅ PASS | Public signatures are unchanged; the helpers are private. |
| **Separation of concerns** | ✅ PASS | Classification stays in the parser, the record contract (ISO `date` in `to_dict`) stays in the model, and QIF text form stays in the writer. |

### 2.3 Module & File Structure

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Cohesive modules** | ✅ PASS | No new production module; new tests are in two new files by concern (account blocks, writer dates and tags). |
| **At or below the 800-line hard limit** | ✅ PASS | Logical line counts at the reviewed head (reviewer re-run, `len(content.splitlines())`): `qif_file_parser_emitter.py` 634, `qif_writer.py` 631, `q_transaction.py` 334; test files 130 to 412 (new: 298 and 162). No covered file in the diff is at or above 700 lines. `config/file-size-baseline.json` is unchanged and neither listed file is in the diff. |
| **Public vs internal** | ✅ PASS | New helpers are `_`-prefixed (`_is_transaction_type_header`, `_qif_date_text`, `_category_tag_text`); tests exercise them through `break_into_sections`, `parse`, and `legacy_write`. |
| **No circular dependencies** | ✅ PASS | No import is added to production code; Pyright strict clean. |

### 2.4 Naming, Docs, and Comments

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Descriptive names** | ✅ PASS | `_is_transaction_type_header`, `_qif_date_text`, `_category_tag_text`, `test_account_list_stays_account`. |
| **Docs/docstrings** | ✅ PASS | Google-style docstrings on the three helpers and on the rewritten `_is_account_list`; `is_valid` docstring and `to_dict` `Raises:` state the date-only rule. |
| **Comment why, not what** | ✅ PASS | Intent comment above the scan loop and decision comments on both exits of `_is_account_list`; decision comments in `_qif_date_text` (sentinel fallback) and `_category_tag_text` (tag decides the form). |

### 2.5 After Making Changes - Toolchain Execution

| Requirement | Status | Evidence |
|------------|--------|----------|
| **1. Formatting** | ✅ PASS | **Command:** `env -u VIRTUAL_ENV poetry run black --check .`<br>**Result:** 155 files would be left unchanged (`final-qc-python-static.2026-12-03T01-35.md`); CI `quality-checks7 / Python 3.13 static` pass at the reviewed head |
| **2. Linting** | ✅ PASS | **Command:** `env -u VIRTUAL_ENV poetry run ruff check --no-fix`<br>**Result:** all checks passed, 0 findings |
| **3. Type checking** | ✅ PASS | **Command:** `env -u VIRTUAL_ENV poetry run pyright`<br>**Result:** 0 errors, 0 warnings |
| **4. Testing** | ✅ PASS | **Command:** `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov=quicken_helper --cov-branch --cov-report=term-missing`<br>**Result:** 889 passed, 0 failed |
| **Full toolchain loop** | ✅ PASS | First pass of the final QA loop was clean with no rewrite. No architecture-boundary or contract stage is defined for this repository; CI is green at the reviewed head. |
| **Explicit reporting** | ✅ PASS | Commands and results recorded under `evidence/baseline/`, `evidence/regression-testing/`, `evidence/qa-gates/`, and `evidence/other/`. |

### 2.6 Summarize and Document

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Summarize changes** | ✅ PASS | Commit `9d6cfc3` message; pull request #37. |
| **Design choices explained** | ✅ PASS | Spec `## Proposed Fix` and `## Output Changes Visible to Users`; research file. |
| **Update supporting documents** | ✅ PASS | Docstrings of `is_valid`, `to_dict`, and the restored test updated; intentional test updates recorded in `evidence/other/intentional-test-updates.2026-12-03T01-38.md`. |
| **Provide next steps** | ✅ PASS | `evidence/other/follow-ups.2026-12-03T01-38.md` (two declined items, eight follow-ups). |

---

## 3. Language-Specific Code Change Policy Compliance

### Section 3A: Python Code Change Policy Compliance (if applicable)

#### 3A.1 Tooling & Baseline

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Formatting with Black** | ✅ PASS | **Command:** `poetry run black --check .`<br>**Result:** 155 files unchanged |
| **Linting with Ruff** | ✅ PASS | **Command:** `poetry run ruff check --no-fix`<br>**Result:** all checks passed |
| **Type checking with Pyright** | ✅ PASS | **Command:** `poetry run pyright`<br>**Result:** 0 errors (strict mode) |
| **Testing with Pytest** | ✅ PASS | **Command:** `poetry run pytest -n auto` (through the launcher)<br>**Result:** 889 passed |

#### 3A.2 Python Design & Typing

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Strong typing** | ✅ PASS | All new functions are annotated. `_qif_date_text` and `_category_tag_text` take `Any`; the docstring states why (legacy records are `dict[str, Any]`), which matches the existing `legacy_write` signature. Reviewer scan of the added lines finds no `# noqa`, `# type: ignore`, `# pyright:`, or `# pragma: no cover`; the scope check token counts show no increase in any touched file. |
| **Dataclasses for value objects** | N/A | No new value object. |
| **Protocols/ABCs for interfaces** | N/A | No new interface. |
| **Avoid utility classes** | ✅ PASS | Writer helpers are module functions. |

#### 3A.3 Python Error Handling

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Specific exceptions** | ✅ PASS | No handler added. `to_dict` keeps its `ValueError` with a message naming the date. An out-of-range numeric date string can raise `OverflowError` from the existing `to_date` through the new writer path (code review, Minor, non-blocking). |
| **Logging over print** | ✅ PASS | No print or log call added. |
| **Invariants at construction** | ✅ PASS | `to_dict` keeps the `is_valid()` guard for the sentinel date. |

---

## 4. Language-Specific Unit Test Policy Compliance

### Section 4A: Python Unit Test Policy Compliance (if applicable)

#### 4A.1 Framework and Scope

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Use Pytest** | ✅ PASS | Pytest with `pytest.mark.parametrize` and `pytest.param` ids. |
| **Coverage expectation** | ✅ PASS | Repository-wide total from CI step `Enforce Python coverage thresholds`: `Line coverage 94.26% (threshold 85% from CLAUDE.md)`, `Branch coverage 91.33% (threshold 75% from CLAUDE.md)`, recorded in `## CI Cross-check` (pass). |

#### 4A.2 Test Style and Structure

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Focused unit tests** | ✅ PASS | One behavior per test. |
| **Mocking sparingly** | ✅ PASS | No mocks; real parser, model, and writer on in-memory data. |
| **Organization** | ✅ PASS | `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_account_blocks.py` mirrors `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py`; `tests/legacy/test_qif_writer_dates_tags.py` mirrors `quicken_helper/legacy/qif_writer.py`, following the existing `test_qif_writer_*.py` split. Each new basename matches one path under `tests/` (scope check). |

#### 4A.3 Naming and Readability

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Naming conventions** | ✅ PASS | `test_<unit>_<behavior>` form throughout. |
| **Docstrings/comments** | ✅ PASS | Module docstrings in both new files; docstrings on every added test and helper; intent comments above comprehensions. |

#### 4A.4 Running the Toolchain

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Use Pytest** | ✅ PASS | **Command:** `poetry run pytest -n auto -m "not integration and not golden" --cov --cov-branch` (CI)<br>**Result:** 889 passed |
| **No Alternative Test Runners** | ✅ PASS | Only pytest. |

---

## 5. Test Coverage Detail

### Added and modified test modules

| Test Name | Scenario Type | Lines Covered | Status |
|-----------|--------------|---------------|--------|
| `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_account_blocks.py` (new, 298; 21 tests) | Regression: bank round trip, two-account emit and re-parse, classification rows, account-list controls, realistic file | `_is_account_list`, `_is_transaction_type_header`, `break_into_sections`, `parse` | ✅ |
| `tests/legacy/test_qif_writer_dates_tags.py` (new, 162; 10 tests) | Regression: date matrix, tag rows, write-then-parse, Merge-shaped `ExcelSplit` exact text | `_qif_date_text`, `_category_tag_text`, `legacy_write` | ✅ |
| `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_transactions.py` | Restored `with_account=True, with_type=True` round trip; one assertion added | `qif_file_parser_emitter.py`, `q_transaction.emit_qif` | ✅ |
| `tests/data_model/q_wrapper/test_qif_transaction_ordering.py`, `test_qif_transaction_regressions.py` | Validity matrices updated to the date-only rule; new uncategorized zero-amount `to_dict` test | `q_transaction.is_valid`, `to_dict` | ✅ |
| `tests/legacy/test_qif_to_csv_unit.py` | Date assertion `D01/02/2025` | `qif_writer.write_qif`, `legacy_write` | ✅ |

**Coverage:** repository-wide 4025/4270 lines and 1211/1326 branches; all 114 added production lines covered.

**Not covered:** none of the added lines. Remaining uncovered lines in the modified files predate the branch and lie outside its hunks.

---

## 6. Test Execution Metrics

| Metric | Value | Status |
|--------|-------|--------|
| Total Tests | 889 | ✅ |
| Tests Passed | 889 (100%) | ✅ |
| Tests Failed | 0 | ✅ |
| Execution Time | 10.75s total (CI) | ✅ Fast |
| Average Time per Test | about 12ms | ✅ Fast |
| Discovery Time | not recorded | ✅ |
| Functions/Classes Tested | every changed function has a regression or contract test | ✅ |
| Test File Size | 130 to 412 logical lines for the 6 changed test files | ✅ PASS (below 500; none at or above 700) |
| Code Coverage (if applicable) | 94.26% lines, 91.33% branches | ✅ |

---

## 7. Code Quality Checks

**For Python:**

| Check | Command | Result | Status |
|-------|---------|--------|--------|
| Black Formatting | `poetry run black --check .` | 155 files unchanged | ✅ |
| Ruff Linting | `poetry run ruff check --no-fix` | All checks passed | ✅ |
| Pyright Type Checking | `poetry run pyright` | 0 errors, 0 warnings | ✅ |
| Pytest Tests | `poetry run pytest -n auto` | 889 passed | ✅ |

**Notes:**
No pre-existing failure. The test-cadence tier is `CURRENT` (`evidence/baseline/test-cadence-tier.2026-12-03T00-56.md`).

---

## CI Cross-check

| Check | Claimed outcome | Claimed figure | Head | Source |
|-------|-----------------|----------------|------|--------|
| Workflow lint | pass | N/A | 9d6cfc3a92fa8878b700dfdf607995e42bdcbc68 | `gh pr view 37 --json statusCheckRollup`; `evidence/qa-gates/ci-run.2026-12-03T01-44.md`; CI run 47013836003 |
| quality-checks7 / Python 3.13 static | pass | Black 155 unchanged; Ruff 0; Pyright 0 errors | 9d6cfc3a92fa8878b700dfdf607995e42bdcbc68 | `evidence/qa-gates/final-qc-python-static.2026-12-03T01-35.md`; `gh pr view 37 --json statusCheckRollup` |
| quality-checks7 / Code Quality & Tests (3.13) | pass | 889 passed; Line coverage 94.26% (threshold 85% from CLAUDE.md); Branch coverage 91.33% (threshold 75% from CLAUDE.md) | 9d6cfc3a92fa8878b700dfdf607995e42bdcbc68 | `evidence/qa-gates/final-qc-pytest.2026-12-03T01-35.md`; `evidence/qa-gates/ci-run.2026-12-03T01-44.md`; reviewer read of the run log |
| Enforce Python coverage thresholds (step) | pass | line 94.26% >= 85%; branch 91.33% >= 75% | 9d6cfc3a92fa8878b700dfdf607995e42bdcbc68 | log lines of run 47013836003 (reviewer `gh run view --log`) |
| CI full run | pass | N/A | 9d6cfc3a92fa8878b700dfdf607995e42bdcbc68 | `gh pr view 37 --json statusCheckRollup` |
| CI Required Gate | pass | N/A | 9d6cfc3a92fa8878b700dfdf607995e42bdcbc68 | `gh pr view 37 --json statusCheckRollup` |

The PR head reported by `gh pr view 37 --json headRefOid` is `9d6cfc3a92fa8878b700dfdf607995e42bdcbc68`, equal to the reviewed head from `git log -1` of the branch, and `gh api .../actions/runs/47013836003` reports the same `head_sha`.

---

## Evidence Location Compliance

- `git diff --name-only d0be7ed..9d6cfc3` lists 51 paths and none under `artifacts/baselines/`, `artifacts/qa/`, `artifacts/evidence/`, or `artifacts/coverage/` (reviewer scan). All feature evidence is under `.dev/active/0036-qif-account-block-round-trip/evidence/<kind>/`.
- The CI evidence is at `evidence/qa-gates/ci-run.2026-12-03T01-44.md`, a canonical location; the AC-17 verification clause names `evidence/other/` (records observation, non-blocking).
- `validate_evidence_locations.py --root .` could not run: the repository has no `scripts/` directory. The manual diff scan replaces it. Verdict: PASS.

## Documentation Surface Check

`docs/documentation-estate/docs-profile.json` is absent on the branch head; the check is not applicable and produces no finding.

## Vendored Push-Down Exemptions

No `vendored-coverage-exemptions.json` beside the coverage output (`artifacts/python/` holds `coverage.json` and `lcov.info`). `pyproject.toml`, `poetry.lock`, and `.push-down-manifest.json` are not in the branch diff; no `omit` or `exclude` entry is added. Verdict: PASS.

## Other Workflow Rules

- `modified-workflow-needs-green-run`: not triggered; no workflow file is in the branch diff.
- Tier classification: `quality-tiers.yml` is absent; not applicable.
- Standing instructions: `CLAUDE.md` and `AGENTS.md` are not in the branch diff.
- Owner directives: the delegation carries no `Owner directives:` block; no decision is recorded.

---

## 8. Gaps and Exceptions

### Identified Gaps

- None blocking.
- Non-blocking: the working tree holds uncommitted records at the reviewed head: `evidence/qa-gates/ci-run.2026-12-03T01-44.md` and the AC-17 check-off in `spec.md` (the committed head has 16 of 17 criteria checked). `evidence/other/ac-verification.2026-12-03T01-39.md` still lists AC-17 as pending. Commit these with the review records and confirm CI on the resulting head.
- Non-blocking: `_qif_date_text` routes every date value through `to_date`, which reads digit-only text as an Excel serial (`"2"` is written `D01/02/1900`) and raises `OverflowError` for an out-of-range digit string such as `"99999999"`, so the docstring statement that unparseable text "is written unchanged so that no input is lost" does not hold for those inputs. No repository flow produces such values (`to_dict` writes ISO text; the QFX path writes `MM/DD/YYYY`). Code review, Minor.
- Non-blocking: `_is_account_list` requires the transaction header on the line directly after `^`; a blank line there keeps the account-list classification (unchanged from the base). An account block with an empty record (`!Account`, `^`, `!Type:Bank`) is now classified as a transaction block and the parse raises `ValueError` ("Malformed QIF?") where the base yielded zero transactions without error. Code review, Info.

### Approved Exceptions

- None. No baseline entry, suppression, or coverage exclusion was added.

### Removed/Skipped Tests

- None removed. Four existing tests were updated intentionally, each recorded with its behavior change and fail-before evidence in `evidence/other/intentional-test-updates.2026-12-03T01-38.md`; the reviewer diff confirms that no other assertion in those files changed and that the restored round-trip test gained one assertion.
- No test is skipped.

---

## 9. Summary of Changes

The branch makes the parser classify a single `!Account` block of any length followed by a transaction-type header as part of the transaction section, makes `legacy_write` write `MM/DD/YYYY` dates and `/<tag>` suffixes on `L` and `S` lines, and makes `QTransaction.is_valid` require only a non-sentinel date, each with regression tests that fail before the fix.

---

## 10. Compliance Verdict

### Overall Status: ✅ COMPLIANT

The production changes are typed, documented, and covered at or above 85% line and 75% branch per modified file with every added line covered; the tests are isolated, deterministic, free of temporary files and suppressions, and placed in mirrored directories; the intentional test updates follow the recorded behavior changes; and CI is green at the reviewed head.

---

### Policy-by-Policy Summary

#### General Code Change Policy (Section 2)
- ✅ Before Making Changes: issue, spec, research, plan, and preflight present
- ✅ Design Principles: local changes; existing map and converter reused
- ✅ Module & File Structure: all changed files at or below 634 lines; baseline file unchanged
- ✅ Naming, Docs, Comments: docstrings and intent comments on added code
- ✅ Toolchain Execution: clean single pass; CI green
- ✅ Summarize & Document: follow-ups and intentional test updates recorded

#### Language-Specific Code Change Policy (Section 3)

**For Python:**
- ✅ Tooling & Baseline: Black, Ruff, Pyright clean
- ✅ Python Design & Typing: no suppression added; `Any` justified in docstrings
- ✅ Error Handling: no new handler; one non-blocking edge in the date helper

#### General Unit Test Policy (Section 1)
- ✅ Core Principles: independent, isolated, deterministic
- ✅ Coverage & Scenarios: 94.26% / 91.33%; every modified file above threshold; 0 uncovered added lines
- ✅ Test Structure: AAA; exact-match assertions
- ✅ External Dependencies: no temporary files; in-memory streams only
- ✅ Policy Audit: this document

#### Language-Specific Unit Test Policy (Section 4)

**For Python:**
- ✅ Framework & Scope: pytest; thresholds met
- ✅ Test Style & Structure: one behavior per test
- ✅ Naming & Readability: descriptive names and docstrings
- ✅ Toolchain: pytest only

---

### Metrics Summary

- ✅ 889/889 tests passing (100%)
- ✅ 94.26% line coverage, 91.33% branch coverage (thresholds 85% and 75% from `CLAUDE.md`)
- ✅ Every modified production file at or above 85% line and 75% branch; 0 uncovered added lines
- ✅ File size: largest changed file 634 logical lines
- ✅ All code quality checks passing locally and in CI
- ✅ Test execution time: 10.75 seconds in CI

---

### Recommendation

**Approve**

1. Commit `evidence/qa-gates/ci-run.2026-12-03T01-44.md`, the AC-17 check-off, and these review records, and confirm CI on the resulting head.
2. Record the date-helper edge (digit-only text, `OverflowError`) and the empty-record parse behavior as follow-ups, or narrow the `_qif_date_text` docstring.

---

## Appendix A: Test Inventory

- Added (2): `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_account_blocks.py`, `tests/legacy/test_qif_writer_dates_tags.py`
- Modified (4): `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_transactions.py`, `tests/data_model/q_wrapper/test_qif_transaction_ordering.py`, `tests/data_model/q_wrapper/test_qif_transaction_regressions.py`, `tests/legacy/test_qif_to_csv_unit.py`

---

## Appendix B: Toolchain Commands Reference

**For Python:**
```bash
env -u VIRTUAL_ENV poetry run black --check .
env -u VIRTUAL_ENV poetry run ruff check --no-fix
env -u VIRTUAL_ENV poetry run pyright
sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov=quicken_helper --cov-branch --cov-report=term-missing
```

**Reviewer verification commands:**
```bash
gh api repos/drmoisan/quicken_helper/actions/runs/47013836003 --jq '{head_sha, conclusion, name}'
gh pr view 37 -R drmoisan/quicken_helper --json headRefOid,baseRefName,state,statusCheckRollup
gh run view 47013836003 -R drmoisan/quicken_helper --log   # test count and coverage step log lines
git diff --name-status d0be7ed8473c065208ff5795942e2c86ed9441bf..9d6cfc3
git diff -U0 d0be7ed..9d6cfc3 -- quicken_helper tests   # added-line suppression and temp-file scan
python <scratch>/issue-36-cov-read.py artifacts/python/coverage.json   # totals and per-file summaries
poetry run python -I <scratch>/issue-36-review-probe.py   # in-memory edge probes of the parser and writer
```

---

**Audit Completed By:** feature-review agent  
**Audit Date:** 2026-12-03  
**Policy Version:** Current (as of audit date)
