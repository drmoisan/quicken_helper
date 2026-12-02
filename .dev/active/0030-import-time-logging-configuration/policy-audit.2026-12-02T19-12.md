# Policy Compliance Audit: Import-Time Logging Configuration (Issue #30)

---

**Audit Date:** 2026-12-02  
**Code Under Test:** merge base `a3bd9106aa15af2e13f7a96fa24a401450eac58a` of the base branch `origin/main` and reviewed head `bef706071c74ed6098bab79f2bc30c268c2ede6a` (branch `feature/import-time-logging-configuration-30`, pull request #31); the diff between them lists the changed files

**Coverage Metrics by Language:**

| Language | Files Changed | Tests | Test Result | Baseline Coverage | Post-Change Coverage | New Code Coverage |
|----------|--------------|-------|-------------|-------------------|---------------------|-------------------|
| Python (`.py`) | 11 files (8 production, 3 test) | 460 tests | ✅ 460 pass, 0 fail | 64.41% lines (2805/4355), 44.44% branches (599/1348) | 65.81% lines (2880/4376), 44.68% branches (605/1354) | 100% of added executable lines and branches (`config_logging.py` 35/35 lines, 6/6 branches; `main()` of `app.py` fully covered) |
| YAML (`.github/workflows/ci.yml`) | 1 file | N/A | ✅ Workflow lint pass (CI) | N/A (configuration) | N/A (configuration) | N/A |
| Markdown (`CLAUDE.md`, `docs/`, feature folder, `.dev/potential/`) | 35 files | N/A | N/A (documentation) | N/A | N/A | N/A |

### Coverage Evidence Checklist

- TypeScript baseline coverage artifact: N/A - out of scope (no TypeScript file in the branch diff)
- TypeScript post-change coverage artifact: N/A - out of scope (no TypeScript file in the branch diff)
- PowerShell baseline coverage artifact: N/A - out of scope (no PowerShell file in the branch diff)
- PowerShell post-change coverage artifact: N/A - out of scope (no PowerShell file in the branch diff)
- Python baseline coverage artifact: `.dev/active/0030-import-time-logging-configuration/evidence/baseline/pytest-coverage-baseline.2026-12-02T18-50.md`
- Python post-change coverage artifact: `.dev/active/0030-import-time-logging-configuration/evidence/qa-gates/final-qc-pytest.2026-12-02T19-01.md`
- Per-language comparison summary: `.dev/active/0030-import-time-logging-configuration/evidence/qa-gates/coverage-comparison.2026-12-02T19-01.md` and section 1.2.1 below

Baseline coverage is read from the plan's `Phase 0 baseline` artifact, one run of the language's gate.

**CI-proven checks:** Format, lint, and type-check results are read from the final-QC static artifact and are not re-run during the review. Each CI check the review relies on is recorded in `## CI Cross-check`.

---

## Executive Summary

The branch removes the import-time `logging.config.dictConfig(LOGGING)` call from six modules and adds one idempotent entry function, `configure_logging`, to `quicken_helper/utilities/config_logging.py`. The function resolves the log directory (explicit argument, then `QUICKEN_HELPER_LOG_DIR`, then the package-anchored `logs/` directory), creates it through an injected seam, and applies a deep copy of `LOGGING` through a second injected seam. `quicken_helper/gui_viewers/app.py` gains `main()`, which configures logging before it constructs `App`. The CI workflow no longer creates `logs/`, and `CLAUDE.md`, `docs/README.md`, and `docs/developer-tooling.md` drop the `logs/` precondition and document the log location.

**Policy documents evaluated:**
- ✅ `.claude/rules/general-code-change.md`
- ✅ `.claude/rules/general-unit-test.md`
- ✅ `.claude/rules/quality-tiers.md` (not adopted: `quality-tiers.yml` is absent; tier classification not applicable)
- ✅ `.claude/rules/tonality.md`

**Language-specific policies evaluated:**
- ❌ `.claude/rules/python.md` + `.claude/rules/python-suppressions.md` (modified-file coverage thresholds not met by four modified modules; see section 1.2)
- N/A `.claude/rules/powershell.md` (no PowerShell file in the branch diff)
- N/A Bash: shfmt + shellcheck + bats (no `.sh` or `.bats` file in the branch diff)
- N/A JSON: no JSON file in the branch diff

Toolchain results: the final-QC static artifact records Black (123 files unchanged), Ruff (all checks passed), and Pyright (0 errors), exit 0. The final pytest gate records 460 passed, repository-wide coverage 65.81% line and 44.68% branch, at or above the `CLAUDE.md` thresholds (64% and 44%). CI run 46947480690 at the reviewed head passes all five checks; the reviewer confirmed this with `gh pr checks 31`.

Two policy conditions are not met. Four modified production modules are below the governing modified-file coverage thresholds (64% line, 44% branch) in the single gate run, and `quicken_helper/gui_viewers/merge_tab.py` is modified, has 993 logical lines, and has no `config/file-size-baseline.json` entry. Both conditions existed before the branch; the branch only deletes lines from these modules.

**Temporary artifacts cleanup:**
- ✅ No temporary or one-time script was added to the repository; helper scripts lived in the session scratch directory (`SCRATCH/issue-30-*.py`, `SCRATCH/issue-30-*.sh`).
- ✅ No ongoing tooling script was added.
- Scripts created during development: scratch-only; none in the branch diff.

---

## Rejected Scope Narrowing

None. The delegation prompt names review focus areas but does not narrow the scope. The audit covers the full branch diff against `origin/main` (47 files: 11 Python, 1 workflow, 35 Markdown).

---

## 1. General Unit Test Policy Compliance

### 1.1 Core Principles

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Independence** - Tests run in any order | ✅ PASS | `tests/utilities/test_config_logging.py` resets `_configured_log_file` through an autouse `monkeypatch.setattr` fixture, and every seam is a per-test recorder. `tests/test_import_side_effects.py` installs every patch through `monkeypatch` and registers each fresh module object in `sys.modules` only inside `monkeypatch.context()`, which restores the prior entry on exit. A search of `quicken_helper/` for module-level calls and registries (`\.register\b`, `_REGISTRY`, module-level call statements) finds none, so re-executing a module body leaves no residue in other modules. Under `pytest -n auto` each worker is a separate process. The suite passed under `-n auto` locally and in CI. |
| **Isolation** - Each test targets single behavior | ✅ PASS | One test per behavior: resolution order (4 tests, 3 parametrized cases), template immutability, ordering, `_ensure_dir` arguments, idempotence, two failure-and-retry paths, `os.environ` default, public names, `main()` ordering, and the import side-effect check. |
| **Fast Execution** - Tests complete quickly | ✅ PASS | Final local gate 7 s for 460 tests; CI `460 passed in 10.62s`. The fail-before run of the import side-effect test took 2.39 s. |
| **Determinism** - Consistent results | ✅ PASS | No clock, randomness, network, subprocess, or file access. `environ` is an injected mapping; the one `os.environ` test uses `monkeypatch.setenv`. `default_log_dir()` is asserted on `Path` parts, not on host strings. |
| **Readability & Maintainability** - Clear structure | ✅ PASS | Scenario docstrings on every test; parametrize ids `absent`, `empty`, `whitespace`; section comments per unit. |

### 1.2 Coverage and Scenarios

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Baseline Coverage Documented** | ✅ PASS | **Baseline:** 64.41% lines (2805/4355), 44.44% branches (599/1348), with per-file rows for the eight changed production files<br>**Command:** `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov=quicken_helper --cov-branch --cov-report=term-missing`<br>**Artifact:** `evidence/baseline/pytest-coverage-baseline.2026-12-02T18-50.md`<br>**Timestamp:** 2026-12-02 18:50 |
| **No Coverage Regression** | ✅ PASS | **Post-change coverage:** 65.81% lines (2880/4376), 44.68% branches (605/1354), final gate run<br>**Change:** +1.40% lines, +0.24% branches against the `Phase 0 baseline`<br>**Status:** No regression on changed lines. Missed-line and missed-branch counts of every modified file are unchanged or lower (`app.py` missed lines 8 -> 7); the changed lines of the five deletion-only modules are removals (`coverage-comparison.2026-12-02T19-01.md`, rules R1-R4 PASS). |
| **Changed Files Meet Thresholds** | ❌ FAIL | **Post-change coverage (single gate run, reviewer cross-read of `artifacts/python/coverage.json`):** `config_logging.py` 100.00% / 100.00%; `utilities/__init__.py` 100.00% / no branches; `app.py` 88.14% / 50.00%; `convert_tab.py` 75.00% / 51.72%; `data_session.py` 55.77% / 0.00%; `qif_file_parser_emitter.py` 14.13% / 0.00%; `merge_tab.py` 58.57% / 30.51%; `probe_tab.py` 17.69% / 0.00% (line / branch)<br>**Thresholds:** 64% line, 44% branch (root `CLAUDE.md` `## Coverage Thresholds`, governing under the threshold precedence)<br>**Status:** Files below a threshold: `quicken_helper/controllers/data_session.py` (line and branch), `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py` (line and branch), `quicken_helper/gui_viewers/merge_tab.py` (line and branch), `quicken_helper/gui_viewers/probe_tab.py` (line and branch). Each was already below the thresholds at the `Phase 0 baseline` (58.18% / 0.00%, 15.07% / 0.00%, 58.82% / 30.51%, 19.55% / 0.00%); the branch deletes three or four covered statements from each and adds no line. The modified-file rule applies to every modified file, so these are blocking findings (remediation inputs, findings 1-4). |
| **New Code Coverage ≥90%** | ✅ PASS | **New/modified files:** `quicken_helper/utilities/config_logging.py` (new functions at lines 62-185), `quicken_helper/gui_viewers/app.py` (`main()`, lines 143-168)<br>**New code coverage:** 100%. `config_logging.py` has 0 missed lines and 0 missed branches; the only uncovered `app.py` lines are 43, 44, 50, 51, 62, 63 (pre-existing exception handlers) and 172 (the `__main__` guard call, which runs only as a script).<br>**Calculation method:** per-file `missing_lines` and `missing_branches` of the final gate's `coverage.json`, compared with the baseline. |
| **Comprehensive Coverage** | ✅ PASS | - `default_log_dir()`: 1 test plus 3 parametrized fallback cases<br>- `resolve_log_dir()`: 2 tests plus 3 parametrized cases<br>- `build_logging_config()`: 1 test<br>- `_ensure_dir()`: 1 test<br>- `configure_logging()`: 5 tests<br>- `main()`: 1 test<br>- Import side effects of all modules: 1 test<br>**Untested code:** the `__main__` guard line of `app.py` (script entry only). |
| **Positive Flows** - Valid inputs | ✅ PASS | `test_configure_logging_creates_directory_before_applying_config`, `test_resolve_log_dir_explicit_argument_wins_over_environment`, `test_resolve_log_dir_uses_environment_value_when_no_argument`, `test_configure_logging_reads_os_environ_when_environ_is_none`, `test_main_configures_logging_before_constructing_app`. |
| **Negative Flows** - Invalid inputs | ✅ PASS | Blank and whitespace-only `QUICKEN_HELPER_LOG_DIR` fall back to the default (`[empty]`, `[whitespace]`); absent variable (`[absent]`). |
| **Edge Cases** - Boundary conditions | ✅ PASS | Whitespace-padded environment value is stripped (`"  from-env  "`); repeated call (idempotence); `LOGGING` deep-copy comparison. |
| **Error Handling** - Error paths | ✅ PASS | `test_configure_logging_propagates_ensure_dir_error_and_retries` (`OSError`, `apply_config` not called, retry runs both seams) and `test_configure_logging_propagates_apply_config_error_and_retries` (`ValueError`, retry runs both seams). |
| **Concurrency** - If applicable | N/A | `configure_logging` is called once from the single-threaded GUI entry point; no concurrent caller exists. The module-level state has no lock; recorded as Info in the code review. |
| **State Transitions** - If applicable | ✅ PASS | `_configured_log_file` transitions unset -> set only after `apply_config` returns; both failure paths assert it stays unset (retry re-runs both seams), and the idempotence test asserts the set state short-circuits. |

### 1.2.1 Per-Language Coverage Comparison

- Python (`.py`): Baseline: 64.41% lines / 44.44% branches (from the `Phase 0 baseline` artifact) -> Post-change: 65.81% lines / 44.68% branches. Change: +1.40% lines / +0.24% branches. New/changed-code coverage: 100% of added lines and branches (`config_logging.py` 35/35 lines, 6/6 branches; `main()` of `app.py` fully covered). Modified files below the governing modified-file thresholds: `data_session.py` 55.77% / 0.00%, `qif_file_parser_emitter.py` 14.13% / 0.00%, `merge_tab.py` 58.57% / 30.51%, `probe_tab.py` 17.69% / 0.00%. Governing thresholds: 64% line and 44% branch (root `CLAUDE.md` `## Coverage Thresholds`). Disposition: FAIL. Evidence: `evidence/baseline/pytest-coverage-baseline.2026-12-02T18-50.md`, `evidence/qa-gates/final-qc-pytest.2026-12-02T19-01.md`, `evidence/qa-gates/coverage-comparison.2026-12-02T19-01.md`, CI run 46947480690 step `Enforce Python coverage thresholds`.
- TypeScript, PowerShell, C#: zero changed files on the branch; no coverage verdict required.

### 1.3 Test Structure and Diagnostics

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Clear Failure Messages** | ✅ PASS | The import side-effect assertion names every offending module and lists the calls (the fail-before run printed the six modules). Other assertions carry messages such as `"explicit argument must take precedence"`, `"LOGGING must not be mutated"`, `f"unexpected call order: {calls}"`. |
| **Arrange-Act-Assert Pattern** | ✅ PASS | The import side-effect test has explicit `Arrange`, `Act`, and `Assert` comments; the unit tests separate arrangement, the single call, and assertions with blank lines. |
| **Document Intent** | ✅ PASS | Descriptive names (`test_configure_logging_propagates_ensure_dir_error_and_retries`) and docstrings on every test and helper. |

### 1.4 External Dependencies and Environment

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Avoid External Dependencies** | ✅ PASS | No test creates, opens, or writes a file or directory. `_ensure_dir` is exercised with a stub whose `mkdir` records its keyword arguments; `configure_logging` receives recorders for both seams; `main()` receives recorder callables and a stub application. The import side-effect test replaces `logging.FileHandler.__init__` with a raising function and the three configuration functions with recorders. It does execute every module body under `quicken_helper/`, which performs real imports of the module dependencies (including `tkinter`); no module body touches the filesystem (search above). |
| **Use Mocks/Stubs** | ✅ PASS | Mocked boundaries: `ensure_dir` and `apply_config` seams, `Path.mkdir` (stub object), `configure` and `app_factory` of `main()`, `logging.config.dictConfig`, `logging.config.fileConfig`, `logging.basicConfig`, `logging.FileHandler.__init__`, and the existing in-memory Tk stubs of the `app_mod` fixture. |
| **Environment Stability** | ✅ PASS | `git grep -nE "tmp_path|tmpdir|tempfile"` over the three test files at the reviewed head finds no match. The single environment read uses `monkeypatch.setenv`. The root logger is never reconfigured: the real `dictConfig` is never called (seams or recorders throughout), and the import test asserts the root handler list is unchanged. |

### 1.5 Policy Audit Requirement

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Pre-submission Review** | ✅ PASS | This document is the required policy audit for pull request #31. |

---

## 2. General Code Change Policy Compliance

### 2.1 Before Making Changes

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Clarify the objective** | ✅ PASS | `issue.md` (Work Mode `full-feature`), `spec.md` AC1-AC13, `user-story.md` US1-US7. |
| **Read existing change plans** | ✅ PASS | Research `research/2026-12-02T18-40-import-time-logging-configuration-research.md`; preflight record `evidence/other/preflight-fixes.2026-12-02T18-45.md`. |
| **Document the plan** | ✅ PASS | `plan.2026-12-02T13-27.md`; task checks under `evidence/other/`; phase gates under `evidence/qa-gates/`; fail-before records under `evidence/regression-testing/`. |

### 2.2 Design Principles

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Simplicity first** | ✅ PASS | Five small module-level functions and one state variable; `main()` is three statements. Approach B (configurator class) was rejected in spec D1. |
| **Reusability** | ✅ PASS | `resolve_log_dir` and `build_logging_config` are pure and independently callable; `configure_logging` is exported for library callers. |
| **Extensibility** | ✅ PASS | Keyword-only parameters with defaults; seams are `Callable` parameters with production defaults. |
| **Separation of concerns** | ✅ PASS | Resolution and dictionary construction are pure; the only filesystem call is in `_ensure_dir`; configuration application is a seam. |

### 2.3 Module & File Structure

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Cohesive modules** | ✅ PASS | All logging configuration lives in `config_logging.py`; the GUI entry point lives in `app.py`. |
| **At or below the 800-line hard limit** | ❌ FAIL | Logical line counts at the reviewed head (reviewer re-run, `len(content.splitlines())` of `git show bef7060:<path>`): `config_logging.py` 185, `utilities/__init__.py` 23, `app.py` 172, `data_session.py` 96, `qif_file_parser_emitter.py` 584, `convert_tab.py` 445, `merge_tab.py` 993, `probe_tab.py` 204, `tests/utilities/test_config_logging.py` 285, `tests/test_import_side_effects.py` 100, `tests/gui_viewers/test_app.py` 293. `quicken_helper/gui_viewers/merge_tab.py` is modified, has 993 lines (996 at the merge base), and has no entry in `config/file-size-baseline.json`, which does not exist in the repository. The repository gate logic (`Compare-FileSizeBaselineEntry` in `.claude/lib/file-size-policy/FileSizePolicy.psm1`) classifies this as `new-over-limit`. The PreToolUse hook allowed the edit because the file shrank. Blocking finding (remediation inputs, finding 5). `merge_tab.py` is also at or above 700 lines and is reported as a non-blocking Warning in the code review. |
| **Public vs internal** | ✅ PASS | Public: `LOG_DIR_ENV_VAR`, `LOG_FILE_NAME`, `LOGGING`, `default_log_dir`, `resolve_log_dir`, `build_logging_config`, `configure_logging`, `main`. Internal: `_ensure_dir`, `_configured_log_file`. `LOGGING` stays exported (spec D3). |
| **No circular dependencies** | ✅ PASS | `config_logging.py` imports only the standard library. `app.py` imports `quicken_helper.utilities.config_logging`; the five tab and controller modules drop their `quicken_helper.utilities` import. Pyright strict is clean. |

### 2.4 Naming, Docs, and Comments

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Descriptive names** | ✅ PASS | `resolve_log_dir`, `build_logging_config`, `configure_logging`, `_configured_log_file`, `LOG_DIR_ENV_VAR`. |
| **Docs/docstrings** | ✅ PASS | Module docstring and Google-style docstrings with `Args`, `Returns`, `Raises`, and `Side effects` on every new function and on `main()`. |
| **Comment why, not what** | ✅ PASS | Comments state why: precedence order, why a blank value is treated as unset, why `Any` is required, why the state is set only after success, why `sys.modules` registration is needed during execution (`dataclasses`). |

### 2.5 After Making Changes - Toolchain Execution

| Requirement | Status | Evidence |
|------------|--------|----------|
| **1. Formatting** | ✅ PASS | **Command:** `env -u VIRTUAL_ENV poetry run black --check .`<br>**Result:** 123 files would be left unchanged (`final-qc-python-static.2026-12-02T19-00.md`); CI `quality-checks7 / Python 3.13 static` pass |
| **2. Linting** | ✅ PASS | **Command:** `env -u VIRTUAL_ENV poetry run ruff check --no-fix`<br>**Result:** all checks passed, 0 findings |
| **3. Type checking** | ✅ PASS | **Command:** `env -u VIRTUAL_ENV poetry run pyright`<br>**Result:** 0 errors, 0 warnings |
| **4. Testing** | ✅ PASS | **Command:** `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov=quicken_helper --cov-branch --cov-report=term-missing`<br>**Result:** 460 passed, 0 failed |
| **Full toolchain loop** | ✅ PASS | One clean pass recorded in the final-QC artifacts; no architecture-boundary or contract stage is defined for this repository; CI is green at the reviewed head. |
| **Explicit reporting** | ✅ PASS | Commands and results recorded under `evidence/baseline/`, `evidence/qa-gates/`, `evidence/other/`, and `evidence/regression-testing/`. |

### 2.6 Summarize and Document

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Summarize changes** | ✅ PASS | Commit `bef7060` message and pull request #31. |
| **Design choices explained** | ✅ PASS | Spec `## Decisions` D1-D6 (approach, `qdx_probe.py` exclusion, `LOGGING` export, library-user behavior, import-test design, CI shell correction). |
| **Update supporting documents** | ✅ PASS | `CLAUDE.md` (`Runtime precondition` removed), `docs/README.md`, `docs/developer-tooling.md`. |
| **Provide next steps** | ✅ PASS | Spec `## Out of Scope` names the deferred items (`merge_tab.py` split, `qdx_probe.py`, Linux leg). |

---

## 3. Language-Specific Code Change Policy Compliance

### Section 3A: Python Code Change Policy Compliance (if applicable)

#### 3A.1 Tooling & Baseline

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Formatting with Black** | ✅ PASS | **Command:** `poetry run black --check .`<br>**Result:** 123 files unchanged (baseline 121; +2 new test files) |
| **Linting with Ruff** | ✅ PASS | **Command:** `poetry run ruff check --no-fix`<br>**Result:** all checks passed |
| **Type checking with Pyright** | ✅ PASS | **Command:** `poetry run pyright`<br>**Result:** 0 errors (strict mode) |
| **Testing with Pytest** | ✅ PASS | **Command:** `poetry run pytest -n auto` (through the launcher)<br>**Result:** 460 passed |

#### 3A.2 Python Design & Typing

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Strong typing** | ✅ PASS | Every new function is fully annotated. Production `Any`: `build_logging_config -> dict[str, Any]` and the `apply_config` seam type, with the justification comment at `config_logging.py` lines 115-116 (the standard library function accepts `dict[str, Any]`). Test `Any`: `_Recorder.calls: list[tuple[str, Any]]` and two `cast("dict[str, Any]", ...)` calls without a justification comment; non-blocking Minor in the code review. No suppression added: the scope check's filter of added lines for `# noqa` and `# type: ignore` prints nothing, confirmed by the reviewer's diff read. `tests/utilities/test_config_logging.py` reads `_ensure_dir` through `vars(config_logging)[...]` to avoid a private-usage report; this is not a `noqa` or `type: ignore` suppression (Nit in the code review). |
| **Dataclasses for value objects** | N/A | No value object added. |
| **Protocols/ABCs for interfaces** | N/A | Seams are `Callable` parameters; no multi-implementation interface is needed. |
| **Avoid utility classes** | ✅ PASS | Module-level functions only. |

#### 3A.3 Python Error Handling

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Specific exceptions** | ✅ PASS | No handler added. `OSError` and `ValueError` propagate unchanged from the seams. |
| **Logging over print** | ✅ PASS | No print added. |
| **Invariants at construction** | N/A | No class added. `LOGGING` immutability is maintained by deep copy and tested. |

---

## 4. Language-Specific Unit Test Policy Compliance

### Section 4A: Python Unit Test Policy Compliance (if applicable)

#### 4A.1 Framework and Scope

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Use Pytest** | ✅ PASS | Pytest with `monkeypatch`, an autouse fixture, and `pytest.mark.parametrize`. |
| **Coverage expectation** | ❌ FAIL | Repository-wide total from CI step `Enforce Python coverage thresholds`: `Line coverage 65.81% (threshold 64% from CLAUDE.md)`, `Branch coverage 44.68% (threshold 44% from CLAUDE.md)`, recorded in `## CI Cross-check` (pass). New code 100%. FAIL because four modified files are below the modified-file thresholds (section 1.2). |

#### 4A.2 Test Style and Structure

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Focused unit tests** | ✅ PASS | One behavior per test. |
| **Mocking sparingly** | ✅ PASS | Only the I/O and configuration seams are replaced; resolution and dictionary construction run as real code. |
| **Organization** | ✅ PASS | `tests/utilities/test_config_logging.py` mirrors `quicken_helper/utilities/config_logging.py`; the `main()` test is in `tests/gui_viewers/test_app.py`. `tests/test_import_side_effects.py` is a cross-package test at the `tests/` root with no single production counterpart; the spec declares it, it covers the whole `quicken_helper` package (whose package root maps to `tests/`), and it is not colocated with production code. Recorded as Info in the code review. |

#### 4A.3 Naming and Readability

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Naming conventions** | ✅ PASS | `test_<unit>_<behavior>` form throughout. |
| **Docstrings/comments** | ✅ PASS | Module docstrings in both new test files; docstrings on every test, helper, and stub method. |

#### 4A.4 Running the Toolchain

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Use Pytest** | ✅ PASS | **Command:** `poetry run pytest -n auto -m "not integration and not golden" --cov --cov-branch` (CI)<br>**Result:** 460 passed |
| **No Alternative Test Runners** | ✅ PASS | Only pytest. |

---

## 5. Test Coverage Detail

### `resolve_log_dir` / `default_log_dir` (6 cases)

| Test Name | Scenario Type | Lines Covered | Status |
|-----------|--------------|---------------|--------|
| `test_resolve_log_dir_explicit_argument_wins_over_environment` | Positive | 94-95 | ✅ |
| `test_resolve_log_dir_uses_environment_value_when_no_argument` | Edge Case | 94-100 | ✅ |
| `test_resolve_log_dir_falls_back_to_default_for_missing_or_blank_environment[absent]` | Negative | 94-101 | ✅ |
| `test_resolve_log_dir_falls_back_to_default_for_missing_or_blank_environment[empty]` | Negative | 94-101 | ✅ |
| `test_resolve_log_dir_falls_back_to_default_for_missing_or_blank_environment[whitespace]` | Edge Case | 94-101 | ✅ |
| `test_default_log_dir_is_logs_directory_beside_package` | Positive | 65-76 | ✅ |

**Coverage:** 100% of both functions.

### `build_logging_config`, `_ensure_dir`, `configure_logging` (7 tests)

| Test Name | Scenario Type | Lines Covered | Status |
|-----------|--------------|---------------|--------|
| `test_build_logging_config_sets_file_name_and_leaves_template_unchanged` | Positive | 104-119 | ✅ |
| `test_ensure_dir_calls_mkdir_with_parents_and_exist_ok` | Positive | 122-137 | ✅ |
| `test_configure_logging_creates_directory_before_applying_config` | Positive | 140-185 | ✅ |
| `test_configure_logging_is_idempotent` | State Transition | 176-177 | ✅ |
| `test_configure_logging_propagates_ensure_dir_error_and_retries` | Error Handling | 178-185 | ✅ |
| `test_configure_logging_propagates_apply_config_error_and_retries` | Error Handling | 178-185 | ✅ |
| `test_configure_logging_reads_os_environ_when_environ_is_none` | Positive | 178-185 | ✅ |

**Coverage:** `config_logging.py` 35/35 lines, 6/6 branches.

### `main()` and public names (2 tests) and import side effects (1 test)

| Test Name | Scenario Type | Lines Covered | Status |
|-----------|--------------|---------------|--------|
| `test_main_configures_logging_before_constructing_app` | Positive | `app.py` 143-168 | ✅ |
| `test_logging_names_are_importable` | Positive | `utilities/__init__.py` 1, 22 | ✅ |
| `test_importing_every_module_configures_no_logging` | Negative (regression) | every module body under `quicken_helper/` | ✅ |

**Not covered:** `app.py` line 172 (`__main__` guard call).

---

## 6. Test Execution Metrics

| Metric | Value | Status |
|--------|-------|--------|
| Total Tests | 460 | ✅ |
| Tests Passed | 460 (100%) | ✅ |
| Tests Failed | 0 | ✅ |
| Execution Time | 10.62s total (CI) | ✅ Fast |
| Average Time per Test | about 23ms | ✅ Fast |
| Discovery Time | not recorded | ✅ |
| Functions/Classes Tested | 8/8 new functions | ✅ |
| Test File Size | 285, 100, and 293 logical lines | ✅ PASS (at or below 800; none at or above 700) |
| Code Coverage (if applicable) | 65.81% lines, 44.68% branches | ✅ |

---

## 7. Code Quality Checks

**For Python:**

| Check | Command | Result | Status |
|-------|---------|--------|--------|
| Black Formatting | `poetry run black --check .` | 123 files unchanged | ✅ |
| Ruff Linting | `poetry run ruff check --no-fix` | All checks passed | ✅ |
| Pyright Type Checking | `poetry run pyright` | 0 errors, 0 warnings | ✅ |
| Pytest Tests | `poetry run pytest -n auto` | 460 passed | ✅ |

**Notes:**
No pre-existing failure. The test-cadence tier record (`evidence/baseline/test-cadence-tier.2026-12-02T18-35.md`) shows `TIER_CONFIG_MISSING` and the default `CURRENT` cadence; the full suite ran at the baseline and in final QA as required.

---

## CI Cross-check

| Check | Claimed outcome | Claimed figure | Head | Source |
|-------|-----------------|----------------|------|--------|
| Workflow lint | pass | N/A | bef706071c74ed6098bab79f2bc30c268c2ede6a | `gh pr checks 31`; `evidence/qa-gates/ci-run.2026-12-02T19-08.md`; CI run 46947480690 |
| quality-checks7 / Python 3.13 static | pass | Black 123 unchanged; Ruff 0; Pyright 0 errors | bef706071c74ed6098bab79f2bc30c268c2ede6a | `evidence/qa-gates/final-qc-python-static.2026-12-02T19-00.md`; `gh pr checks 31` |
| quality-checks7 / Code Quality & Tests (3.13) | pass | 460 passed; Line coverage 65.81% (threshold 64% from CLAUDE.md); Branch coverage 44.68% (threshold 44% from CLAUDE.md) | bef706071c74ed6098bab79f2bc30c268c2ede6a | `evidence/qa-gates/final-qc-pytest.2026-12-02T19-01.md`; `evidence/qa-gates/ci-run.2026-12-02T19-08.md` |
| Enforce Python coverage thresholds (step) | pass | line 65.81% >= 64%; branch 44.68% >= 44% | bef706071c74ed6098bab79f2bc30c268c2ede6a | `evidence/qa-gates/ci-run.2026-12-02T19-08.md` (log lines of run 46947480690) |
| CI full run | pass | N/A | bef706071c74ed6098bab79f2bc30c268c2ede6a | `gh pr checks 31` |
| CI Required Gate | pass | N/A | bef706071c74ed6098bab79f2bc30c268c2ede6a | `gh pr checks 31` |

---

## Evidence Location Compliance

- `git diff --name-only a3bd910..bef7060` lists 47 paths and none under `artifacts/` (reviewer scan). All feature evidence is under `.dev/active/0030-import-time-logging-configuration/evidence/<kind>/`.
- `validate_evidence_locations.py --root .` could not run: the repository has no `scripts/` directory. The manual diff scan replaces it. Verdict: PASS.

## Documentation Surface Check

`docs/documentation-estate/docs-profile.json` is absent on the branch head; the check is not applicable and produces no finding.

## Vendored Push-Down Exemptions

No `vendored-coverage-exemptions.json` beside the coverage output (`artifacts/python/` holds `coverage.json` and `lcov.info` only). `pyproject.toml`, `config/`, and `.push-down-manifest.json` are unchanged on the branch, so no coverage `omit` or `exclude` entry was added. The intersection of the 47 changed paths with the 706 manifest keys is empty (reviewer re-run), so the `CLAUDE.md` and `docs/` edits do not touch pushed-down files. Verdict: PASS.

## Other Workflow Rules

- `modified-workflow-needs-green-run`: triggered by `.github/workflows/ci.yml`; satisfied by CI run 46947480690 at the reviewed head (all five checks pass; the log shows the `Create output directories` step ran `mkdir -p artifacts/python`).
- Tier classification: `quality-tiers.yml` is absent; not applicable.

---

## 8. Gaps and Exceptions

### Identified Gaps

- Blocking: four modified production files are below the governing modified-file coverage thresholds (64% line, 44% branch): `quicken_helper/controllers/data_session.py` 55.77% / 0.00%, `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py` 14.13% / 0.00%, `quicken_helper/gui_viewers/merge_tab.py` 58.57% / 30.51%, `quicken_helper/gui_viewers/probe_tab.py` 17.69% / 0.00%. Each was below the thresholds at the baseline; the branch only removes lines.
- Blocking: `quicken_helper/gui_viewers/merge_tab.py` is a modified covered file above 800 lines (993) with no `config/file-size-baseline.json` entry. Adding an entry is itself a blocking condition under the review rules, and splitting the file is out of scope in spec `## Out of Scope`, so resolution needs an owner decision.
- Non-blocking: `evidence/qa-gates/ci-run.2026-12-02T19-08.md` and the AC13 and US7 check-offs in `spec.md` and `user-story.md` are in the working tree and not committed at the reviewed head.

### Approved Exceptions

**None.** No exception is recorded in the feature folder for the modified-file thresholds or for `merge_tab.py`.

### Removed/Skipped Tests

**None.** No test was removed or skipped.

---

## 9. Summary of Changes

The change moves logging configuration from import time in six modules to one idempotent `configure_logging()` call from the GUI entry point. The log directory is resolved independently of the working directory and created when absent, so the CI and documentation `logs/` workarounds are removed.

---

## 10. Compliance Verdict

### Overall Status: ❌ NON-COMPLIANT

The implementation, tests, repository-wide coverage, and CI evidence are complete and consistent. Two policy conditions on modified legacy files are not met: four modified files are below the modified-file coverage thresholds, and `merge_tab.py` exceeds the hard file-size limit with no baseline entry. Both conditions existed before the branch, and the branch made neither condition worse. All required baseline, QA, and coverage-comparison artifacts are present.

---

### Policy-by-Policy Summary

#### General Code Change Policy (Section 2)
- ✅ Before Making Changes: issue, spec, user story, research, plan, and preflight present
- ✅ Design Principles: pure functions plus two injected seams
- ❌ Module & File Structure: `merge_tab.py` 993 lines, modified, no baseline entry
- ✅ Naming, Docs, Comments: Google-style docstrings; rationale comments
- ✅ Toolchain Execution: one clean pass; CI green
- ✅ Summarize & Document: decisions D1-D6; documentation updated

#### Language-Specific Code Change Policy (Section 3)

**For Python:**
- ✅ Tooling & Baseline: Black, Ruff, Pyright clean
- ✅ Python Design & Typing: fully annotated; production `Any` justified; no suppression
- ✅ Error Handling: seam errors propagate unchanged

#### General Unit Test Policy (Section 1)
- ✅ Core Principles: independent, isolated under `-n auto`, deterministic
- ❌ Coverage & Scenarios: new code 100%; four modified files below the thresholds
- ✅ Test Structure: AAA; assertion messages
- ✅ External Dependencies: no temporary files; no filesystem writes
- ✅ Policy Audit: this document

#### Language-Specific Unit Test Policy (Section 4)

**For Python:**
- ❌ Framework & Scope: pytest; modified-file thresholds not met
- ✅ Test Style & Structure: one behavior per test
- ✅ Naming & Readability: descriptive names and docstrings
- ✅ Toolchain: pytest only

---

### Metrics Summary

- ✅ 460/460 tests passing (100%)
- ✅ 8/8 new functions tested
- ✅ 65.81% line coverage, 44.68% branch coverage (thresholds 64% and 44% from `CLAUDE.md`)
- ❌ Modified-file thresholds: 4 of 8 modified production files below 64% line or 44% branch
- ❌ File size: `merge_tab.py` 993 lines without a baseline entry
- ✅ All code quality checks passing locally and in CI
- ✅ Test execution time: 10.62 seconds in CI

---

### Recommendation

**Needs revision**

1. Raise `data_session.py`, `qif_file_parser_emitter.py`, `merge_tab.py`, and `probe_tab.py` to at least 64% line and 44% branch coverage with new tests, without growing `tests/gui_viewers/test_merge_tab.py` (1201 lines) above its current size.
2. Obtain an owner decision for `merge_tab.py` above 800 lines: authorize a `config/file-size-baseline.json` entry at 993 lines, or authorize a split that the spec currently places out of scope.
3. Commit `evidence/qa-gates/ci-run.2026-12-02T19-08.md`, the AC13 and US7 check-offs, and the review records.

---

## Appendix A: Test Inventory

- `tests/utilities/test_config_logging.py::test_resolve_log_dir_explicit_argument_wins_over_environment`
- `tests/utilities/test_config_logging.py::test_resolve_log_dir_uses_environment_value_when_no_argument`
- `tests/utilities/test_config_logging.py::test_resolve_log_dir_falls_back_to_default_for_missing_or_blank_environment` (3 cases)
- `tests/utilities/test_config_logging.py::test_default_log_dir_is_logs_directory_beside_package`
- `tests/utilities/test_config_logging.py::test_build_logging_config_sets_file_name_and_leaves_template_unchanged`
- `tests/utilities/test_config_logging.py::test_configure_logging_creates_directory_before_applying_config`
- `tests/utilities/test_config_logging.py::test_ensure_dir_calls_mkdir_with_parents_and_exist_ok`
- `tests/utilities/test_config_logging.py::test_configure_logging_is_idempotent`
- `tests/utilities/test_config_logging.py::test_configure_logging_propagates_ensure_dir_error_and_retries`
- `tests/utilities/test_config_logging.py::test_configure_logging_propagates_apply_config_error_and_retries`
- `tests/utilities/test_config_logging.py::test_configure_logging_reads_os_environ_when_environ_is_none`
- `tests/utilities/test_config_logging.py::test_logging_names_are_importable`
- `tests/test_import_side_effects.py::test_importing_every_module_configures_no_logging`
- `tests/gui_viewers/test_app.py::test_main_configures_logging_before_constructing_app`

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
gh pr checks 31 -R drmoisan/quicken_helper
git diff origin/main...bef706071c74ed6098bab79f2bc30c268c2ede6a -- quicken_helper tests .github CLAUDE.md docs
git diff --name-only origin/main...bef7060
git show bef7060:<path>   # logical line counts via len(content.splitlines())
```

---

**Audit Completed By:** feature-review agent  
**Audit Date:** 2026-12-02  
**Policy Version:** Current (as of audit date)
