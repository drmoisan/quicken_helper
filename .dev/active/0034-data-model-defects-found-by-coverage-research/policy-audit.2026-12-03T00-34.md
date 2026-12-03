# Policy Compliance Audit: Data Model Defects Found by Coverage Research (Issue #34)

---

**Audit Date:** 2026-12-03  
**Code Under Test:** merge base `3d3db3fe44ab4528d6b00013d88723149f6d2a79` of the base branch `origin/main` and reviewed head `ee143fa5dec65b31f23939a01ccc68c74746ec85` (branch `bug/data-model-defects-34`, pull request #35); the diff between them lists the changed files  
**Review Type:** First review

**Coverage Metrics by Language:**

| Language | Files Changed | Tests | Test Result | Baseline Coverage | Post-Change Coverage | New Code Coverage |
|----------|--------------|-------|-------------|-------------------|---------------------|-------------------|
| Python (`.py`) | 24 files (8 production modified, 1 production deleted; 2 test files added, 13 test files modified) | 857 tests (832 at the `Phase 0 baseline`) | ✅ 857 pass, 0 fail | 91.89% lines, 87.67% branches | 94.24% lines (4005/4250), 91.19% branches (1200/1316) PASS: all eight modified production files at or above 85% line and 75% branch (lowest: `qif_file_parser_emitter.py` 98.14% / 91.07%); 192 added production lines checked, 0 uncovered; no surviving line or branch lost coverage against the `Phase 0 baseline` | 100% lines (192/192 added production lines covered; `coverage-per-file.2026-12-03T00-19.md` `--changed-lines`) |
| Markdown (feature folder, `.dev/potential/`) | 59 files | N/A | N/A (documentation) | N/A | N/A | N/A |

### Coverage Evidence Checklist

- TypeScript baseline coverage artifact: N/A - out of scope (no TypeScript file in the branch diff)
- TypeScript post-change coverage artifact: N/A - out of scope (no TypeScript file in the branch diff)
- PowerShell baseline coverage artifact: N/A - out of scope (no PowerShell file in the branch diff)
- PowerShell post-change coverage artifact: N/A - out of scope (no PowerShell file in the branch diff)
- Python baseline coverage artifact: `.dev/active/0034-data-model-defects-found-by-coverage-research/evidence/baseline/pytest-coverage-baseline.2026-12-02T23-45.md`
- Python post-change coverage artifact: `.dev/active/0034-data-model-defects-found-by-coverage-research/evidence/qa-gates/final-qc-pytest.2026-12-03T00-18.md` (full suite with coverage; reviewer cross-read of `artifacts/python/coverage.json`, totals 4005/4250 lines and 1200/1316 branches, and of the per-file summaries of the eight modified production files)
- Per-language comparison summary: `.dev/active/0034-data-model-defects-found-by-coverage-research/evidence/qa-gates/coverage-per-file.2026-12-03T00-19.md` and `.json`, and section 1.2.1 below

Baseline coverage is read from the plan's `Phase 0 baseline` artifact, one run of the language's gate.

**CI-proven checks:** Format, lint, and type-check results are read from the final-QA artifacts and CI run 47003504499 at the reviewed head and are not re-run during the review. Each CI check the review relies on is recorded in `## CI Cross-check`.

---

## Executive Summary

The branch corrects the data-model defects confirmed by the issue #34 research: F1 (shared split sentinel), F2 and N3 (`QTransaction.to_dict` flat record, `QAccount.to_dict`), F3 (parser security mapping), F4 (unused `emit_qif_transactions`), F5 (hash-seed join order), F6 (`from_dict` error message), F7 (dead `dict[K, V]` branch), F8 (repeated filter call), N1 (cleared-status line), N2 (`is_valid` for split transactions), D1 (delete `gui_viewers/utils.py`), D2 (remove the guarded import and pragma in `category_popout.py`), and F11 (test-only DPI stub). It modifies eight production files, deletes one, adds two test files, modifies thirteen test files, and adds the feature records and a potential entry for the account-block round trip (`git diff --name-status 3d3db3f..ee143fa`, reviewer run).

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

Toolchain results: the final QA loop records Black (153 files unchanged), Ruff (all checks passed), and Pyright (0 errors) in one pass, and the full pytest suite with 857 passed. Repository-wide coverage is 94.24% line and 91.19% branch (Phase 0: 91.89% and 87.67%). CI run 47003504499 at the reviewed head passes all five checks; the reviewer confirmed this with `gh api .../actions/runs/47003504499` (`head_sha` equal to the reviewed head, conclusion `success`) and `gh pr view 35 --json headRefOid,statusCheckRollup`, and read the log lines `857 passed in 7.53s`, `Line coverage 94.24% (threshold 85% from CLAUDE.md)`, and `Branch coverage 91.19% (threshold 75% from CLAUDE.md)` from the run log.

No blocking finding. Non-blocking items are listed in section 8.

**Temporary artifacts cleanup:**
- ✅ No temporary or one-time script was added to the repository; the coverage, probe, scope, and task-check helpers lived in the session scratch directory (`SCRATCH/issue-34-*.py`, `SCRATCH/issue-34-*.sh`).
- ✅ No ongoing tooling script was added.
- Scripts created during development: scratch-only; none in the branch diff.

---

## Rejected Scope Narrowing

None. The delegation prompt names items to check in particular (the `to_dict` contract, splits, `is_valid`, the parser, `core_util`, the Convert, Merge, and popout flows, unit-test policy, and file sizes), but it does not narrow the audit. The audit covers the full branch diff against `origin/main` (83 paths: 24 Python files and 59 Markdown or JSON record files).

---

## 1. General Unit Test Policy Compliance

### 1.1 Core Principles

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Independence** - Tests run in any order | ✅ PASS | Module-attribute replacements in the added lines go through `monkeypatch.setattr` (`helpers.mod` in `test_helpers.py`, `detect_system_font_scale` in `test_app.py`). New tests construct their own transactions; no module-level mutable state is shared. The suite passed under `-n auto` locally (857) and in CI (857). |
| **Isolation** - Each test targets single behavior | ✅ PASS | One defect behavior per test; the cleared-status, validity, cleared-form, and `QAccount` matrices use `pytest.mark.parametrize`. |
| **Fast Execution** - Tests complete quickly | ✅ PASS | Full suite 857 tests: `857 passed in 7.53s` in CI; final-QA duration 10 s. |
| **Determinism** - Consistent results | ✅ PASS | Fixed in-memory inputs; no clock, randomness, or host state. F5 is fixed so the joined order no longer depends on `PYTHONHASHSEED`, and the new test asserts first-seen order. F11 removes the host DPI dependence of `test_app_init_builds_tabs` by replacing `detect_system_font_scale` through `monkeypatch`. |
| **Readability & Maintainability** - Clear structure | ✅ PASS | Module docstrings state each file's scope and isolation; every added test and stub has a docstring; `# Arrange`, `# Act`, `# Assert` sections. |

### 1.2 Coverage and Scenarios

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Baseline Coverage Documented** | ✅ PASS | **Baseline:** 91.89% lines, 87.67% branches, with per-file figures<br>**Command:** `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov=quicken_helper --cov-branch --cov-report=term-missing`<br>**Artifact:** `evidence/baseline/pytest-coverage-baseline.2026-12-02T23-45.md`<br>**Timestamp:** 2026-12-02 23:45 |
| **No Coverage Regression** | ✅ PASS | **Post-change coverage:** 94.24% lines (4005/4250), 91.19% branches (1200/1316)<br>**Change:** +2.35% lines, +3.52% branches against the `Phase 0 baseline`<br>**Status:** `coverage-per-file.2026-12-03T00-19.md` `--compare phase0` reports `FAIL count: 0`; each percentage decrease is a deletion of covered code (`match_excel.py` F4, `category_popout.py` D2) or the expected F11 drop in the unchanged `scaling.py`. `--changed-lines` checked 192 added lines with 0 uncovered. |
| **Changed Files Meet Thresholds** | ✅ PASS | **Post-change coverage:** per modified production file (reviewer read of `artifacts/python/coverage.json`): `match_excel.py` 155/157 lines, 54/56 branches; `excel_transaction.py` 90/90, 38/38; `q_account.py` 45/45, 12/12; `q_transaction.py` 115/115, 56/56; `qif_file_parser_emitter.py` 264/269, 102/112; `category_popout.py` 43/43, 13/14; `helpers.py` 172/172, 78/78; `core_util.py` 137/139, 68/70.<br>**Thresholds:** 85% line, 75% branch (root `CLAUDE.md` `## Coverage Thresholds`, governing under the threshold precedence)<br>**Status:** every modified file meets both thresholds; no production file is added. |
| **New Code Coverage ≥90%** | ✅ PASS | 192 added production lines, 0 uncovered (`--changed-lines`). |
| **Comprehensive Coverage** | ✅ PASS | A regression test exists for every corrected defect: F1, N1, N2 (`test_qif_transaction_regressions.py`); F2, N3 (`test_qif_transaction_to_dict.py`, `test_qif_value_object_ordering.py`, updated `test_qif_transaction_ordering.py`); F3 (`test_qif_file_parser_emitter_transactions.py`); F4, F1 merge flow (`test_match_excel_workflows.py`); F5 (`test_excel_transaction.py`); F6 (`test_core_util_convert_value.py`); F8 (`test_helpers.py`). |
| **Positive Flows** - Valid inputs | ✅ PASS | `test_to_dict_returns_flat_record_for_named_account`, `test_legacy_write_prints_flat_record`, `test_investment_security_survives_emit_and_reparse`, `test_qaccount_to_dict_serializes_fields`. |
| **Negative Flows** - Invalid inputs | ✅ PASS | `test_is_valid_accepts_blank_category_with_splits` negative rows (no splits, missing date, zero amount); `test_from_dict_rejects_non_mapping_source`; `test_parse_malformed_security_value_raises`. |
| **Edge Cases** - Boundary conditions | ✅ PASS | Cleared statuses `NOT_CLEARED` and `UNKNOWN` (no `C` line, no `cleared` key); security without name (`test_to_dict_security_without_name_omits_security_key`); duplicate payee values (`Zeta`, `Alpha`, `Mid`, `Alpha`); later non-string key (`test_from_dict_names_first_non_string_key`). |
| **Error Handling** - Error paths | ✅ PASS | `ValueError` with `match="Error constructing ISecurity"`; `TypeError` naming `list` and the key `7`. |
| **Concurrency** - If applicable | N/A | The changed modules have no concurrent code path. |
| **State Transitions** - If applicable | ✅ PASS | `apply_excel_splits` with a no-split Excel match leaves the bank category and an empty split list (`test_apply_excel_splits_keeps_category_for_excel_without_splits`). |

### 1.2.1 Per-Language Coverage Comparison

- Python (`.py`): Baseline: 91.89% lines / 87.67% branches (from the `Phase 0 baseline` artifact) -> Post-change: 94.24% lines / 91.19% branches. Change: +2.35% lines / +3.52% branches. New/changed-code coverage: 100% lines (192/192 added production lines covered). Modified files: eight modified production files, each at or above 85% line and 75% branch; no surviving line or branch lost coverage (`--compare phase0` FAIL count 0). Governing thresholds: 85% line and 75% branch (root `CLAUDE.md` `## Coverage Thresholds` at the reviewed head). Disposition: PASS. Evidence: `evidence/baseline/pytest-coverage-baseline.2026-12-02T23-45.md`, `evidence/qa-gates/final-qc-pytest.2026-12-03T00-18.md`, `evidence/qa-gates/coverage-per-file.2026-12-03T00-19.md`, CI run 47003504499 step `Enforce Python coverage thresholds`.
- TypeScript, PowerShell, C#: zero changed files on the branch; no coverage verdict required.

### 1.3 Test Structure and Diagnostics

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Clear Failure Messages** | ✅ PASS | Exact-value comparisons (`result == {...}` for the flat record, `counter.calls == ["coffee", "tea"]`, `cleared_lines == expected`); collected-violation lists compared with `[]` so the offending lines appear in the diff; `pytest.raises` with `match=`. |
| **Arrange-Act-Assert Pattern** | ✅ PASS | `# Arrange`, `# Act`, `# Assert` (or `# Act / Assert`) sections in every added test. |
| **Document Intent** | ✅ PASS | Descriptive names in `test_<unit>_<behavior>` form and a docstring on every added test. |

### 1.4 External Dependencies and Environment

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Avoid External Dependencies** | ✅ PASS | Reviewer scan of the added lines under `tests/` for `tmp_path`, `tempfile`, `NamedTemporaryFile`, `mkstemp`, `sleep`, and `random` finds no match. The writer test uses `io.StringIO` and calls `qif_writer.legacy_write` directly, so no file is opened. The parser tests parse in-memory text. |
| **Use Mocks/Stubs** | ✅ PASS | `CountingPayeeFilter` replaces `helpers.mod` at the import location used by `apply_multi_payee_filters`; `detect_system_font_scale` is replaced on the `app` module. Pure value objects run unmocked. |
| **Environment Stability** | ✅ PASS | The F11 change removes the remaining host-display dependence; local and Windows CI runs report the same 857 passes and totals. |

### 1.5 Policy Audit Requirement

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Pre-submission Review** | ✅ PASS | This document is the required policy audit for pull request #35 at the reviewed head. |

---

## 2. General Code Change Policy Compliance

### 2.1 Before Making Changes

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Clarify the objective** | ✅ PASS | `issue.md` (Work Mode `full-bug`), `spec.md` AC-1 to AC-26, research file `research/2026-12-02T23-15-data-model-defects-research.md`. |
| **Read existing change plans** | ✅ PASS | `plan.2026-12-02T18-08.md`; preflight records `evidence/other/preflight-fixes.2026-12-02T23-36.md` and `preflight-fixes.2026-12-02T23-40.md`. |
| **Document the plan** | ✅ PASS | Task checks `evidence/other/task-check.P1-T1` to `P4-T4`, phase gates P1 to P4, final-QA artifacts, scope check, and self-review. |

### 2.2 Design Principles

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Simplicity first** | ✅ PASS | Each fix is local: a typed default factory replaces the sentinel; `splits_exist()` becomes `bool(self.splits)`; `dict.fromkeys` keeps first-seen order; the filter result is stored once per query. |
| **Reusability** | ✅ PASS | Emission and serialization route through `splits_exist()`; the security fields of `to_dict` are factored into `_security_fields`; the `from_dict` message is factored into `_string_keyed_mapping_error`. |
| **Extensibility** | ✅ PASS | `to_dict` keeps its signature and documents its keys; the public removal (`emit_qif_transactions`) had no caller in the repository (reviewer Grep under `quicken_helper/` and `tests/`). |
| **Separation of concerns** | ✅ PASS | The record contract stays in the model; the writers and GUI consume it unchanged. |

### 2.3 Module & File Structure

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Cohesive modules** | ✅ PASS | No new production module; dead code removed from `core_util.py`, `match_excel.py`, and `gui_viewers/utils.py`. |
| **At or below the 800-line hard limit** | ✅ PASS | Logical line counts at the reviewed head (reviewer re-run, `len(content.splitlines())`): largest production file `qif_file_parser_emitter.py` 585, largest test file `test_qif_file_emit_fallbacks.py` 426; new test files 117 and 209. No covered file in the diff is at or above 700 lines. `config/file-size-baseline.json` is unchanged and neither listed file is in the diff. |
| **Public vs internal** | ✅ PASS | New helpers are `_`-prefixed (`_empty_splits`, `_security_fields`, `_string_keyed_mapping_error`); tests do not call them directly. |
| **No circular dependencies** | ✅ PASS | `category_popout.py` now imports `match_excel` unconditionally; `test_import_side_effects.py` passes unchanged; Pyright strict clean. |

### 2.4 Naming, Docs, and Comments

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Descriptive names** | ✅ PASS | `_empty_splits`, `_security_fields`, `_string_keyed_mapping_error`, `test_emit_qif_writes_cleared_status_value`. |
| **Docs/docstrings** | ✅ PASS | Google-style docstrings added to `is_valid`, `splits_exist`, `to_dict`, `_security_fields`, `QAccount.to_dict`, `extract_string_field_from_rows`, `run_filter`, and the new helpers. The `to_dict` docstring lists every key. |
| **Comment why, not what** | ✅ PASS | Intent comments above the new loops and comprehensions (`to_dict` optional fields, security values, `dict.fromkeys`, filter selection) and decision comments on the `is_valid` split rule, the cleared-status branch, and the `from_dict` message branch. |

### 2.5 After Making Changes - Toolchain Execution

| Requirement | Status | Evidence |
|------------|--------|----------|
| **1. Formatting** | ✅ PASS | **Command:** `env -u VIRTUAL_ENV poetry run black --check .`<br>**Result:** 153 files would be left unchanged (`final-qc-python-static.2026-12-03T00-18.md`); CI `quality-checks7 / Python 3.13 static` pass at the reviewed head |
| **2. Linting** | ✅ PASS | **Command:** `env -u VIRTUAL_ENV poetry run ruff check --no-fix`<br>**Result:** all checks passed, 0 findings |
| **3. Type checking** | ✅ PASS | **Command:** `env -u VIRTUAL_ENV poetry run pyright`<br>**Result:** 0 errors, 0 warnings |
| **4. Testing** | ✅ PASS | **Command:** `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov=quicken_helper --cov-branch --cov-report=term-missing`<br>**Result:** 857 passed, 0 failed |
| **Full toolchain loop** | ✅ PASS | First pass of the final QA loop was clean with no rewrite. No architecture-boundary or contract stage is defined for this repository; CI is green at the reviewed head. |
| **Explicit reporting** | ✅ PASS | Commands and results recorded under `evidence/baseline/`, `evidence/regression-testing/`, `evidence/qa-gates/`, and `evidence/other/`. |

### 2.6 Summarize and Document

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Summarize changes** | ✅ PASS | Commit `ee143fa` message; pull request #35. |
| **Design choices explained** | ✅ PASS | Spec `## Proposed Fix`; deviation record `evidence/other/deviation.F3-round-trip.2026-12-03T00-02.md`. |
| **Update supporting documents** | ✅ PASS | Issue #32 "known defect" docstrings updated in eight test files (reviewer Grep for `known defect` under `tests/`: 0 matches). |
| **Provide next steps** | ✅ PASS | `evidence/other/follow-ups.2026-12-03T00-22.md`; `.dev/potential/2026-12-03-qif-account-block-round-trip.md`. |

---

## 3. Language-Specific Code Change Policy Compliance

### Section 3A: Python Code Change Policy Compliance (if applicable)

#### 3A.1 Tooling & Baseline

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Formatting with Black** | ✅ PASS | **Command:** `poetry run black --check .`<br>**Result:** 153 files unchanged |
| **Linting with Ruff** | ✅ PASS | **Command:** `poetry run ruff check --no-fix`<br>**Result:** all checks passed |
| **Type checking with Pyright** | ✅ PASS | **Command:** `poetry run pyright`<br>**Result:** 0 errors (strict mode) |
| **Testing with Pytest** | ✅ PASS | **Command:** `poetry run pytest -n auto` (through the launcher)<br>**Result:** 857 passed |

#### 3A.2 Python Design & Typing

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Strong typing** | ✅ PASS | The untyped `lambda: _MISSING_SPLITS` factory is replaced by `_empty_splits() -> list[ISplit]`; the `Any` and `overload` imports of `q_transaction.py` are removed with the `_addif` helper. Reviewer scan of the added lines finds no `# noqa`, `# type: ignore`, `# pyright:`, or `# pragma: no cover`; `category_popout.py` loses its only `# pragma: no cover` (scope check token counts: no count increases). |
| **Dataclasses for value objects** | ✅ PASS | `QTransaction` and `QAccount` remain dataclasses; the per-instance factory follows the `_empty_tags` pattern of `q_file.py`. |
| **Protocols/ABCs for interfaces** | N/A | No new interface. |
| **Avoid utility classes** | ✅ PASS | No utility class added. |

#### 3A.3 Python Error Handling

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Specific exceptions** | ✅ PASS | `from_dict` now raises `TypeError` for a non-mapping source instead of an incidental `AttributeError`; the parser wraps a security construction failure in `ValueError` with the source data, chained with `from e`. |
| **Logging over print** | ✅ PASS | No print added; the parser keeps `log.exception` before re-raising. |
| **Invariants at construction** | ✅ PASS | `to_dict` keeps the `is_valid()` guard; the rule now accepts a blank category only when splits exist. |

---

## 4. Language-Specific Unit Test Policy Compliance

### Section 4A: Python Unit Test Policy Compliance (if applicable)

#### 4A.1 Framework and Scope

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Use Pytest** | ✅ PASS | Pytest with `monkeypatch` and `pytest.mark.parametrize`. |
| **Coverage expectation** | ✅ PASS | Repository-wide total from CI step `Enforce Python coverage thresholds`: `Line coverage 94.24% (threshold 85% from CLAUDE.md)`, `Branch coverage 91.19% (threshold 75% from CLAUDE.md)`, recorded in `## CI Cross-check` (pass). |

#### 4A.2 Test Style and Structure

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Focused unit tests** | ✅ PASS | One behavior per test. |
| **Mocking sparingly** | ✅ PASS | Value objects, the parser, and `legacy_write` run unmocked on in-memory data. |
| **Organization** | ✅ PASS | New files `tests/data_model/q_wrapper/test_qif_transaction_regressions.py` and `test_qif_transaction_to_dict.py` mirror `quicken_helper/data_model/q_wrapper/q_transaction.py`; other tests are added to the existing mirrored files. Each new basename matches one path under `tests/` (scope check). |

#### 4A.3 Naming and Readability

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Naming conventions** | ✅ PASS | `test_<unit>_<behavior>` form throughout. |
| **Docstrings/comments** | ✅ PASS | Module docstrings in both new files; docstrings on every added test and stub. |

#### 4A.4 Running the Toolchain

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Use Pytest** | ✅ PASS | **Command:** `poetry run pytest -n auto -m "not integration and not golden" --cov --cov-branch` (CI)<br>**Result:** 857 passed |
| **No Alternative Test Runners** | ✅ PASS | Only pytest. |

---

## 5. Test Coverage Detail

### Added and modified test modules

| Test Name | Scenario Type | Lines Covered | Status |
|-----------|--------------|---------------|--------|
| `tests/data_model/q_wrapper/test_qif_transaction_regressions.py` (new, 117) | Regression: F1 emission and identity, N1 cleared line, N2 validity matrix | `q_transaction.py` `emit_qif`, `emit_category`, `is_valid`, `splits_exist` | ✅ |
| `tests/data_model/q_wrapper/test_qif_transaction_to_dict.py` (new, 209) | Contract: flat record, splits, cleared forms, security keys, writer output | `q_transaction.py` `to_dict`, `_security_fields`; `qif_writer.legacy_write` | ✅ |
| `tests/data_model/q_wrapper/test_qif_value_object_ordering.py` | `QAccount.to_dict` defaults and full fields | `q_account.py` | ✅ |
| `tests/data_model/q_wrapper/test_qif_transaction_ordering.py`, `test_qif_transaction.py` | Updated record keys (N3) and `C*` assertion (N1) | `q_transaction.py` | ✅ |
| `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_transactions.py` | F3 parse, emit and re-parse, malformed value | `qif_file_parser_emitter.py` | ✅ |
| `tests/controllers/test_match_excel_workflows.py` | F1 merge flow; F4 removal | `match_excel.py` | ✅ |
| `tests/data_model/excel/test_excel_transaction.py` | F5 first-seen order | `excel_transaction.py` | ✅ |
| `tests/utilities/test_core_util_convert_value.py` | F6 messages | `core_util.py` | ✅ |
| `tests/gui_viewers/test_helpers.py` | F8 call count and order | `helpers.py` | ✅ |
| `tests/gui_viewers/test_app.py`, `test_category_popout.py` | F11 stub; D2 test removal | `app.py` (unchanged), `category_popout.py` | ✅ |

**Coverage:** repository-wide 4005/4250 lines and 1200/1316 branches.

**Per-file figures below the thresholds (files unchanged by this branch):** `quicken_helper/gui_viewers/scaling.py` now reads 28/124 lines and 3/34 branches (Phase 0: 36/124, 5/34). The drop is the intended F11 outcome: `test_app_init_builds_tabs` no longer reaches the real Windows DPI probe. `scaling.py` is not modified, so the modified-file threshold does not apply; it remains in the denominator. `gui_viewers/utils.py` is deleted (D1) and leaves the population.

---

## 6. Test Execution Metrics

| Metric | Value | Status |
|--------|-------|--------|
| Total Tests | 857 | ✅ |
| Tests Passed | 857 (100%) | ✅ |
| Tests Failed | 0 | ✅ |
| Execution Time | 7.53s total (CI) | ✅ Fast |
| Average Time per Test | about 9ms | ✅ Fast |
| Discovery Time | not recorded | ✅ |
| Functions/Classes Tested | every corrected defect has a regression or contract test | ✅ |
| Test File Size | 117 to 426 logical lines for the 15 changed test files | ✅ PASS (below 500; none at or above 700) |
| Code Coverage (if applicable) | 94.24% lines, 91.19% branches | ✅ |

---

## 7. Code Quality Checks

**For Python:**

| Check | Command | Result | Status |
|-------|---------|--------|--------|
| Black Formatting | `poetry run black --check .` | 153 files unchanged | ✅ |
| Ruff Linting | `poetry run ruff check --no-fix` | All checks passed | ✅ |
| Pyright Type Checking | `poetry run pyright` | 0 errors, 0 warnings | ✅ |
| Pytest Tests | `poetry run pytest -n auto` | 857 passed | ✅ |

**Notes:**
No pre-existing failure. The test-cadence tier is `CURRENT` (`evidence/baseline/test-cadence-tier.2026-12-02T23-23.md`).

---

## CI Cross-check

| Check | Claimed outcome | Claimed figure | Head | Source |
|-------|-----------------|----------------|------|--------|
| Workflow lint | pass | N/A | ee143fa5dec65b31f23939a01ccc68c74746ec85 | `gh pr view 35 --json statusCheckRollup`; `evidence/qa-gates/ci-run.2026-12-03T00-29.md`; CI run 47003504499 |
| quality-checks7 / Python 3.13 static | pass | Black 153 unchanged; Ruff 0; Pyright 0 errors | ee143fa5dec65b31f23939a01ccc68c74746ec85 | `evidence/qa-gates/final-qc-python-static.2026-12-03T00-18.md`; `gh pr view 35 --json statusCheckRollup` |
| quality-checks7 / Code Quality & Tests (3.13) | pass | 857 passed; Line coverage 94.24% (threshold 85% from CLAUDE.md); Branch coverage 91.19% (threshold 75% from CLAUDE.md) | ee143fa5dec65b31f23939a01ccc68c74746ec85 | `evidence/qa-gates/final-qc-pytest.2026-12-03T00-18.md`; `evidence/qa-gates/ci-run.2026-12-03T00-29.md`; reviewer read of the run log |
| Enforce Python coverage thresholds (step) | pass | line 94.24% >= 85%; branch 91.19% >= 75% | ee143fa5dec65b31f23939a01ccc68c74746ec85 | log lines of run 47003504499 (reviewer `gh run view --log`) |
| CI full run | pass | N/A | ee143fa5dec65b31f23939a01ccc68c74746ec85 | `gh pr view 35 --json statusCheckRollup` |
| CI Required Gate | pass | N/A | ee143fa5dec65b31f23939a01ccc68c74746ec85 | `gh pr view 35 --json statusCheckRollup` |

The PR head reported by `gh pr view 35 --json headRefOid` is `ee143fa5dec65b31f23939a01ccc68c74746ec85`, equal to `git rev-parse HEAD` of the reviewed branch, and `gh api .../actions/runs/47003504499` reports the same `head_sha`.

---

## Evidence Location Compliance

- `git diff --name-only 3d3db3f..ee143fa` lists 83 paths and none under `artifacts/` (reviewer scan). All feature evidence is under `.dev/active/0034-data-model-defects-found-by-coverage-research/evidence/<kind>/`.
- The plan's per-file coverage JSON target `evidence/coverage/` (spec AC-23) is not a canonical evidence kind; the executor wrote it to `evidence/qa-gates/` and recorded `EVIDENCE_LOCATION_OVERRIDE_REJECTED: FEATURE/evidence/coverage/ replaced with FEATURE/evidence/qa-gates/` in `coverage-per-file.2026-12-03T00-19.md`. This is the required handling.
- `validate_evidence_locations.py --root .` could not run: the repository has no `scripts/` directory. The manual diff scan replaces it. Verdict: PASS.

## Documentation Surface Check

`docs/documentation-estate/docs-profile.json` is absent on the branch head; the check is not applicable and produces no finding.

## Vendored Push-Down Exemptions

No `vendored-coverage-exemptions.json` beside the coverage output (`artifacts/python/` holds `coverage.json` and `lcov.info`). `pyproject.toml` and `.push-down-manifest.json` are not in the branch diff; no `omit` or `exclude` entry is added. The only coverage-population change is the deletion of `quicken_helper/gui_viewers/utils.py`, a removal of unused production code (D1; reviewer Grep for `gui_viewers.utils`, `from .utils`, and `from . import utils` under `quicken_helper/` and `tests/`: 0 matches), not an exclusion. Verdict: PASS.

## Other Workflow Rules

- `modified-workflow-needs-green-run`: not triggered; no workflow file is in the branch diff.
- Tier classification: `quality-tiers.yml` is absent; not applicable.
- Standing instructions: `CLAUDE.md` and `AGENTS.md` are not in the branch diff.

---

## 8. Gaps and Exceptions

### Identified Gaps

- None blocking.
- Non-blocking (records): AC-9 was reworded in `spec.md` and checked. The original criterion's own clause directed the executor to record a deviation and leave AC-9 unchecked when the round trip fails for a reason outside F3. The deviation record, the narrowed regression test, and the tracked potential entry follow that clause. Rewording the criterion text is not described by the clause, and the acceptance-criteria tracking protocol preserves criterion text. The substance is acceptable; the records should be reconciled (see feature audit, AC-9).
- Non-blocking: the working tree holds uncommitted records at the reviewed head: `evidence/qa-gates/ci-run.2026-12-03T00-29.md` and the AC-26 check-off in `spec.md` (the committed head has 25 of 26 criteria checked). Commit them with these review records and confirm CI on the resulting head.
- Non-blocking: the legacy writers read the flat record but ignore its `tag` key and the `tag` of each split mapping, so a transaction tag is not written by the Convert or Merge save path. This is unchanged behavior and outside the spec, but it is not listed in the follow-up record (code review, Minor).
- Non-blocking: a parsed transaction with no category and no splits still fails `is_valid()`, so `to_dict()` raises and the Convert run or Merge save fails. The follow-up record lists only the zero-amount case (code review, Minor).

### Approved Exceptions

- F5 fail-before exception: `evidence/regression-testing/fail-before-exception.F5.2026-12-03T00-06.md` records the passing pre-fix run with `WhyFailingRunImpossible:` and an alternative proof (six of eight fixed hash seeds produce a non-first-seen order). The spec (AC-11) and plan allow this dossier. Accepted.
- No baseline entry, suppression, or coverage exclusion was added.

### Removed/Skipped Tests

- `test_emit_qif_transactions_dispatch`, `test_emit_qif_transactions_rejects_object_without_emitter`, and stubs `OutEmitter`, `TextEmitter`, `SilentObject` removed with the function they tested (F4, AC-10); replaced by `test_emit_qif_transactions_is_removed`.
- `test_compute_category_sets_without_excel_module` removed with the `mex is None` guard it tested (D2, AC-20).
- `test_qaccount_to_dict_raises_not_implemented` replaced by `test_qaccount_to_dict_serializes_fields` (F2, AC-7).
- No test is skipped.

---

## 9. Summary of Changes

The branch corrects thirteen confirmed defects and decisions in the data model, parser, controllers, utilities, and GUI helpers, each with a regression test that fails before its fix (or the permitted F5 dossier), removes dead code and the only production `# pragma: no cover`, and raises repository coverage from 91.89% / 87.67% to 94.24% / 91.19% without any exclusion.

---

## 10. Compliance Verdict

### Overall Status: ✅ COMPLIANT

The production changes are typed, documented, and covered at or above 85% line and 75% branch per modified file; the tests are isolated, deterministic, free of temporary files and suppressions, and placed in the mirrored package directories; no test asserts a corrected defect as expected behavior; and CI is green at the reviewed head.

---

### Policy-by-Policy Summary

#### General Code Change Policy (Section 2)
- ✅ Before Making Changes: issue, spec, research, plan, and preflight present
- ✅ Design Principles: local fixes; helpers factored
- ✅ Module & File Structure: all changed files at or below 585 lines; baseline file unchanged
- ✅ Naming, Docs, Comments: docstrings and intent comments on added code
- ✅ Toolchain Execution: clean single pass; CI green
- ✅ Summarize & Document: deviation and follow-ups recorded

#### Language-Specific Code Change Policy (Section 3)

**For Python:**
- ✅ Tooling & Baseline: Black, Ruff, Pyright clean
- ✅ Python Design & Typing: typed factory; no suppression added; one pragma removed
- ✅ Error Handling: specific exceptions with chained causes

#### General Unit Test Policy (Section 1)
- ✅ Core Principles: independent, isolated, deterministic (F5 and F11 remove two sources of nondeterminism)
- ✅ Coverage & Scenarios: 94.24% / 91.19%; every modified file above threshold; 0 uncovered added lines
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

- ✅ 857/857 tests passing (100%)
- ✅ 94.24% line coverage, 91.19% branch coverage (thresholds 85% and 75% from `CLAUDE.md`)
- ✅ Every modified production file at or above 85% line and 75% branch; 0 uncovered added lines
- ✅ File size: largest changed file 585 logical lines
- ✅ All code quality checks passing locally and in CI
- ✅ Test execution time: 7.53 seconds in CI

---

### Recommendation

**Approve**

1. Commit `evidence/qa-gates/ci-run.2026-12-03T00-29.md`, the AC-26 check-off, and these review records, and confirm CI on the resulting head.
2. Reconcile the AC-9 record: either restore the original wording and leave it unchecked with a reference to the deviation, or keep the amended wording and state in the pull request description that the criterion was amended under its deviation clause.
3. Add the tag-dropping and uncategorized-transaction observations to `.dev/potential/2026-12-03-qif-account-block-round-trip.md` or a separate potential entry.

---

## Appendix A: Test Inventory

- Added (2): `tests/data_model/q_wrapper/test_qif_transaction_regressions.py`, `tests/data_model/q_wrapper/test_qif_transaction_to_dict.py`
- Modified (13): `tests/controllers/test_io_service_errors.py`, `test_match_excel_workflows.py`; `tests/data_model/excel/test_excel_transaction.py`; `tests/data_model/q_wrapper/test_qif_file_emit_fallbacks.py`, `test_qif_transaction.py`, `test_qif_transaction_ordering.py`, `test_qif_value_object_ordering.py`; `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_edges.py`, `test_qif_file_parser_emitter_transactions.py`; `tests/gui_viewers/test_app.py`, `test_category_popout.py`, `test_helpers.py`; `tests/utilities/test_core_util_convert_value.py`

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
gh api repos/drmoisan/quicken_helper/actions/runs/47003504499 --jq '{head_sha, conclusion, name}'
gh pr view 35 -R drmoisan/quicken_helper --json headRefOid,baseRefName,state,statusCheckRollup
gh run view 47003504499 -R drmoisan/quicken_helper --log   # test count and coverage step log lines
git diff --name-status 3d3db3fe44ab4528d6b00013d88723149f6d2a79..ee143fa
git diff -U0 3d3db3f..ee143fa -- quicken_helper tests   # added-line suppression and temp-file scan
python <scratch>/cov34.py   # totals and per-file summaries from artifacts/python/coverage.json
```

---

**Audit Completed By:** feature-review agent  
**Audit Date:** 2026-12-03  
**Policy Version:** Current (as of audit date)
