# Policy Compliance Audit: Unit-Test Policy tmp_path Removal (Issue #26)

---

**Audit Date:** 2026-12-02  
**Code Under Test:** merge base `11f97486dbd86608b293208d17339d391cc376fb` of the base branch `origin/main` and reviewed head `818a5c1c3292c06108df80dfe828453b19b687e2` (branch `feature/unit-test-policy-tmp-path-removal-26`, pull request #27); the diff between them lists the changed files

**Coverage Metrics by Language:**

| Language | Files Changed | Tests | Test Result | Baseline Coverage | Post-Change Coverage | New Code Coverage |
|----------|--------------|-------|-------------|-------------------|---------------------|-------------------|
| Python (`.py`) | 8 files (2 production, 6 test) | 429 tests | ✅ 429 pass, 0 fail | 64.29% lines, 44.13% branches | 64.43% lines, 44.21% branches | 100% of added executable lines (helpers and seams) |
| Markdown (feature folder, `.dev/potential/`) | 39 files | N/A | N/A (documentation) | N/A | N/A | N/A |

### Coverage Evidence Checklist

- TypeScript baseline coverage artifact: N/A - out of scope (no TypeScript file in the branch diff)
- TypeScript post-change coverage artifact: N/A - out of scope (no TypeScript file in the branch diff)
- PowerShell baseline coverage artifact: N/A - out of scope (no PowerShell file in the branch diff)
- PowerShell post-change coverage artifact: N/A - out of scope (no PowerShell file in the branch diff)
- Python baseline coverage artifact: `.dev/active/0026-unit-test-policy-tmp-path-removal/evidence/baseline/pytest-coverage-baseline.2026-12-02T15-41.md`
- Python post-change coverage artifact: `.dev/active/0026-unit-test-policy-tmp-path-removal/evidence/qa-gates/final-qc-pytest.2026-12-02T16-00.md` (local file `artifacts/python/coverage.json` and `artifacts/python/lcov.info` from that run)
- Per-language comparison summary: `.dev/active/0026-unit-test-policy-tmp-path-removal/evidence/qa-gates/coverage-comparison.2026-12-02T16-00.md` and section 1.2.1 below

Baseline coverage is read from the plan's `Phase 0 baseline` artifact, one run of the language's gate.

**CI-proven checks:** Format, lint, and type-check results are read from the final-QC static artifact and are not re-run during the review. Each CI check the review relies on is recorded in `## CI Cross-check`.

---

## Executive Summary

The branch removes every `tmp_path` use from six non-GUI test files and replaces real file I/O with in-memory fakes patched at module boundaries. Two production modules change: `quicken_helper/legacy/qfx_to_txns.py` routes both `parse_qfx` reads through `open_for_read`, and `quicken_helper/legacy/qdx_probe.py` adds three thin boundary helpers (`ensure_dir`, `write_bytes`, `write_text`) that `run_probe` now calls. No public signature changes, no dependency is added, and `tests/gui_viewers/test_merge_tab.py` is unchanged.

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
- N/A JSON: no JSON file in the branch diff

Toolchain results: the final-QC static artifact records Black (121 files unchanged), Ruff (`All checks passed!`), and Pyright (0 errors) with exit 0. The final pytest gate records 429 passed with repository-wide coverage 64.43% line and 44.21% branch, above the baseline (64.29% and 44.13%) and the `CLAUDE.md` thresholds (64% and 44%). The pull-request CI run 46922932208 at the reviewed head concluded with all five checks passing; the reviewer confirmed this with `gh pr checks 27` and `gh run view 46922932208 --log`.

**Temporary artifacts cleanup:**
- ✅ No temporary or one-time script was added to the repository; the executor helpers (`issue_26_fs_guard.py`, `issue-26-coverage.py`, `issue-26-ac-checks.py`, `issue-26-scope-check.sh`, `issue-26-check-manifest.py`) lived in the session scratch directory and are named as `SCRATCH/...` in evidence.
- ✅ No ongoing tooling script was added.
- Scripts created during development: scratch-only; none in the branch diff.

---

## Rejected Scope Narrowing

None. The delegation prompt listed the changed code files and stated that `tests/gui_viewers/test_merge_tab.py` is out of scope by owner decision; that file has no change on the branch, so the statement does not narrow the audit. The audit covers the full branch diff against `origin/main` (47 files).

---

## 1. General Unit Test Policy Compliance

### 1.1 Core Principles

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Independence** - Tests run in any order | ✅ PASS | Every fake and recorder is created per test and installed through `monkeypatch`, which restores the original on teardown. No module-level mutable state is shared. The suite passed under `pytest -n auto` (24 workers locally, CI Windows runner). |
| **Isolation** - Each test targets single behavior | ✅ PASS | Each new helper test targets one helper and one outcome (valid, empty, error). Each reworked test keeps its original single behavior. |
| **Fast Execution** - Tests complete quickly | ✅ PASS | Final local gate 7 s for 429 tests; CI `429 passed in 11.70s`. |
| **Determinism** - Consistent results | ✅ PASS | No test reads the clock, randomness, or the file system. The `parse_qfx` fallback tests install a failing fake `ofxparse` through `monkeypatch.setitem(sys.modules, ...)`, so the result does not depend on whether `ofxparse` is installed. |
| **Readability & Maintainability** - Clear structure | ✅ PASS | Fakes carry Google-style docstrings stating responsibilities and attributes; test docstrings state the scenario and the expected outcome. |

### 1.2 Coverage and Scenarios

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Baseline Coverage Documented** | ✅ PASS | **Baseline:** 64.29% lines (2789/4338), 44.13% branches (594/1346)<br>**Command:** `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov=quicken_helper --cov-branch --cov-report=term-missing`<br>**Artifact:** `evidence/baseline/pytest-coverage-baseline.2026-12-02T15-41.md`<br>**Timestamp:** 2026-12-02 15:41 |
| **No Coverage Regression** | ✅ PASS | **Post-change coverage:** 64.43% lines (2800/4346), 44.21% branches (595/1346), final gate run<br>**Change:** +0.14% lines, +0.08% branches<br>**Status:** No regression; the per-file comparison reports `0 FAIL` over every file under `quicken_helper/` (`coverage-comparison.2026-12-02T16-00.md`). The reviewer re-read `artifacts/python/coverage.json` and confirmed the totals and the two changed-file figures. |
| **Changed Files Meet Thresholds** | ✅ PASS | **Post-change coverage:** `qdx_probe.py` 75.51% lines (148/196), 62.50% branches (50/80); `qfx_to_txns.py` 97.70% lines (85/87), 85.00% branches (17/20)<br>**Thresholds:** 64% line, 44% branch (root `CLAUDE.md` `## Coverage Thresholds`, governing under the threshold precedence)<br>**Status:** Both changed production files meet the governing thresholds. `qdx_probe.py` is below the 85%/75% defaults before and after the change, which do not govern here. |
| **New Code Coverage ≥90%** | ✅ PASS | **New/modified files:** `quicken_helper/legacy/qdx_probe.py` (lines 44-97 helpers; call sites 249, 321, 336), `quicken_helper/legacy/qfx_to_txns.py` (line 9 import; lines 54-55 and 64 reads)<br>**New code coverage:** 100% of added executable lines; none appears in the `missing_lines` list of `artifacts/python/coverage.json` (missing lines of `qfx_to_txns.py`: 63, 77; of `qdx_probe.py`: none in the changed ranges)<br>**Calculation method:** intersection of the added line numbers in `git diff -U0` with `missing_lines` |
| **Comprehensive Coverage** | ✅ PASS | - `ensure_dir()`: 2 tests (valid, error)<br>- `write_bytes()`: 3 tests (valid, empty, error)<br>- `write_text()`: 3 tests (valid, empty, error)<br>- `parse_qfx()` seam: 6 tests (ofxparse path, fallback, empty, unterminated block, non-numeric amount, missing file)<br>- `run_probe()`: 3 tests (the three AC-5 input combinations)<br>**Untested code:** pre-existing uncovered lines in `qdx_probe.py` (`main`, ZIP branch) are unchanged by this feature. |
| **Positive Flows** - Valid inputs | ✅ PASS | `test_ensure_dir_creates_directory_with_parents_and_exist_ok`, `test_write_bytes_writes_data_to_path`, `test_write_text_writes_utf8_text`, `test_parse_qfx_uses_ofxparse_when_available`, `test_parse_qfx_fallback_scans_stmttrn_blocks`, the three `run_probe` tests. **Total positive tests:** 9 new or reworked for the seams. |
| **Negative Flows** - Invalid inputs | ✅ PASS | `test_parse_qfx_returns_empty_list_for_unterminated_stmttrn` (malformed block -> `[]`), `test_parse_qfx_non_numeric_trnamt_yields_zero_amount` (non-numeric `TRNAMT` -> `"0.00"`). **Total negative tests:** 2. |
| **Edge Cases** - Boundary conditions | ✅ PASS | `test_write_bytes_writes_empty_bytes` (`b""`), `test_write_text_writes_empty_text` (`""`), `test_parse_qfx_returns_empty_list_for_empty_text` (`""`), `test_write_qif_empty_input_produces_empty_output` (opener called once, text `""`), `test_write_qif_writes_to_path_with_utf8_encoding` (non-ASCII payee). **Total edge case tests:** 5. |
| **Error Handling** - Error paths | ✅ PASS | `test_ensure_dir_propagates_os_error`, `test_write_bytes_propagates_os_error`, `test_write_text_propagates_os_error`, `test_parse_qfx_propagates_file_not_found_from_open_for_read` (asserts only the text read is attempted). **Total error handling tests:** 4. |
| **Concurrency** - If applicable | N/A | The changed code has no concurrent behavior. Tests run under xdist without shared state. |
| **State Transitions** - If applicable | N/A | The changed code holds no state across calls. |

### 1.2.1 Per-Language Coverage Comparison

- Python (`.py`): Baseline: 64.29% lines / 44.13% branches (from the `Phase 0 baseline` artifact) -> Post-change: 64.43% lines / 44.21% branches. Change: +0.14% lines / +0.08% branches. New/changed-code coverage: 100% of added executable lines; `qdx_probe.py` 75.51% lines / 62.50% branches (baseline 74.74% / 62.50%); `qfx_to_txns.py` 97.70% lines / 85.00% branches (baseline 94.12% / 80.00%). Governing thresholds: 64% line and 44% branch (root `CLAUDE.md` `## Coverage Thresholds`, governing under the threshold precedence rule). Disposition: PASS. Evidence: `evidence/baseline/pytest-coverage-baseline.2026-12-02T15-41.md`, `evidence/qa-gates/final-qc-pytest.2026-12-02T16-00.md`, `evidence/qa-gates/coverage-comparison.2026-12-02T16-00.md`, CI run 46922932208 step `Enforce Python coverage thresholds`.
- TypeScript, PowerShell, C#: zero changed files on the branch; no coverage verdict required.

### 1.3 Test Structure and Diagnostics

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Clear Failure Messages** | ✅ PASS | Key assertions carry messages, for example `"out=None must create no directory and write nothing"`, `"Line count must be read through open_for_read in text mode"`, `"only the text read is attempted"`. Recorder equality checks print the full recorded list on failure. |
| **Arrange-Act-Assert Pattern** | ✅ PASS | Reworked tests keep the original Arrange inputs; the fake installation is in Arrange, the call under test is the single Act, and assertions follow. |
| **Document Intent** | ✅ PASS | Test names state the behavior (`test_write_text_propagates_os_error`); docstrings were extended to state the in-memory approach. |

### 1.4 External Dependencies and Environment

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Avoid External Dependencies** | ✅ PASS | No reworked or added test touches the file system, network, or a subprocess. Verified by reviewer inspection of the diff and by the executor's guard plugin, which wrapped `builtins.open`, `io.open`, `os.open`, `os.mkdir`, `os.makedirs`, `os.remove`, `os.unlink`, `os.rmdir`, and `os.utime` for the 29 guarded tests: it flagged all 17 reworked tests at baseline (`evidence/regression-testing/fs-guard-fail-before.2026-12-02T15-43.md`) and none in the final gate. |
| **Use Mocks/Stubs** | ✅ PASS | Mocked boundaries: `ql.open_for_read`, `qfx.open_for_read`, `qw._open_for_write`, `builtins.open` (existing), `qdx.ensure_dir`, `qdx.write_bytes`, `qdx.write_text`; stub path objects for `read_bytes`, `count_qif_transactions`, the three helpers, and `_open_for_write`'s parent. Each is patched at the import location of the unit under test. No `pathlib.Path` method is patched and `pyfakefs` is not used. |
| **Environment Stability** | ✅ PASS | No temporary files: `git grep -nE "tmp_path\|tmpdir\|tempfile"` over the six in-scope files exits 1 (reviewer re-ran at HEAD). Output paths are relative (`Path("probe_out")`) and never created. |

### 1.5 Policy Audit Requirement

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Pre-submission Review** | ✅ PASS | This document is the required policy audit for pull request #27. |

---

## 2. General Code Change Policy Compliance

### 2.1 Before Making Changes

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Clarify the objective** | ✅ PASS | `issue.md` (Work Mode `full-feature`), `spec.md` (AC-1 to AC-16), `user-story.md` (US-1 to US-7). |
| **Read existing change plans** | ✅ PASS | Research `research/2026-12-02T15-30-tmp-path-removal-research.md` (design of record); preflight records `evidence/other/preflight-fixes.*.md`. |
| **Document the plan** | ✅ PASS | `plan.2026-12-02T10-05.md` with `### Assertion Mapping (AC-4)`; per-task evidence under `evidence/other/task-check.*.md`; one execution stop and plan correction recorded (`execution-stop.2026-12-02T15-55.md`, `plan-correction.2026-12-02T15-57.md`). |

### 2.2 Design Principles

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Simplicity first** | ✅ PASS | Each production seam is a one-statement module-level function or an existing helper (`open_for_read`); no new class, protocol, or injection parameter. |
| **Reusability** | ✅ PASS | `parse_qfx` reuses the existing `core_util.open_for_read` boundary already used by `qif_loader`. Test-local `_capture_qif` is duplicated across two test files because `tests/` has no support module (spec decision; non-blocking note in the code review). |
| **Extensibility** | ✅ PASS | Public signatures unchanged; the helpers are public and patchable. |
| **Separation of concerns** | ✅ PASS | I/O in `run_probe` and `parse_qfx` is isolated behind named boundary functions, consistent with the `I/O Boundaries` rule. |

### 2.3 Module & File Structure

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Cohesive modules** | ✅ PASS | Helpers live beside the existing `read_bytes` boundary in `qdx_probe.py`. |
| **At or below the 800-line hard limit** | ✅ PASS | Logical line counts (`@(Get-Content -LiteralPath <path>).Count`, reviewer re-run): `qdx_probe.py` 371, `qfx_to_txns.py` 146, `test_qif_loader_protocol.py` 244, `test_qdx_probe.py` 368, `test_qfx_to_txn.py` 323, `test_qif_to_csv_unit.py` 412, `test_qif_writer.py` 443, `test_qif_writer_extra.py` 299. No file at or above 700 lines. `config/file-size-baseline.json` not changed. |
| **Public vs internal** | ✅ PASS | Three new public helpers per spec `## API / CLI Surface`; no existing public signature changed (callers `convert_tab.py`, `probe_tab.py`, `qdx_probe.main` unchanged). |
| **No circular dependencies** | ✅ PASS | `qfx_to_txns.py` gains `from quicken_helper.utilities.core_util import open_for_read`; `core_util` imports only `converters_collection` and `converters_scalar`, and the `quicken_helper.utilities` package import defines a logging dict without calling `dictConfig`, so no cycle or import-time side effect is added. |

### 2.4 Naming, Docs, and Comments

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Descriptive names** | ✅ PASS | `ensure_dir`, `write_bytes`, `write_text`, `_StubPath`, `_ProbeIoRecorder`, `_capture_qif`, `_make_fake_open_for_read`. |
| **Docs/docstrings** | ✅ PASS | Each new helper has a Google-style docstring with `Args:`, `Returns:`, `Raises:`, and the stated reason for the wrapper. Test fakes have docstrings with responsibilities and attributes. |
| **Comment why, not what** | ✅ PASS | `qfx_to_txns.py` lines 52-53 explain why the text read stays outside the `try`; the stub `open` comment explains the binary/text routing. |

### 2.5 After Making Changes - Toolchain Execution

| Requirement | Status | Evidence |
|------------|--------|----------|
| **1. Formatting** | ✅ PASS | **Command:** `env -u VIRTUAL_ENV poetry run black --check .`<br>**Result:** `121 files would be left unchanged.` (`final-qc-python-static.2026-12-02T15-59.md`); CI `quality-checks7 / Python 3.13 static` pass |
| **2. Linting** | ✅ PASS | **Command:** `env -u VIRTUAL_ENV poetry run ruff check --no-fix`<br>**Result:** `All checks passed!` |
| **3. Type checking** | ✅ PASS | **Command:** `env -u VIRTUAL_ENV poetry run pyright`<br>**Result:** `0 errors, 0 warnings, 0 informations` |
| **4. Testing** | ✅ PASS | **Command:** `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov=quicken_helper --cov-branch --cov-report=term-missing`<br>**Result:** 429 passed, 0 failed |
| **Full toolchain loop** | ✅ PASS | One clean pass recorded in the final-QC artifacts; integration stage runs in CI and CI is green. No architecture-boundary or contract stage is defined for this repository. |
| **Explicit reporting** | ✅ PASS | Commands and results recorded under `evidence/qa-gates/` and `evidence/other/`. |

### 2.6 Summarize and Document

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Summarize changes** | ✅ PASS | Commit `818a5c1` message and pull request #27. |
| **Design choices explained** | ✅ PASS | Research Q2 to Q6 and spec `## Behavior` table. |
| **Update supporting documents** | ✅ PASS | `.dev/potential/2026-12-02-unit-test-policy-tmp-path-removal.md` updated to the promoted state. |
| **Provide next steps** | ✅ PASS | Spec `## Non-Goals` records the deferred `test_merge_tab.py` rework and the Linux `memfs` behavior as follow-up candidates. |

---

## 3. Language-Specific Code Change Policy Compliance

### Section 3A: Python Code Change Policy Compliance (if applicable)

#### 3A.1 Tooling & Baseline

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Formatting with Black** | ✅ PASS | **Command:** `poetry run black --check .`<br>**Result:** 121 files unchanged; baseline identical (`black-baseline.2026-12-02T15-39.md`) |
| **Linting with Ruff** | ✅ PASS | **Command:** `poetry run ruff check --no-fix`<br>**Result:** `All checks passed!` |
| **Type checking with Pyright** | ✅ PASS | **Command:** `poetry run pyright`<br>**Result:** 0 errors (strict mode) |
| **Testing with Pytest** | ✅ PASS | **Command:** `poetry run pytest -n auto` (through the launcher)<br>**Result:** 429 passed |

#### 3A.2 Python Design & Typing

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Strong typing** | ✅ PASS | New helpers are fully annotated (`(path: Path) -> None`, `(path: Path, data: bytes) -> None`, `(path: Path, text: str) -> None`). Test fakes are annotated. `Any` appears once per writer test file, for `**kwargs` forwarded to `write_qif`, with an explanatory comment. No suppression added (reviewer: `git diff origin/main...HEAD -U0 -- quicken_helper tests \| grep -E "^\+.*(# noqa\|# type: ignore)"` exits 1). |
| **Dataclasses for value objects** | N/A | No value object added. |
| **Protocols/ABCs for interfaces** | N/A | No interface with multiple implementations added; stubs are passed through `cast("Path", stub)`. |
| **Avoid utility classes** | ✅ PASS | Helpers are module-level functions. |

#### 3A.3 Python Error Handling

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Specific exceptions** | ✅ PASS | No handler added. Helpers propagate `OSError` unchanged. In `parse_qfx` the text read stays outside the `try`, so a missing file still raises before the `ofxparse` attempt, as at base. |
| **Logging over print** | N/A | No logging or print added. |
| **Invariants at construction** | N/A | No class added in production code. |

---

## 4. Language-Specific Unit Test Policy Compliance

### Section 4A: Python Unit Test Policy Compliance (if applicable)

#### 4A.1 Framework and Scope

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Use Pytest** | ✅ PASS | Pytest with the `monkeypatch` fixture only. |
| **Coverage expectation** | ✅ PASS | Repository-wide total from CI step `Enforce Python coverage thresholds`: `Line coverage 64.43% (threshold 64% from CLAUDE.md)`, `Branch coverage 44.21% (threshold 44% from CLAUDE.md)`. Recorded in `## CI Cross-check`. Changed-file figures above. |

#### 4A.2 Test Style and Structure

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Focused unit tests** | ✅ PASS | One behavior per test. |
| **Mocking sparingly** | ✅ PASS | Only I/O boundaries are replaced; the parsing, writing, and probe logic runs as real code. |
| **Organization** | ✅ PASS | Tests remain at their mirrored locations under `tests/controllers/` and `tests/legacy/`; no test file added or moved. |

#### 4A.3 Naming and Readability

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Naming conventions** | ✅ PASS | `test_<unit>_<behavior>` form throughout. |
| **Docstrings/comments** | ✅ PASS | Every new test and fake has a docstring. |

#### 4A.4 Running the Toolchain

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Use Pytest** | ✅ PASS | **Command:** `poetry run pytest -n auto -m "not integration and not golden" --cov --cov-branch` (CI)<br>**Result:** 429 passed |
| **No Alternative Test Runners** | ✅ PASS | Only pytest. |

---

## 5. Test Coverage Detail

### `qdx_probe` boundary helpers (8 tests)

| Test Name | Scenario Type | Lines Covered | Status |
|-----------|--------------|---------------|--------|
| `test_ensure_dir_creates_directory_with_parents_and_exist_ok` | Positive | 60 | ✅ |
| `test_ensure_dir_propagates_os_error` | Error Handling | 60 | ✅ |
| `test_write_bytes_writes_data_to_path` | Positive | 78 | ✅ |
| `test_write_bytes_writes_empty_bytes` | Edge Case | 78 | ✅ |
| `test_write_bytes_propagates_os_error` | Error Handling | 78 | ✅ |
| `test_write_text_writes_utf8_text` | Positive | 97 | ✅ |
| `test_write_text_writes_empty_text` | Edge Case | 97 | ✅ |
| `test_write_text_propagates_os_error` | Error Handling | 97 | ✅ |

**Coverage:** 100% of the three helpers (lines 44-97).

**Not covered:** None.

---

### `qdx_probe.run_probe` and readers (5 reworked tests)

| Test Name | Scenario Type | Lines Covered | Status |
|-----------|--------------|---------------|--------|
| `test_read_bytes_reads_exact_file_bytes` | Positive | 39-41 | ✅ |
| `test_count_qif_transactions_counts_caret_lines` | Positive | 211-218 | ✅ |
| `test_run_probe_returns_report_and_no_artifacts_when_out_none` | Positive | 224-338 (out=None, QIF present) | ✅ |
| `test_run_probe_writes_txt_and_artifacts_when_out_is_file` | Positive | 242-249, 319-322, 335-336 | ✅ |
| `test_run_probe_writes_txt_inside_dir_when_out_is_directory` | Positive | 246-249, 331-336 (qif=None) | ✅ |

**Coverage:** `qdx_probe.py` 75.51% lines, 62.50% branches; covered branch count 50/80 equals baseline.

**Not covered:** ZIP container branch and `main` (pre-existing, unchanged).

---

### `qfx_to_txns.parse_qfx` (6 tests)

| Test Name | Scenario Type | Lines Covered | Status |
|-----------|--------------|---------------|--------|
| `test_parse_qfx_uses_ofxparse_when_available` | Positive | 51-90 (ofxparse path) | ✅ |
| `test_parse_qfx_fallback_scans_stmttrn_blocks` | Positive | fallback scan | ✅ |
| `test_parse_qfx_returns_empty_list_for_empty_text` | Edge Case | fallback scan, no block | ✅ |
| `test_parse_qfx_returns_empty_list_for_unterminated_stmttrn` | Negative | fallback scan, unterminated | ✅ |
| `test_parse_qfx_non_numeric_trnamt_yields_zero_amount` | Negative | `_tx` amount fallback | ✅ |
| `test_parse_qfx_propagates_file_not_found_from_open_for_read` | Error Handling | 51-55 | ✅ |

**Coverage:** `qfx_to_txns.py` 97.70% lines, 85.00% branches.

**Not covered:** lines 63 and 77 (pre-existing defensive paths).

---

## 6. Test Execution Metrics

| Metric | Value | Status |
|--------|-------|--------|
| Total Tests | 429 | ✅ |
| Tests Passed | 429 (100%) | ✅ |
| Tests Failed | 0 | ✅ |
| Execution Time | 11.70s total (CI) | ✅ Fast |
| Average Time per Test | about 27ms | ✅ Fast |
| Discovery Time | not recorded | ✅ |
| Functions/Classes Tested | 3/3 new helpers; `parse_qfx` seam | ✅ |
| Test File Size | largest 443 logical lines (`test_qif_writer.py`) | ✅ PASS |
| Code Coverage (if applicable) | 64.43% lines, 44.21% branches | ✅ |

---

## 7. Code Quality Checks

**For Python:**

| Check | Command | Result | Status |
|-------|---------|--------|--------|
| Black Formatting | `poetry run black --check .` | 121 files unchanged | ✅ |
| Ruff Linting | `poetry run ruff check --no-fix` | All checks passed | ✅ |
| Pyright Type Checking | `poetry run pyright` | 0 errors, 0 warnings | ✅ |
| Pytest Tests | `poetry run pytest -n auto` | 429 passed | ✅ |

**Notes:**
One execution stop occurred at [P3-T2]: check element C8 required the literal `cast(Path`, which Ruff TC006 rejects under the repository configuration. The plan literal was corrected to `cast("Path"` (`evidence/other/plan-correction.2026-12-02T15-57.md`); no suppression or configuration change was made. The quoted form has the same runtime and type-checking meaning.

---

## CI Cross-check

| Check | Claimed outcome | Claimed figure | Head | Source |
|-------|-----------------|----------------|------|--------|
| Workflow lint | pass | N/A (no workflow change) | 818a5c1c3292c06108df80dfe828453b19b687e2 | `gh pr checks 27`; `evidence/qa-gates/ci-run.2026-12-02T16-11.md`; CI run 46922932208 |
| quality-checks7 / Python 3.13 static | pass | Black 121 unchanged; Ruff 0; Pyright 0 errors | 818a5c1c3292c06108df80dfe828453b19b687e2 | `evidence/qa-gates/final-qc-python-static.2026-12-02T15-59.md`; CI run 46922932208 |
| quality-checks7 / Code Quality & Tests (3.13) | pass | 429 passed; Line coverage 64.43% (threshold 64% from CLAUDE.md); Branch coverage 44.21% (threshold 44% from CLAUDE.md) | 818a5c1c3292c06108df80dfe828453b19b687e2 | `evidence/qa-gates/final-qc-pytest.2026-12-02T16-00.md`; `evidence/qa-gates/ci-run.2026-12-02T16-11.md`; CI run 46922932208 log |
| Enforce Python coverage thresholds (step) | pass | line 64.43% >= 64%; branch 44.21% >= 44% | 818a5c1c3292c06108df80dfe828453b19b687e2 | CI run 46922932208 log, read by the reviewer with `gh run view 46922932208 --log` |
| CI full run | pass | N/A | 818a5c1c3292c06108df80dfe828453b19b687e2 | `gh pr checks 27` |
| CI Required Gate | pass | N/A | 818a5c1c3292c06108df80dfe828453b19b687e2 | `gh pr checks 27` |

---

## Evidence Location Compliance

- `git diff --name-only 11f9748...818a5c1` lists no path under `artifacts/` (reviewer: `grep -E "^artifacts/"` exits 1). All feature evidence is under `.dev/active/0026-unit-test-policy-tmp-path-removal/evidence/<kind>/`.
- `validate_evidence_locations.py --root .` could not run: the repository has no `scripts/` directory. The manual diff scan above replaces it. Verdict: PASS.
- The spec names `evidence/qa/` and `evidence/coverage/`; the plan recorded `EVIDENCE_LOCATION_OVERRIDE_REJECTED: evidence/qa/ and evidence/coverage/ replaced with FEATURE/evidence/qa-gates/`, and the evidence was written to `evidence/qa-gates/`. Compliant.

## Documentation Surface Check

`docs/documentation-estate/docs-profile.json` is absent on the branch head; the check is not applicable and produces no finding.

## Vendored Push-Down Exemptions

No `vendored-coverage-exemptions.json` beside the coverage output; `pyproject.toml` and `.push-down-manifest.json` are unchanged, so no coverage exclusion was added. The intersection of the 47 changed paths with the 706 manifest keys is empty (reviewer re-run). `validate_push_down_integration` returned verdict `pass` at the reviewed head (orchestrator-run). Verdict: PASS.

## Other Workflow Rules

- `modified-workflow-needs-green-run`: not triggered; no path under `.github/workflows/`, `.github/actions/`, or `scripts/benchmarks/` changed.
- Process-reduction ledger: `.dev/engineering/process-reductions/` is absent; not applicable.
- Tier classification: `quality-tiers.yml` is absent on the base branch and CI runs no tier check; not applicable.

---

## 8. Gaps and Exceptions

### Identified Gaps

- No blocking gap.
- `evidence/qa-gates/ci-run.2026-12-02T16-11.md` exists in the working tree but is not committed at the reviewed head. It must be committed with the AC-16 and US-7 check-offs; the S9 gate then re-verifies CI on the new head. The commit touches only the feature folder, so the CI result at `818a5c1` remains representative of the code under review.

### Approved Exceptions

**None.** No exceptions needed.

### Removed/Skipped Tests

**None.** No test was removed or skipped; per-file collected counts are at or above the Phase 0 counts (45 -> 57).

---

## 9. Summary of Changes

The branch replaces real file I/O in six test files with in-memory fakes patched at module boundaries, adding the smallest production seams needed (`parse_qfx` reads through `open_for_read`; three `qdx_probe` write helpers) without changing behavior or public signatures.

---

## 10. Compliance Verdict

### Overall Status: ✅ FULLY COMPLIANT

No blocking finding. All required baseline, QA, coverage, and coverage-comparison artifacts exist; coverage rose against the baseline; CI at the reviewed head is green on all five checks.

---

### Policy-by-Policy Summary

#### General Code Change Policy (Section 2)
- ✅ Before Making Changes: spec, research, and plan present
- ✅ Design Principles: minimal module-level seams
- ✅ Module & File Structure: all files at or below 443 lines
- ✅ Naming, Docs, Comments: Google-style docstrings on new helpers
- ✅ Toolchain Execution: one clean pass; CI green
- ✅ Summarize & Document: non-goals and follow-ups recorded

#### Language-Specific Code Change Policy (Section 3)

**For Python:**
- ✅ Tooling & Baseline: Black, Ruff, Pyright clean
- ✅ Python Design & Typing: fully annotated; no suppression
- ✅ Error Handling: exception propagation preserved

#### General Unit Test Policy (Section 1)
- ✅ Core Principles: independent, deterministic, no file system
- ✅ Coverage & Scenarios: no regression; valid, empty, malformed, and error cases covered
- ✅ Test Structure: AAA; assertions kept or tightened
- ✅ External Dependencies: no temporary files
- ✅ Policy Audit: this document

#### Language-Specific Unit Test Policy (Section 4)

**For Python:**
- ✅ Framework & Scope: pytest; thresholds met
- ✅ Test Style & Structure: one behavior per test
- ✅ Naming & Readability: descriptive names and docstrings
- ✅ Toolchain: pytest only

---

### Metrics Summary

- ✅ 429/429 tests passing (100%)
- ✅ 3/3 new helpers tested (valid, empty, error)
- ✅ 64.43% line coverage, 44.21% branch coverage (thresholds 64% and 44% from `CLAUDE.md`)
- ✅ Proper file organization: tests remain mirrored under `tests/`
- ✅ All code quality checks passing locally and in CI
- ✅ Test execution time: 11.70 seconds in CI

---

### Recommendation

**Ready for merge**, after the uncommitted CI evidence file and the AC-16 and US-7 check-offs are committed and the S9 CI green gate confirms the final head.

---

## Appendix A: Test Inventory

### Complete Test List

Reworked (17):
- `tests/controllers/test_qif_loader_protocol.py::test_load_transactions_with_stats_returns_stats`
- `tests/legacy/test_qdx_probe.py::test_read_bytes_reads_exact_file_bytes`
- `tests/legacy/test_qdx_probe.py::test_iter_utf16le_strings_extracts_readable_runs`
- `tests/legacy/test_qdx_probe.py::test_count_qif_transactions_counts_caret_lines`
- `tests/legacy/test_qdx_probe.py::test_run_probe_returns_report_and_no_artifacts_when_out_none`
- `tests/legacy/test_qdx_probe.py::test_run_probe_writes_txt_and_artifacts_when_out_is_file`
- `tests/legacy/test_qdx_probe.py::test_run_probe_writes_txt_inside_dir_when_out_is_directory`
- `tests/legacy/test_qfx_to_txn.py::test_parse_qfx_uses_ofxparse_when_available`
- `tests/legacy/test_qfx_to_txn.py::test_parse_qfx_fallback_scans_stmttrn_blocks`
- `tests/legacy/test_qif_to_csv_unit.py::test__open_for_write_uses_builtins_open`
- `tests/legacy/test_qif_writer.py::test_write_qif_emits_account_and_type_headers_and_resets_on_account_change`
- `tests/legacy/test_qif_writer.py::test_write_qif_writes_core_fields_memo_address_splits_and_terminator`
- `tests/legacy/test_qif_writer.py::test_write_qif_investment_fields_and_checknum_lines`
- `tests/legacy/test_qif_writer.py::test_write_qif_writes_to_path_with_utf8_encoding`
- `tests/legacy/test_qif_writer_extra.py::test_write_qif_empty_input_produces_empty_output`
- `tests/legacy/test_qif_writer_extra.py::test_write_qif_skips_optional_fields_when_missing`
- `tests/legacy/test_qif_writer_extra.py::test_write_qif_investment_minimal_action_only_skips_missing_security_fields`

Added (12):
- `tests/legacy/test_qdx_probe.py::test_ensure_dir_creates_directory_with_parents_and_exist_ok`
- `tests/legacy/test_qdx_probe.py::test_ensure_dir_propagates_os_error`
- `tests/legacy/test_qdx_probe.py::test_write_bytes_writes_data_to_path`
- `tests/legacy/test_qdx_probe.py::test_write_bytes_writes_empty_bytes`
- `tests/legacy/test_qdx_probe.py::test_write_bytes_propagates_os_error`
- `tests/legacy/test_qdx_probe.py::test_write_text_writes_utf8_text`
- `tests/legacy/test_qdx_probe.py::test_write_text_writes_empty_text`
- `tests/legacy/test_qdx_probe.py::test_write_text_propagates_os_error`
- `tests/legacy/test_qfx_to_txn.py::test_parse_qfx_returns_empty_list_for_empty_text`
- `tests/legacy/test_qfx_to_txn.py::test_parse_qfx_returns_empty_list_for_unterminated_stmttrn`
- `tests/legacy/test_qfx_to_txn.py::test_parse_qfx_non_numeric_trnamt_yields_zero_amount`
- `tests/legacy/test_qfx_to_txn.py::test_parse_qfx_propagates_file_not_found_from_open_for_read`

---

## Appendix B: Toolchain Commands Reference

**For Python:**
```bash
env -u VIRTUAL_ENV poetry run black --check .
env -u VIRTUAL_ENV poetry run ruff check --no-fix
env -u VIRTUAL_ENV poetry run pyright
env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov=quicken_helper --cov-branch --cov-report=term-missing
```

**Reviewer verification commands:**
```bash
gh pr checks 27
gh pr view 27 --json headRefOid,baseRefName,state
gh run view 46922932208 --log
git merge-base HEAD origin/main
git diff origin/main...HEAD -- quicken_helper/ tests/
git grep -nE "tmp_path|tmpdir|tempfile" HEAD -- tests/controllers/test_qif_loader_protocol.py tests/legacy/test_qdx_probe.py tests/legacy/test_qfx_to_txn.py tests/legacy/test_qif_to_csv_unit.py tests/legacy/test_qif_writer.py tests/legacy/test_qif_writer_extra.py
git diff --name-only origin/main...HEAD -- tests/gui_viewers/ pyproject.toml poetry.lock quicken_helper/ .github/ config/
git diff origin/main...HEAD -U0 -- quicken_helper tests | grep -E "^\+.*(# noqa|# type: ignore)"
powershell -NoProfile -Command "@(Get-Content -LiteralPath <path>).Count"
```

---

**Audit Completed By:** feature-review agent  
**Audit Date:** 2026-12-02  
**Policy Version:** Current (as of audit date)
