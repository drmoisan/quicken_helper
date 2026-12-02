# Policy Compliance Audit: Coverage Threshold Increase (Issue #32)

---

**Audit Date:** 2026-12-02  
**Code Under Test:** merge base `8d65ec9a726fd1412f2da543b26620bb68c017be` of the base branch `origin/main` and reviewed head `eacf2eb234d89e0f057749507d26c2401cb60278` (branch `feature/coverage-threshold-increase-32`, pull request #33); the diff between them lists the changed files  
**Review Type:** First review

**Coverage Metrics by Language:**

| Language | Files Changed | Tests | Test Result | Baseline Coverage | Post-Change Coverage | New Code Coverage |
|----------|--------------|-------|-------------|-------------------|---------------------|-------------------|
| Python (`.py`) | 28 files (0 production; 22 test files added, 6 test files extended) | 832 tests (562 at the `Phase 0 baseline`; 140 test functions added, 32 parametrize decorators) | ✅ 832 pass, 0 fail | 77.77% lines (3403/4376), 58.49% branches (792/1354) | 91.89% lines (4021/4376), 87.67% branches (1187/1354) PASS: 0 added or changed production lines (no production file added or modified); 0 of 79 measured files below their `Phase 0 baseline` figures; repository-wide totals above the governing 85% line and 75% branch thresholds |
| Markdown (`CLAUDE.md`, feature folder, `.dev/potential/`) | 57 files | N/A | N/A (documentation) | N/A | N/A | N/A |

### Coverage Evidence Checklist

- TypeScript baseline coverage artifact: N/A - out of scope (no TypeScript file in the branch diff)
- TypeScript post-change coverage artifact: N/A - out of scope (no TypeScript file in the branch diff)
- PowerShell baseline coverage artifact: N/A - out of scope (no PowerShell file in the branch diff)
- PowerShell post-change coverage artifact: N/A - out of scope (no PowerShell file in the branch diff)
- Python baseline coverage artifact: `.dev/active/0032-coverage-threshold-increase/evidence/baseline/pytest-coverage-baseline.2026-12-02T21-53.md`
- Python post-change coverage artifact: `.dev/active/0032-coverage-threshold-increase/evidence/qa-gates/final-qc-pytest.2026-12-02T22-40.md` (full suite with coverage; reviewer cross-read of `artifacts/python/coverage.json`, totals 4021/4376 lines and 1187/1354 branches)
- Per-language comparison summary: `.dev/active/0032-coverage-threshold-increase/evidence/qa-gates/coverage-comparison.2026-12-02T22-41.md` and section 1.2.1 below

Baseline coverage is read from the plan's `Phase 0 baseline` artifact, one run of the language's gate.

**CI-proven checks:** Format, lint, and type-check results are read from the final-QA artifacts and CI run 46989189868 at the reviewed head and are not re-run during the review. Each CI check the review relies on is recorded in `## CI Cross-check`.

---

## Executive Summary

The branch adds unit tests and raises the coverage thresholds in `CLAUDE.md` `## Coverage Thresholds` from 64% line and 44% branch to 85% line and 75% branch. It adds 22 test files and extends 6 existing test files under `tests/`, edits `CLAUDE.md`, moves the promoted potential entry to `.dev/potential/promoted/`, adds a potential entry for the defects found by the research, and adds the feature-folder records. No file under `quicken_helper/`, no workflow, and neither `pyproject.toml` nor `poetry.lock` is changed (`git diff --name-status 8d65ec9..eacf2eb`, reviewer run).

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

Toolchain results: the final QA loop records Black (152 files unchanged), Ruff (all checks passed), and Pyright (0 errors), exit 0, and the full pytest suite with 832 passed. Repository-wide coverage is 91.89% line and 87.67% branch, above the thresholds that govern at the head (85% and 75%) and above the spec margin targets (86% and 76%). CI run 46989189868 at the reviewed head passes all five checks; the reviewer confirmed this with `gh api .../actions/runs/46989189868` (`head_sha` equal to the reviewed head, conclusion `success`) and `gh pr view 33 --json headRefOid,statusCheckRollup`, and read the step log lines `Line coverage 91.89% (threshold 85% from CLAUDE.md)` and `Branch coverage 87.67% (threshold 75% from CLAUDE.md)` from the run log.

No blocking finding.

**Temporary artifacts cleanup:**
- ✅ No temporary or one-time script was added to the repository; the coverage, scope, and threshold helper scripts lived in the session scratch directory (`SCRATCH/issue-32-*.py`, `SCRATCH/issue-32-*.sh`).
- ✅ No ongoing tooling script was added.
- Scripts created during development: scratch-only; none in the branch diff.

---

## Rejected Scope Narrowing

None. The delegation prompt describes the scope of the change and names items to check in particular, but it does not narrow the audit. The audit covers the full branch diff against `origin/main` (85 paths: 28 Python test files and 57 Markdown files).

---

## 1. General Unit Test Policy Compliance

### 1.1 Core Principles

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Independence** - Tests run in any order | ✅ PASS | Every module-attribute replacement in the added lines goes through `monkeypatch.setattr` (33 occurrences) or `monkeypatch.setitem` (`sys.modules` in `test_gui_viewers_package.py`), so teardown restores the original. Fixtures are function-scoped. The suite passed under `-n auto` locally (832) and in CI (832). |
| **Isolation** - Each test targets single behavior | ✅ PASS | One behavior per test; boundary matrices use `pytest.mark.parametrize` (32 decorators). Each test file targets one production module, as mapped in spec `### Test File Placement`. |
| **Fast Execution** - Tests complete quickly | ✅ PASS | Full suite 832 tests: `832 passed in 8.64s` in CI; final-QA pytest duration 11 s. |
| **Determinism** - Consistent results | ✅ PASS | Fixed in-memory inputs. A reviewer scan of the added lines finds no `time.sleep`, `datetime.now`, `random.`, `socket`, or network library use (the `requests` matches are local list variables). F5 (set-join payee order) is avoided by using one distinct value only (`test_excel_transaction.py`). F11 (real Windows DPI call) is avoided by replacing `quicken_helper.gui_viewers.app` in `sys.modules` (`test_gui_viewers_package.py`). |
| **Readability & Maintainability** - Clear structure | ✅ PASS | Module docstrings state the isolation approach; every test, stub, and helper added by the branch has a docstring (reviewer AST scan of the 28 files: the only functions and classes without docstrings are on pre-existing lines of the 6 extended files, outside the added hunks). |

### 1.2 Coverage and Scenarios

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Baseline Coverage Documented** | ✅ PASS | **Baseline:** 77.77% lines (3403/4376), 58.49% branches (792/1354), with per-file figures<br>**Command:** `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov=quicken_helper --cov-branch --cov-report=term-missing`<br>**Artifact:** `evidence/baseline/pytest-coverage-baseline.2026-12-02T21-53.md`<br>**Timestamp:** 2026-12-02 21:53 |
| **No Coverage Regression** | ✅ PASS | **Post-change coverage:** 91.89% lines (4021/4376), 87.67% branches (1187/1354), final-QA run<br>**Change:** +14.12% lines, +29.18% branches against the `Phase 0 baseline`<br>**Status:** `coverage-comparison.2026-12-02T22-41.md` records `Compared 79 files; FAIL lines: 0` (no per-file line or branch drop). No production line changed, so no changed line can lose coverage. Statement and branch denominators are unchanged (4376 and 1354). |
| **Changed Files Meet Thresholds** | ✅ PASS | **Post-change coverage:** no production file is added or modified (`git diff --name-only 8d65ec9..eacf2eb -- quicken_helper/` returns no path), so the new-file and modified-file thresholds apply to no file. The 28 changed files are test files, which are outside the coverage population by configuration (`source = ["quicken_helper"]`).<br>**Thresholds:** 85% line, 75% branch (root `CLAUDE.md` `## Coverage Thresholds` at the head, governing under the threshold precedence)<br>**Status:** repository-wide totals meet both thresholds. Four unchanged production files remain below 85% line or 75% branch (section 8, non-blocking). |
| **New Code Coverage ≥90%** | ✅ PASS | No production line is added or changed, so there is no uncovered new production line; the repository-wide totals (91.89% line, 87.67% branch) meet the governing thresholds. |
| **Comprehensive Coverage** | ✅ PASS | Tests for every module in the spec in-scope set: `q_wrapper` ordering and emit fallbacks, `enum_cleared_status`, `excel_transaction`, `excel_split`, the QIF file parser edges, `core_util.convert_value`, scalar and collection converters, `data_conversion`, `excel_io`, `match_excel`, `match_session`, `io_service`, `qif_loader`, `category_match_session`, `transaction_compare`, `match_helpers`, `qdx_probe`, `qif_writer`, `qfx_to_txns`, and the pure-logic GUI modules. |
| **Positive Flows** - Valid inputs | ✅ PASS | For example `test_write_qif_serializes_to_dict_and_dataclass_records`, `test_emit_qif_transactions_dispatch`, `test_emit_qif_writes_security_block`, `test_lazy_app_attribute_returns_app_class`. |
| **Negative Flows** - Invalid inputs | ✅ PASS | `test_emit_qif_transactions_rejects_object_without_emitter` (`TypeError` with the type name), `test_unknown_attribute_raises_attribute_error`, `test_eq_returns_notimplemented_for_non_security`. |
| **Edge Cases** - Boundary conditions | ✅ PASS | Parametrized converter boundary matrices (`test_converters_scalar_edges.py`, `test_core_util_convert_value.py`), empty security fields omitted (`test_emit_qif_omits_empty_security_fields`), malformed and empty QIF input (`test_qif_file_parser_emitter_edges.py`). |
| **Error Handling** - Error paths | ✅ PASS | `ExcelSplit.emit_qif` `NotImplementedError` with message, `FailingIterable` address path in `test_qif_writer_legacy_write.py`, failing `convert_value` in `test_match_session_internals.py`, `io_service` writer errors. |
| **Concurrency** - If applicable | N/A | The modules under test have no concurrent code path. |
| **State Transitions** - If applicable | ✅ PASS | `match_session` scripted-score sequences; `category_match_session` apply-to-Excel output path. |

### 1.2.1 Per-Language Coverage Comparison

- Python (`.py`): Baseline: 77.77% lines / 58.49% branches (from the `Phase 0 baseline` artifact) -> Post-change: 91.89% lines / 87.67% branches. Change: +14.12% lines / +29.18% branches. New/changed-code coverage: no production line is added or changed. Modified files: no production file is modified; 79 measured files compared with 0 per-file drops. Governing thresholds: 85% line and 75% branch (root `CLAUDE.md` `## Coverage Thresholds` at the reviewed head). Disposition: PASS. Evidence: `evidence/baseline/pytest-coverage-baseline.2026-12-02T21-53.md`, `evidence/qa-gates/final-qc-pytest.2026-12-02T22-40.md`, `evidence/qa-gates/coverage-comparison.2026-12-02T22-41.md`, CI run 46989189868 step `Enforce Python coverage thresholds`.
- TypeScript, PowerShell, C#: zero changed files on the branch; no coverage verdict required.

### 1.3 Test Structure and Diagnostics

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Clear Failure Messages** | ✅ PASS | Assertions compare exact values, exact recorded call lists (for example `converter.requests == [(object, 1), (object, "a")]`, `loader_calls == [(Path("in.qif"), "cp1252")]`), and written text (`out.getvalue() == "emitted\nA\nB\n"`), so pytest's diff names the difference; `pytest.raises` uses `match=` with a message fragment. |
| **Arrange-Act-Assert Pattern** | ✅ PASS | `# Arrange`, `# Act`, `# Assert` (or `# Act / Assert` for `pytest.raises`) sections in the added tests. A reviewer AST scan found no added test function without an assertion or `pytest.raises`. |
| **Document Intent** | ✅ PASS | Descriptive names in `test_<unit>_<behavior>` form and a docstring on every added test. |

### 1.4 External Dependencies and Environment

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Avoid External Dependencies** | ✅ PASS | Reviewer scan of the added lines under `tests/` for `tmp_path`, `tempfile`, `mkdir`, `subprocess`, `os.system`, `socket`, `urllib`, `time.sleep`, `datetime.now`, and `random.` finds no match except local variables named `requests`. The only added `open(` text is the `open` method of the fake path object in `test_csv_profiles.py`. `test_qif_writer_legacy_write.py` replaces the module-level `open` of `qif_writer` through `monkeypatch.setattr` with a recorder returning an in-memory buffer and passes `ensure_parent=False`, so no directory is created. `Path(...)` values in the tests are labels passed to replaced readers and writers and are never opened. |
| **Use Mocks/Stubs** | ✅ PASS | Typed recorders and stubs (`OpenRecorder`, `FrameReader`, `OutEmitter`, `TextEmitter`, `FakePath`, stub module for `gui_viewers.app`); patching is at the import location used by the unit under test (`match_excel.read_excel_df`, `match_session.compare_txn`, `qdx.read_bytes`, `cp.mex`), as `.claude/rules/python.md` requires. |
| **Environment Stability** | ✅ PASS | No test reads environment variables or host state; the Windows CI runner and the local run report the same 832 passes and totals. |

### 1.5 Policy Audit Requirement

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Pre-submission Review** | ✅ PASS | This document is the required policy audit for pull request #33 at the reviewed head. |

---

## 2. General Code Change Policy Compliance

### 2.1 Before Making Changes

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Clarify the objective** | ✅ PASS | `issue.md` (Work Mode `full-feature`), `spec.md` AC-1 to AC-15, `user-story.md` US-1 to US-6, research file. |
| **Read existing change plans** | ✅ PASS | `plan.2026-12-02T16-22.md`; preflight record `evidence/other/preflight-fixes.2026-12-02T21-49.md`. |
| **Document the plan** | ✅ PASS | Task checks `evidence/other/task-check.P1-T1` to `P6-T4`, phase gates P1 to P6, final-QA artifacts, and the self-review. |

### 2.2 Design Principles

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Simplicity first** | ✅ PASS | Tests use small stub classes and direct calls of public functions; no shared test framework was added. |
| **Reusability** | ✅ PASS | Fixtures such as `opener` in `test_qif_writer_legacy_write.py` and module-level recorder classes are shared within each file. |
| **Extensibility** | N/A | No production API change. |
| **Separation of concerns** | ✅ PASS | I/O collaborators are replaced at their seams; the tests exercise the pure logic directly. |

### 2.3 Module & File Structure

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Cohesive modules** | ✅ PASS | One test file per production module or concern, per spec `### Test File Placement`. |
| **At or below the 800-line hard limit** | ✅ PASS | Logical line counts at the reviewed head (reviewer re-run, `len(content.splitlines())`): largest added file `tests/data_model/q_wrapper/test_qif_file_emit_fallbacks.py` 426; largest extended file `tests/legacy/test_qfx_to_txn.py` 441 (323 at the base). Every one of the 28 changed files is below 500 lines; none is at or above 700. `config/file-size-baseline.json` is unchanged (entries `merge_tab.py` 993 and `test_merge_tab.py` 1201), and neither listed file is in the branch diff. |
| **Public vs internal** | ✅ PASS | Reviewer scan of the added lines finds no access to a `_`-prefixed attribute or import of a `_`-prefixed name of a production module. |
| **No circular dependencies** | ✅ PASS | Test modules import production modules only; Pyright strict clean. |

### 2.4 Naming, Docs, and Comments

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Descriptive names** | ✅ PASS | `test_emit_qif_transactions_rejects_object_without_emitter`, `test_lazy_app_attribute_returns_app_class`, `OpenRecorder`, `KeptOpenStringIO`. |
| **Docs/docstrings** | ✅ PASS | Module docstrings in every added file; Google-style docstrings with `Args:`, `Returns:`, `Raises:`, and `Attributes:` on stubs. |
| **Comment why, not what** | ✅ PASS | Reviewer AST scan: every `for` or `while` loop in the 28 files has a comment on the preceding line. |

### 2.5 After Making Changes - Toolchain Execution

| Requirement | Status | Evidence |
|------------|--------|----------|
| **1. Formatting** | ✅ PASS | **Command:** `env -u VIRTUAL_ENV poetry run black --check .`<br>**Result:** 152 files would be left unchanged (`final-qc-python-static.2026-12-02T22-40.md`; repeated after the `CLAUDE.md` edit in `threshold-edit.2026-12-02T22-42.md`); CI `quality-checks7 / Python 3.13 static` pass at the reviewed head |
| **2. Linting** | ✅ PASS | **Command:** `env -u VIRTUAL_ENV poetry run ruff check --no-fix`<br>**Result:** all checks passed, 0 findings |
| **3. Type checking** | ✅ PASS | **Command:** `env -u VIRTUAL_ENV poetry run pyright`<br>**Result:** 0 errors, 0 warnings |
| **4. Testing** | ✅ PASS | **Command:** `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov=quicken_helper --cov-branch --cov-report=term-missing`<br>**Result:** 832 passed, 0 failed |
| **Full toolchain loop** | ✅ PASS | The final QA loop restarted once at [P7-T1] after a token search matched `mkdir` in a module docstring; the restart pass is clean (`final-qc-python-static.2026-12-02T22-40.md`, `final-qc-pytest.2026-12-02T22-40.md`). No architecture-boundary or contract stage is defined for this repository; CI is green at the reviewed head. |
| **Explicit reporting** | ✅ PASS | Commands and results recorded under `evidence/baseline/`, `evidence/qa-gates/`, and `evidence/other/`. |

### 2.6 Summarize and Document

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Summarize changes** | ✅ PASS | Commit messages of `29b6c0d`, `cf7e6aa`, `eacf2eb`; pull request #33. |
| **Design choices explained** | ✅ PASS | Spec `## Behavior` (single raise, no workflow edit), `## Known Defects (Follow-ups)`, and `## Follow-ups`. |
| **Update supporting documents** | ✅ PASS | `CLAUDE.md` `## Coverage Thresholds` updated; the potential entry moved to `.dev/potential/promoted/`. |
| **Provide next steps** | ✅ PASS | `evidence/other/defect-followups.2026-12-02T22-44.md` and `.dev/potential/2026-12-02-data-model-defects-found-by-coverage-research.md`. |

---

## 3. Language-Specific Code Change Policy Compliance

### Section 3A: Python Code Change Policy Compliance (if applicable)

#### 3A.1 Tooling & Baseline

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Formatting with Black** | ✅ PASS | **Command:** `poetry run black --check .`<br>**Result:** 152 files unchanged |
| **Linting with Ruff** | ✅ PASS | **Command:** `poetry run ruff check --no-fix`<br>**Result:** all checks passed |
| **Type checking with Pyright** | ✅ PASS | **Command:** `poetry run pyright`<br>**Result:** 0 errors (strict mode) |
| **Testing with Pytest** | ✅ PASS | **Command:** `poetry run pytest -n auto` (through the launcher)<br>**Result:** 832 passed |

#### 3A.2 Python Design & Typing

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Strong typing** | ✅ PASS | All added test functions and helpers are annotated; `cast` passes stubs through typed parameters (for example `cast("Sequence[ITransaction]", stubs)`). Reviewer scan of the added lines finds no `# noqa`, `# type: ignore`, `# pyright:`, or `# pragma: no cover` comment. In the extended files the pre-existing `# type: ignore` counts are unchanged (`coverage-comparison.2026-12-02T22-41.md`). |
| **Dataclasses for value objects** | ✅ PASS | `DataclassRecord` in `test_qif_writer_legacy_write.py` is a `@dataclass`; no production value object added. |
| **Protocols/ABCs for interfaces** | N/A | No multi-implementation interface added. |
| **Avoid utility classes** | ✅ PASS | Stub classes model concrete collaborators. |

#### 3A.3 Python Error Handling

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Specific exceptions** | ✅ PASS | No production handler added. Stubs raise specific exceptions (`RuntimeError`, `AttributeError`); tests assert specific types with `match=`. |
| **Logging over print** | ✅ PASS | No print added. |
| **Invariants at construction** | N/A | No production class added. |

---

## 4. Language-Specific Unit Test Policy Compliance

### Section 4A: Python Unit Test Policy Compliance (if applicable)

#### 4A.1 Framework and Scope

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Use Pytest** | ✅ PASS | Pytest with `monkeypatch`, function-scoped fixtures, and `pytest.mark.parametrize`. |
| **Coverage expectation** | ✅ PASS | Repository-wide total from CI step `Enforce Python coverage thresholds`: `Line coverage 91.89% (threshold 85% from CLAUDE.md)`, `Branch coverage 87.67% (threshold 75% from CLAUDE.md)`, recorded in `## CI Cross-check` (pass). |

#### 4A.2 Test Style and Structure

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Focused unit tests** | ✅ PASS | One behavior per test. |
| **Mocking sparingly** | ✅ PASS | Pure code runs unmocked (value-object ordering, converters, parser on in-memory text); only I/O, process, and cross-module collaborators are replaced. |
| **Organization** | ✅ PASS | Every changed test file lies in the `tests/` directory that mirrors its production package (`tests/controllers/`, `tests/data_model/{excel,interfaces,q_wrapper,qif_parsers_emitters}/`, `tests/gui_viewers/`, `tests/legacy/`, `tests/utilities/`). `tests/data_model/excel/` is a new directory mirroring `quicken_helper/data_model/excel/`. Reviewer basename scan: no duplicate test-file basename under `tests/`. |

#### 4A.3 Naming and Readability

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Naming conventions** | ✅ PASS | `test_<unit>_<behavior>` form throughout. |
| **Docstrings/comments** | ✅ PASS | Module docstrings in all added files; docstrings on every added test, stub, and helper. |

#### 4A.4 Running the Toolchain

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Use Pytest** | ✅ PASS | **Command:** `poetry run pytest -n auto -m "not integration and not golden" --cov --cov-branch` (CI)<br>**Result:** 832 passed |
| **No Alternative Test Runners** | ✅ PASS | Only pytest. |

---

## 5. Test Coverage Detail

### Added test modules

| Test Name | Scenario Type | Lines Covered | Status |
|-----------|--------------|---------------|--------|
| `tests/data_model/q_wrapper/test_qif_transaction_ordering.py`, `test_qif_security_ordering.py`, `test_qif_value_object_ordering.py`, `test_qif_file_emit_fallbacks.py` | Positive, negative, edge | `q_wrapper` comparison, ordering, and emit paths | ✅ |
| `tests/data_model/interfaces/test_enum_cleared_status.py` | Positive, negative | `enum_cleared_status.py` | ✅ |
| `tests/data_model/excel/test_excel_transaction.py`, `test_excel_split.py` | Positive, error | `excel_transaction.py`, `excel_split.py` | ✅ |
| `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_edges.py` | Edge, malformed, empty | `qif_file_parser_emitter.py` | ✅ |
| `tests/utilities/test_core_util_convert_value.py`, `test_converters_scalar_edges.py`, `test_converters_collection_edges.py`, `test_data_conversion.py`, `test_excel_io.py` | Boundary matrices, error | `utilities` converters and I/O helpers | ✅ |
| `tests/controllers/test_match_excel_workflows.py`, `test_match_session_internals.py`, `test_io_service_errors.py` | Positive, error, state | `match_excel.py`, `match_session.py`, `io_service.py` | ✅ |
| `tests/legacy/test_qdx_probe_cli.py`, `test_qif_writer_legacy_write.py` | Positive, error | `qdx_probe.py`, `qif_writer.py` | ✅ |
| `tests/gui_viewers/test_helpers.py`, `test_tk_protocols.py`, `test_csv_profiles.py`, `test_gui_viewers_package.py` | Positive, negative | pure-logic GUI-package modules | ✅ |

### Extended test modules

| Test Name | Scenario Type | Lines Covered | Status |
|-----------|--------------|---------------|--------|
| `tests/controllers/test_category_match_session.py` (+61), `test_match_helpers.py` (+18), `test_qif_loader_protocol.py` (+32), `test_txn_compare.py` (+19) | Positive, edge | controller modules | ✅ |
| `tests/gui_viewers/test_category_popout.py` (+132) | Positive, edge | `category_popout.py` | ✅ |
| `tests/legacy/test_qfx_to_txn.py` (+118) | Positive, error | `qfx_to_txns.py` | ✅ |

**Coverage:** repository-wide 4021/4376 lines and 1187/1354 branches.

**Per-file figures below the thresholds (files unchanged by this branch):** `quicken_helper/gui_viewers/scaling.py` 29.03% / 14.71%, `quicken_helper/gui_viewers/utils.py` 12.50% / 0.00%, `quicken_helper/gui_viewers/convert_tab.py` 75.00% / 51.72%, `quicken_helper/gui_viewers/app.py` 88.14% / 50.00% (line / branch; reviewer read of `artifacts/python/coverage.json`). The new-file and modified-file thresholds apply to added or modified files, and none of these four is added or modified, so they produce no coverage finding. Each remains in the coverage denominator, and the repository-wide totals that include them meet the governing thresholds (Python coverage verdict: PASS). The spec defers widget tests for these modules to the Tk replacement.

---

## 6. Test Execution Metrics

| Metric | Value | Status |
|--------|-------|--------|
| Total Tests | 832 | ✅ |
| Tests Passed | 832 (100%) | ✅ |
| Tests Failed | 0 | ✅ |
| Execution Time | 8.64s total (CI) | ✅ Fast |
| Average Time per Test | about 10ms | ✅ Fast |
| Discovery Time | not recorded | ✅ |
| Functions/Classes Tested | every module in the spec in-scope set | ✅ |
| Test File Size | 38 to 441 logical lines for the 28 changed test files | ✅ PASS (below 500; none at or above 700) |
| Code Coverage (if applicable) | 91.89% lines, 87.67% branches | ✅ |

---

## 7. Code Quality Checks

**For Python:**

| Check | Command | Result | Status |
|-------|---------|--------|--------|
| Black Formatting | `poetry run black --check .` | 152 files unchanged | ✅ |
| Ruff Linting | `poetry run ruff check --no-fix` | All checks passed | ✅ |
| Pyright Type Checking | `poetry run pyright` | 0 errors, 0 warnings | ✅ |
| Pytest Tests | `poetry run pytest -n auto` | 832 passed | ✅ |

**Notes:**
No pre-existing failure. The test-cadence tier is `CURRENT` (`evidence/baseline/test-cadence-tier.2026-12-02T21-37.md`).

---

## CI Cross-check

| Check | Claimed outcome | Claimed figure | Head | Source |
|-------|-----------------|----------------|------|--------|
| Workflow lint | pass | N/A | eacf2eb234d89e0f057749507d26c2401cb60278 | `gh pr view 33 --json statusCheckRollup`; `evidence/qa-gates/ci-run.2026-12-02T22-54.md`; CI run 46989189868 |
| quality-checks7 / Python 3.13 static | pass | Black 152 unchanged; Ruff 0; Pyright 0 errors | eacf2eb234d89e0f057749507d26c2401cb60278 | `evidence/qa-gates/final-qc-python-static.2026-12-02T22-40.md`; `gh pr view 33 --json statusCheckRollup` |
| quality-checks7 / Code Quality & Tests (3.13) | pass | 832 passed; Line coverage 91.89% (threshold 85% from CLAUDE.md); Branch coverage 87.67% (threshold 75% from CLAUDE.md) | eacf2eb234d89e0f057749507d26c2401cb60278 | `evidence/qa-gates/final-qc-pytest.2026-12-02T22-40.md`; `evidence/qa-gates/ci-run.2026-12-02T22-54.md`; reviewer read of the run log |
| Enforce Python coverage thresholds (step) | pass | line 91.89% >= 85%; branch 87.67% >= 75% | eacf2eb234d89e0f057749507d26c2401cb60278 | log lines of run 46989189868 (reviewer `gh run view --log`) |
| CI full run | pass | N/A | eacf2eb234d89e0f057749507d26c2401cb60278 | `gh pr view 33 --json statusCheckRollup` |
| CI Required Gate | pass | N/A | eacf2eb234d89e0f057749507d26c2401cb60278 | `gh pr view 33 --json statusCheckRollup` |

The PR head reported by `gh pr view 33 --json headRefOid` is `eacf2eb234d89e0f057749507d26c2401cb60278`, equal to `git rev-parse HEAD` of the reviewed branch, and `gh api .../actions/runs/46989189868` reports the same `head_sha`.

---

## Evidence Location Compliance

- `git diff --name-only 8d65ec9..eacf2eb` lists 85 paths and none under `artifacts/` (reviewer scan); `git ls-tree -r HEAD` lists no path under `artifacts/baselines/`, `artifacts/qa/`, `artifacts/evidence/`, or `artifacts/coverage/`. All feature evidence is under `.dev/active/0032-coverage-threshold-increase/evidence/<kind>/`.
- `validate_evidence_locations.py --root .` could not run: the repository has no `scripts/` directory. The manual diff scan replaces it. Verdict: PASS.

## Documentation Surface Check

`docs/documentation-estate/docs-profile.json` is absent on the branch head; the check is not applicable and produces no finding.

## Vendored Push-Down Exemptions

No `vendored-coverage-exemptions.json` beside the coverage output (`artifacts/python/` holds `coverage.json` and `lcov.info` only). `pyproject.toml` and `.push-down-manifest.json` are unchanged on the branch; `[tool.coverage.run]` has no `omit` and no `exclude` entry. The intersection of the 85 changed paths with the 706 manifest keys is empty (reviewer re-run); `CLAUDE.md` is not a manifest key, so its edit is not a hand edit of a pushed-down file. Verdict: PASS.

## Other Workflow Rules

- `modified-workflow-needs-green-run`: not triggered; no workflow file is in the branch diff.
- Tier classification: `quality-tiers.yml` is absent; not applicable.
- Standing-instruction edit: the `CLAUDE.md` edit is limited to `## Coverage Thresholds` (6 changed lines) and is within the scope of issue #32 (spec `### In scope`).

---

## 8. Gaps and Exceptions

### Identified Gaps

- None blocking.
- Non-blocking: the working tree holds uncommitted feature records at the reviewed head: `evidence/qa-gates/ci-run.2026-12-02T22-54.md` and the AC-15 and US-6 check-offs in `spec.md` and `user-story.md` (the committed head has 14 of 15 spec criteria and 5 of 6 user-story criteria checked). Commit them with these review records and confirm CI on the resulting head.
- Non-blocking: four unchanged production files remain below 85% line or 75% branch (section 5). A later change that modifies one of them must raise it to the thresholds (spec `## Consequences After the Raise`).
- Non-blocking: six likely production defects (F1 to F6, F11) and decisions D1 and D2 are recorded for follow-up (`evidence/other/defect-followups.2026-12-02T22-44.md`, `.dev/potential/2026-12-02-data-model-defects-found-by-coverage-research.md`); the spec defers their fixes to follow-up bug entries.

### Approved Exceptions

- None. No baseline entry, suppression, or coverage exclusion was added.

### Removed/Skipped Tests

**None skipped or removed.** The 6 extended test files only gain lines (the diff has 5 deleted lines in total, all in `CLAUDE.md` and the moved potential entry).

---

## 9. Summary of Changes

The branch adds 270 test cases (140 test functions) across 22 new and 6 extended test files, which raise repository coverage from 77.77% line and 58.49% branch to 91.89% line and 87.67% branch without any production change or coverage exclusion, and then raises the `CLAUDE.md` thresholds to 85% line and 75% branch, which the CI step reads.

---

## 10. Compliance Verdict

### Overall Status: ✅ COMPLIANT

The tests follow the isolation, determinism, and no-temporary-file rules without suppressions or private access, every changed test file is below 500 lines and mirrors its production package, no test asserts a listed defect as expected behavior, and repository coverage exceeds the raised thresholds locally and in CI at the reviewed head.

---

### Policy-by-Policy Summary

#### General Code Change Policy (Section 2)
- ✅ Before Making Changes: issue, spec, user story, research, plan, and preflight present
- ✅ Design Principles: small stubs, seams patched at the import location
- ✅ Module & File Structure: all changed files below 500 lines; baseline file unchanged
- ✅ Naming, Docs, Comments: docstrings and loop intent comments
- ✅ Toolchain Execution: clean restart pass; CI green
- ✅ Summarize & Document: defect follow-ups recorded

#### Language-Specific Code Change Policy (Section 3)

**For Python:**
- ✅ Tooling & Baseline: Black, Ruff, Pyright clean
- ✅ Python Design & Typing: fully annotated; no suppression
- ✅ Error Handling: specific exception assertions

#### General Unit Test Policy (Section 1)
- ✅ Core Principles: independent, isolated under `-n auto`, deterministic
- ✅ Coverage & Scenarios: 91.89% / 87.67%; no per-file regression
- ✅ Test Structure: AAA; exact-match assertions
- ✅ External Dependencies: no temporary files, no filesystem writes, no process, network, or display
- ✅ Policy Audit: this document

#### Language-Specific Unit Test Policy (Section 4)

**For Python:**
- ✅ Framework & Scope: pytest; thresholds met
- ✅ Test Style & Structure: one behavior per test
- ✅ Naming & Readability: descriptive names and docstrings
- ✅ Toolchain: pytest only

---

### Metrics Summary

- ✅ 832/832 tests passing (100%)
- ✅ 91.89% line coverage, 87.67% branch coverage (thresholds 85% and 75% from `CLAUDE.md` at the head)
- ✅ No per-file coverage drop across 79 measured files
- ✅ File size: largest changed file 441 logical lines
- ✅ All code quality checks passing locally and in CI
- ✅ Test execution time: 8.64 seconds in CI

---

### Recommendation

**Approve**

1. Commit `evidence/qa-gates/ci-run.2026-12-02T22-54.md`, the AC-15 and US-6 check-offs, and these review records, and confirm CI on the resulting head.

---

## Appendix A: Test Inventory

- Added (22): `tests/controllers/test_io_service_errors.py`, `test_match_excel_workflows.py`, `test_match_session_internals.py`; `tests/data_model/excel/test_excel_split.py`, `test_excel_transaction.py`; `tests/data_model/interfaces/test_enum_cleared_status.py`; `tests/data_model/q_wrapper/test_qif_file_emit_fallbacks.py`, `test_qif_security_ordering.py`, `test_qif_transaction_ordering.py`, `test_qif_value_object_ordering.py`; `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_edges.py`; `tests/gui_viewers/test_csv_profiles.py`, `test_gui_viewers_package.py`, `test_helpers.py`, `test_tk_protocols.py`; `tests/legacy/test_qdx_probe_cli.py`, `test_qif_writer_legacy_write.py`; `tests/utilities/test_converters_collection_edges.py`, `test_converters_scalar_edges.py`, `test_core_util_convert_value.py`, `test_data_conversion.py`, `test_excel_io.py`
- Extended (6): `tests/controllers/test_category_match_session.py`, `test_match_helpers.py`, `test_qif_loader_protocol.py`, `test_txn_compare.py`; `tests/gui_viewers/test_category_popout.py`; `tests/legacy/test_qfx_to_txn.py`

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
gh api repos/drmoisan/quicken_helper/actions/runs/46989189868 --jq '{head_sha, conclusion}'
gh pr view 33 -R drmoisan/quicken_helper --json headRefOid,statusCheckRollup
gh run view 46989189868 -R drmoisan/quicken_helper --log   # coverage step log lines
git diff --name-status 8d65ec9a726fd1412f2da543b26620bb68c017be eacf2eb
git diff 8d65ec9..eacf2eb -- tests   # added-line pattern scans
python <scratch>/scan.py <repo>      # AST scan: docstrings, loop comments, assertions
```

---

**Audit Completed By:** feature-review agent  
**Audit Date:** 2026-12-02  
**Policy Version:** Current (as of audit date)
