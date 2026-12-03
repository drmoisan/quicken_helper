# Policy Compliance Audit: Phase 12.3 Typed Pipeline and Default Conversion Pipeline (Issue #42)

---

**Audit Date:** 2026-12-03  
**Code Under Test:** merge base `5d3556497d5d8f0f99818ed6a211a2f968269ecc` of the base branch `origin/main` and reviewed head `7094e272fe4b5d7b09a0ff3a2a0af11aac8a93f9` (branch `feature/phase-12-configurable-pipelines-42`, pull request #43); the diff between them lists the changed files  
**Review Type:** First review

**Coverage Metrics by Language:**

| Language | Files Changed | Tests | Test Result | Baseline Coverage | Post-Change Coverage | New Code Coverage |
|----------|--------------|-------|-------------|-------------------|---------------------|-------------------|
| Python (`.py`) | 9 files (2 production added, 0 production modified; 6 test files added, 1 test helper modified) | 1177 tests (1014 at the `Phase 0 baseline`) | ✅ 1177 pass, 0 fail | 94.51% lines (4204/4448), 91.58% branches (1229/1342) | 95.36% lines (4422/4637), 92.85% branches (1285/1384) PASS: `pipeline.py` 100.00% / 100.00% (new), `conversion_pipeline.py` 100.00% / 100.00% (new); no existing production file modified; no existing file lost coverage against the `Phase 0 baseline` | 100% lines (189/189 statements of the two new modules covered; 42/42 branches) |
| TOML / lock / ignore (`pyproject.toml`, `poetry.lock`, `.gitignore`) | 3 files | N/A | N/A (dependency and ignore configuration) | N/A | N/A | N/A |
| Markdown (feature folder, `.dev/potential/promoted/`) | 40 files | N/A | N/A (documentation and evidence) | N/A | N/A | N/A |

### Coverage Evidence Checklist

- TypeScript baseline coverage artifact: N/A - out of scope (no TypeScript file in the branch diff)
- TypeScript post-change coverage artifact: N/A - out of scope (no TypeScript file in the branch diff)
- PowerShell baseline coverage artifact: N/A - out of scope (no PowerShell file in the branch diff)
- PowerShell post-change coverage artifact: N/A - out of scope (no PowerShell file in the branch diff)
- Python baseline coverage artifact: `.dev/active/0042-phase-12-configurable-pipelines/evidence/baseline/pytest-coverage-baseline.2026-12-03T04-55.md`
- Python post-change coverage artifact: `.dev/active/0042-phase-12-configurable-pipelines/evidence/qa-gates/final-qc-pytest.2026-12-03T05-37.md` (full suite with coverage; reviewer cross-read of `artifacts/python/coverage.json`, written by that run: totals 4422/4637 lines and 1285/1384 branches; `pipeline.py` 95/95 and 26/26, `conversion_pipeline.py` 94/94 and 16/16, `missing_lines` empty for both)
- Per-language comparison summary: `.dev/active/0042-phase-12-configurable-pipelines/evidence/qa-gates/coverage-per-file.2026-12-03T05-38.md` and section 1.2.1 below

Baseline coverage is read from the plan's `Phase 0 baseline` artifact, one run of the language's gate.

**CI-proven checks:** Format, lint, and type-check results are read from the final-QA artifacts and CI run 47044802103 at the reviewed head and are not re-run during the review. Each CI check the review relies on is recorded in `## CI Cross-check`.

---

## Executive Summary

The branch adds `quicken_helper/controllers/pipeline.py` (`StepRole`, `StepFunction`, `PipelineStep`, the configuration error hierarchy under `PipelineConfigurationError(ValueError)`, `PipelineStepError`, `step_registry`, `Pipeline`, `build_pipeline`) and `quicken_helper/controllers/conversion_pipeline.py` (`ConversionRequest`, `ConversionContext`, the default loader and writer, the two pure filter steps, `conversion_step_registry`, `default_conversion_pipeline`, `run_conversion_pipeline`). It adds five unit and property test modules under `tests/controllers/`, a differential parity test under `tests/gui_viewers/`, additive members in the test helper `tests/gui_viewers/headless_tk.py`, the development dependency `hypothesis` in `pyproject.toml` and `poetry.lock`, the line `/.hypothesis/` in `.gitignore`, the feature records, and the move of the promotion record to `.dev/potential/promoted/` (`git diff --name-status 5d35564..7094e27`, reviewer run). No existing production file and no file under `quicken_helper/gui_viewers/` or `.github/` is changed.

**Policy documents evaluated:**
- ✅ `.claude/rules/general-code-change.md`
- ✅ `.claude/rules/general-unit-test.md`
- ✅ `.claude/rules/quality-tiers.md` (not adopted: `quality-tiers.yml` is absent on the base and the head; tier classification not applicable)
- ✅ `.claude/rules/self-explanatory-code-commenting.md`
- ✅ `.claude/rules/tonality.md`

**Language-specific policies evaluated:**
- ✅ `.claude/rules/python.md` + `.claude/rules/python-suppressions.md`
- N/A `.claude/rules/powershell.md` (no PowerShell file in the branch diff)
- N/A Bash: shfmt + shellcheck + bats (no `.sh` or `.bats` file in the branch diff)

Toolchain results: the final QA loop records Black (174 files unchanged), Ruff (all checks passed), Pyright strict (0 errors), and `poetry check --lock` (exit 0) in one pass, and the full pytest suite with 1177 passed. Repository-wide coverage is 95.36% line and 92.85% branch (Phase 0: 94.51% and 91.58%). CI run 47044802103 at the reviewed head passes all five checks; the reviewer confirmed this with `gh run view 47044802103 --json headSha,conclusion,status,jobs` (`headSha` equal to the reviewed head, conclusion `success`, five jobs `success`) and `gh pr view 43 --json headRefOid`, and read the log lines `1177 passed in 22.94s`, `Line coverage 95.36% (threshold 85% from CLAUDE.md)`, and `Branch coverage 92.85% (threshold 75% from CLAUDE.md)` from the run log.

No blocking finding. Non-blocking items are listed in section 8 and in `code-review.2026-12-03T05-49.md`.

**Temporary artifacts cleanup:**
- ✅ No temporary or one-time script was added to the repository; the coverage, static, and task-check helpers lived in the session scratch directory (`SCRATCH/issue-42-*.py`, `SCRATCH/issue-42-*.sh`).
- ✅ No ongoing tooling script was added.
- Scripts created during development: scratch-only; none in the branch diff.

---

## Rejected Scope Narrowing

None. The delegation prompt states that two production files are in scope and that both are new; the reviewer confirmed this against the branch diff, so the statement is factual and does not narrow the audit. The prompt lists items to verify in particular and context to assess (the `hypothesis` dependency, the `.gitignore` line, the absent production caller, the duplicated sequence, the `helpers.py` import, the test helper extension). The audit covers the full branch diff against `origin/main` (52 paths: 9 Python files, 3 configuration files, and 40 Markdown files including the renamed promotion record).

---

## 1. General Unit Test Policy Compliance

### 1.1 Core Principles

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Independence** - Tests run in any order | ✅ PASS | Each test builds its own reporter, token, registry, context, or fake loader and writer; the shared `PLAIN` registry in `test_pipeline.py` holds frozen steps without recording; `monkeypatch` is function-scoped. The suite passed under `-n auto` locally (1177) and in CI (1177). |
| **Isolation** - Each test targets single behavior | ✅ PASS | One behavior per test (one construction rule, one cancellation index, one writer route, one parity case). `pytest.mark.parametrize` covers rule cases, placements, selections, and matrix cases. |
| **Fast Execution** - Tests complete quickly | ✅ PASS | Full suite `1177 passed in 22.94s` in CI; final-QA duration 10 s. |
| **Determinism** - Consistent results | ✅ PASS | Every `@given` test carries `@settings(derandomize=True, database=None, deadline=None)` (nine of nine, reviewer read). No thread: the runner tests use `InlineExecutor`. Reviewer scan of the added lines under `tests/` and `quicken_helper/` for `sleep`, `threading`, `datetime.now`, `time.time`, `monotonic`, `perf_counter`, `tmp_path`, `tmpdir`, `tempfile`, `HYPOTHESIS_STORAGE`, `register_profile`, `ExampleDatabase`: no match. |
| **Readability & Maintainability** - Clear structure | ✅ PASS | Module docstrings state scope and seams; every test has a docstring; property tests state their property in the docstring; `# Arrange`, `# Act`, `# Assert` sections. The `RecordingReporter` helper is repeated in three new test files (Info finding in the code review). |

### 1.2 Coverage and Scenarios

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Baseline Coverage Documented** | ✅ PASS | **Baseline:** 94.51% lines, 91.58% branches; the two new modules have no pre-change run<br>**Command:** `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/ --cov=quicken_helper --cov-branch --cov-report=term-missing -rA`<br>**Artifact:** `evidence/baseline/pytest-coverage-baseline.2026-12-03T04-55.md`<br>**Timestamp:** 2026-12-03 04:55 |
| **No Coverage Regression** | ✅ PASS | **Post-change coverage:** 95.36% lines (4422/4637), 92.85% branches (1285/1384)<br>**Change:** +0.85% lines, +1.27% branches against the `Phase 0 baseline`<br>**Status:** `coverage-per-file.2026-12-03T05-38.md` `--compare-all phase0` compares 81 files, one changed (`convert_tab.py`, increased from 177/236 and 30/58 to 206/236 and 44/58 without an edit, through the parity test), `FAIL count: 0`. |
| **Changed Files Meet Thresholds** | ✅ PASS | **Post-change coverage:** reviewer read of `artifacts/python/coverage.json`: `pipeline.py` 95/95 lines, 26/26 branches; `conversion_pipeline.py` 94/94 lines, 16/16 branches; `missing_lines` empty.<br>**Thresholds:** 85% line, 75% branch (root `CLAUDE.md` `## Coverage Thresholds`, governing under the threshold precedence)<br>**Status:** both new files meet both thresholds; no existing production file is modified. |
| **New Code Coverage ≥90%** | ✅ PASS | 100% lines (189/189 statements of the two new modules; 42/42 branches). |
| **Comprehensive Coverage** | ✅ PASS | Every construction rule and the rule order (`test_pipeline.py`); every source and sink placement (24) and every ordered transform selection (16); cancellation before each step index, after the last step, and from a step; step error wrapping; `advance`, `finish`, and `start` reporter errors; `BaseException` pass-through; token identity and `None`; repeated runs; request validation per field; QFX, OFX, and QIF loader branches; parse error; all ten writer routes; both filter steps with and without options; default pipeline shape; reordered filters; load and write steps; default loader and writer end to end; cancellation inside the QIF parse; three `TaskRunner` outcomes; eleven parity cases and four negative controls. |
| **Positive Flows** - Valid inputs | ✅ PASS | `test_run_applies_every_ordered_selection`, `test_request_accepts_allowed_value`, `test_loader_reads_qif_records`, `test_run_returns_filtered_records_and_stats`, `test_task_runner_succeeds`, `test_convert_tab_and_pipeline_write_equal_text`. |
| **Negative Flows** - Invalid inputs | ✅ PASS | `test_construction_rule_violation` (21 cases), `test_pipeline_step_rejects_empty_name`, `test_pipeline_rejects_empty_name`, `test_step_registry_rejects_duplicate_names`, `test_request_rejects_value_outside_set`, `test_property_request_validation_names_first_undocumented_field`. |
| **Edge Cases** - Boundary conditions | ✅ PASS | Empty step list, empty selection, cancellation at index 0 and after the last advance, mixed-case `.OFX` suffix, `.txt` suffix as QIF, empty filter options, parse errors that do not stop the write. |
| **Error Handling** - Error paths | ✅ PASS | `PipelineStepError` with `__cause__` identity, reporter errors not wrapped, `BaseException` not wrapped, `start` error with no `finish`, writer failure through `TaskRunner` (`status="failed"`, `step_name == "write"`). |
| **Concurrency** - If applicable | ✅ PASS | Concurrency is represented deterministically: cancellation is triggered by a reporter hook or by a stream `read`, and `TaskRunner` runs over `InlineExecutor`. No real thread is used, as the determinism rules require. |
| **State Transitions** - If applicable | ✅ PASS | Context transitions per step (`dataclasses.replace`); the input context equals a deep copy after each filter step (unit and property tests); a pipeline holds no state between runs (`test_run_twice_returns_equal_results`). |

### 1.2.1 Per-Language Coverage Comparison

- Python (`.py`): Baseline: 94.51% lines / 91.58% branches (from the `Phase 0 baseline` artifact) -> Post-change: 95.36% lines / 92.85% branches. Change: +0.85% lines / +1.27% branches. New/changed-code coverage: 100% lines (189/189 statements of the two new modules covered; 42/42 branches). New files: `pipeline.py` 100.00% line and 100.00% branch; `conversion_pipeline.py` 100.00% line and 100.00% branch. Modified files: none in production; `convert_tab.py` is unchanged and its figures rose from 75.00% / 51.72% to 87.29% / 75.86% through the parity test; no existing file lost coverage (`--compare-all phase0` FAIL count 0). Governing thresholds: 85% line and 75% branch (root `CLAUDE.md` `## Coverage Thresholds` at the reviewed head). Disposition: PASS. Evidence: `evidence/baseline/pytest-coverage-baseline.2026-12-03T04-55.md`, `evidence/qa-gates/final-qc-pytest.2026-12-03T05-37.md`, `evidence/qa-gates/coverage-per-file.2026-12-03T05-38.md`, CI run 47044802103 step `Enforce Python coverage thresholds`.
- TypeScript, PowerShell, C#: zero changed files on the branch; no coverage verdict required.

### 1.3 Test Structure and Diagnostics

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Clear Failure Messages** | ✅ PASS | Event-list equality prints the full recorded list on failure; the parity test asserts `not [showerror calls]` with `boxes.calls` as message; `Path.open` replacement raises `AssertionError` naming an unexpected mode. |
| **Arrange-Act-Assert Pattern** | ✅ PASS | `# Arrange`, `# Act`, `# Assert` (or `# Act / Assert`) sections in every added test. |
| **Document Intent** | ✅ PASS | Descriptive names and a docstring on every added test; property docstrings begin with `Property:` and state the asserted property. |

### 1.4 External Dependencies and Environment

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Avoid External Dependencies** | ✅ PASS | Every read goes through monkeypatched `qif_loader.open_for_read` or `qfx_to_txns.open_for_read` (in-memory `io.StringIO`), every write through monkeypatched `qif_writer._open_for_write` or an in-memory `Path.open` replacement; `Path.exists` and `_is_existing_file` are patched. Paths are relative (`Path("in") / "bank.qif"`). `ofxparse` is replaced by an empty module through `monkeypatch.setitem(sys.modules, ...)`. |
| **Use Mocks/Stubs** | ✅ PASS | Fakes are patched at the module attribute the unit reads at call time (`qif_loader.load_transactions_with_stats`, `io_service.write_qif`, `io_service.write_csv`, `qif_writer.write_csv_exploded`, `qif_writer.write_csv_flat`, `helpers.filter_date_range`, `helpers.apply_multi_payee_filters`); `conversion_pipeline.py` imports those modules as modules for this reason (module docstring). |
| **Environment Stability** | ✅ PASS | Local and Windows CI runs report the same 1177 passes and totals. The Hypothesis tool cache `.hypothesis/` is ignored (`git check-ignore -v .hypothesis/constants` reports `.gitignore:22:/.hypothesis/`, reviewer run) and `git status --porcelain` lists no `.hypothesis` path (reviewer run). |

### 1.5 Policy Audit Requirement

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Pre-submission Review** | ✅ PASS | This document is the required policy audit for pull request #43 at the reviewed head. |

---

## 2. General Code Change Policy Compliance

### 2.1 Before Making Changes

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Clarify the objective** | ✅ PASS | `issue.md` (Work Mode `full-feature`), `spec.md` AC-1 to AC-34 with `## Scope Revisions`, `user-story.md`, research file `research/2026-12-03T04-10-phase-12-configurable-pipelines-research.md`. |
| **Read existing change plans** | ✅ PASS | `plan.2026-12-02T23-07.md`; preflight records `evidence/other/preflight-fixes.2026-12-03T04-42.md` and `04-50.md`. |
| **Document the plan** | ✅ PASS | Task checks P1-T1 to P3-T2, phase gates P1 to P3, final-QA artifacts, scope check, self-review, AC verification, deviation record. |

### 2.2 Design Principles

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Simplicity first** | ✅ PASS | One frozen step dataclass, one pipeline class with three private rule checks and one step wrapper, one builder; the conversion module is a request, a context, four plain functions, and a registry factory. No configuration format. |
| **Reusability** | ✅ PASS | `_first_repeated_name` is shared by `step_registry` and rule 2; the conversion reuses the existing loader, filter, and writer functions unchanged. |
| **Extensibility** | ✅ PASS | Steps are selected by name through a registry; the loader and writer are injectable keyword parameters; `Pipeline` is generic over the context type. |
| **Separation of concerns** | ✅ PASS | `pipeline.py` imports only the standard library and `quicken_helper.utilities.progress` (reviewer read of lines 40-52). The filter steps are pure; I/O occurs only in the injected loader and writer. No Tk state, widget logging, or message box in either module. |

### 2.3 Module & File Structure

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Cohesive modules** | ✅ PASS | One module for the generic pipeline, one for the conversion; six test files, each below 500 lines. |
| **At or below the 800-line hard limit** | ✅ PASS | Logical line counts at the reviewed head (reviewer run, `len(content.splitlines())`): `pipeline.py` 496, `conversion_pipeline.py` 395, `test_pipeline.py` 499, `test_pipeline_properties.py` 281, `test_conversion_pipeline.py` 305, `test_conversion_pipeline_run.py` 499, `test_conversion_pipeline_properties.py` 202, `test_convert_tab_pipeline_parity.py` 313, `headless_tk.py` 327. No covered file in the diff is at or above 700 lines. `config/file-size-baseline.json` is not in the diff. |
| **Public vs internal** | ✅ PASS | `_first_repeated_name`, `_check_unique_names`, `_check_required_roles`, `_check_role_positions`, `_run_step`, `_name`, `_steps`, `_transaction_record`, `_QFX_SUFFIXES` are private. Tests use only the public surface and module attributes. |
| **No circular dependencies** | ✅ PASS | `pipeline.py` depends on `utilities.progress` only; `conversion_pipeline.py` depends on `pipeline.py`, `io_service`, `qif_loader`, `gui_viewers.helpers`, and `legacy`; nothing imports the new modules. `quicken_helper/gui_viewers/__init__.py` imports `helpers` and `csv_profiles` only and exposes `App` lazily, so importing `helpers` loads no toolkit (reviewer read). |

### 2.4 Naming, Docs, and Comments

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Descriptive names** | ✅ PASS | `PipelineStep`, `StepOrderError`, `MissingRequiredStepError`, `build_pipeline`, `ConversionRequest`, `load_conversion_transactions`, `write_conversion_output`, `run_conversion_pipeline`. |
| **Docs/docstrings** | ✅ PASS | Module docstrings state purity, the I/O location, the absent production caller, and the duplicated Tk sequence; `Pipeline.run` states progress, cancellation, and wrapping semantics. Every class and function has a docstring. Three docstrings are shorter than the commenting rule's full form (Minor finding in the code review). |
| **Comment why, not what** | ✅ PASS | Intent comments above each loop and comprehension; decision comments above the writer dispatch, the suffix branch, the role-check order, and the `except OperationCancelledError: raise` ordering. |

### 2.5 After Making Changes - Toolchain Execution

| Requirement | Status | Evidence |
|------------|--------|----------|
| **1. Formatting** | ✅ PASS | **Command:** `env -u VIRTUAL_ENV poetry run black --check .`<br>**Result:** 174 files would be left unchanged (`final-qc-python-static.2026-12-03T05-36.md`); CI `quality-checks7 / Python 3.13 static` pass at the reviewed head |
| **2. Linting** | ✅ PASS | **Command:** `env -u VIRTUAL_ENV poetry run ruff check --no-fix`<br>**Result:** all checks passed, 0 findings |
| **3. Type checking** | ✅ PASS | **Command:** `env -u VIRTUAL_ENV poetry run pyright`<br>**Result:** 0 errors, 0 warnings (strict) |
| **4. Testing** | ✅ PASS | **Command:** `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/ --cov=quicken_helper --cov-branch --cov-report=term-missing -rA`<br>**Result:** 1177 passed, 0 failed |
| **Full toolchain loop** | ✅ PASS | One clean final-QA pass of the static stages and `poetry check --lock`, followed by the full suite (`final-qc-python-static.2026-12-03T05-36.md`, `final-qc-pytest.2026-12-03T05-37.md`). No architecture-boundary or contract stage is defined for this repository; CI is green at the reviewed head. |
| **Explicit reporting** | ✅ PASS | Commands and results recorded under `evidence/baseline/`, `evidence/regression-testing/`, `evidence/qa-gates/`, and `evidence/other/`. |

### 2.6 Summarize and Document

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Summarize changes** | ✅ PASS | Commit `7094e27` message; pull request #43 body (recorded in `evidence/other/pr-body.2026-12-03T05-46.md`). |
| **Design choices explained** | ✅ PASS | Spec `## Scope Revisions` (research revisions and orchestrator decisions D1 to D5); PR body "Architecture", "Backward Compatibility", and "Risks and Mitigations". |
| **Update supporting documents** | ✅ PASS | Deviation record `evidence/other/deviation-conversion-tests.2026-12-03T05-28.md` for the sixth test file; owner authorization record for `hypothesis`. |
| **Provide next steps** | ✅ PASS | `evidence/other/follow-ups.2026-12-03T05-39.md` (seven follow-ups, matching spec `## Follow-ups`). |

---

## 3. Language-Specific Code Change Policy Compliance

### Section 3A: Python Code Change Policy Compliance (if applicable)

#### 3A.1 Tooling & Baseline

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Formatting with Black** | ✅ PASS | **Command:** `poetry run black --check .`<br>**Result:** 174 files unchanged |
| **Linting with Ruff** | ✅ PASS | **Command:** `poetry run ruff check --no-fix`<br>**Result:** all checks passed |
| **Type checking with Pyright** | ✅ PASS | **Command:** `poetry run pyright`<br>**Result:** 0 errors (strict mode) |
| **Testing with Pytest** | ✅ PASS | **Command:** `poetry run pytest -n auto` (through the launcher)<br>**Result:** 1177 passed |

#### 3A.2 Python Design & Typing

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Strong typing** | ✅ PASS | PEP 695 generics (`PipelineStep[C]`, `Pipeline[C]`, `step_registry[C]`, `build_pipeline[C]`), `type` aliases for roles, step functions, loader, and writer; every function annotated. The one `Any` is `type TxnDict = dict[str, Any]`, commented as the heterogeneous record dictionaries the existing loaders, filters, and writers exchange (same alias as `convert_tab.py`). Reviewer scan of the added lines finds no `# noqa`, `# type: ignore`, `# pyright:`, or `# pragma`. |
| **Dataclasses for value objects** | ✅ PASS | `PipelineStep`, `ConversionRequest`, and `ConversionContext` are `@dataclass(frozen=True)`; invariants enforced in `__post_init__`. |
| **Protocols/ABCs for interfaces** | ✅ PASS | Step functions, loader, and writer are typed callables; the reporter uses the existing `ProgressReporter` protocol. |
| **Avoid utility classes** | ✅ PASS | Steps, loader, writer, and builders are functions; the classes carry state or invariants. |

#### 3A.3 Python Error Handling

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Specific exceptions** | ✅ PASS | Four configuration error types under `PipelineConfigurationError(ValueError)` with `step_name`; `PipelineStepError(Exception)` with `step_name` and `raise ... from error`; `ValueError` for invalid request values and empty names. The only broad handler is `except Exception` in `Pipeline._run_step`, which wraps with context and is preceded by `except OperationCancelledError: raise`; it is the documented step boundary (spec D4). |
| **Logging over print** | ✅ PASS | No print and no log statement added; no logging configuration at import. |
| **Invariants at construction** | ✅ PASS | Empty step and pipeline names, rules 2 to 4, and request option sets are checked at construction. |

---

## 4. Language-Specific Unit Test Policy Compliance

### Section 4A: Python Unit Test Policy Compliance (if applicable)

#### 4A.1 Framework and Scope

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Use Pytest** | ✅ PASS | Pytest with `pytest.mark.parametrize`, `monkeypatch`, and one function-scoped fixture (`parity_env`); `hypothesis` `@given` tests run under pytest. |
| **Coverage expectation** | ✅ PASS | Repository-wide total from CI step `Enforce Python coverage thresholds`: `Line coverage 95.36% (threshold 85% from CLAUDE.md)`, `Branch coverage 92.85% (threshold 75% from CLAUDE.md)`, recorded in `## CI Cross-check` (pass). |

#### 4A.2 Test Style and Structure

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Focused unit tests** | ✅ PASS | One behavior per test. |
| **Mocking sparingly** | ✅ PASS | Real parser, real filters, and real writers run in the parity test and in the end-to-end conversion tests; only the file seams are replaced. |
| **Organization** | ✅ PASS | `tests/controllers/test_pipeline*.py` mirror `controllers/pipeline.py`; `tests/controllers/test_conversion_pipeline*.py` mirror `controllers/conversion_pipeline.py`; the parity test is under `tests/gui_viewers/` so that `from headless_tk import ...` resolves (spec `## Constraints & Risks`). No test file is colocated with production code. |

#### 4A.3 Naming and Readability

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Naming conventions** | ✅ PASS | `test_<unit>_<behavior>` and `test_property_<property>` forms. |
| **Docstrings/comments** | ✅ PASS | Module docstrings in all new files; docstrings on every added test and helper; intent comments above comprehensions and loops. |

#### 4A.4 Running the Toolchain

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Use Pytest** | ✅ PASS | **Command:** `poetry run pytest -n auto -m "not integration and not golden" --cov --cov-branch` (CI)<br>**Result:** 1177 passed |
| **No Alternative Test Runners** | ✅ PASS | Only pytest. |

---

## 5. Test Coverage Detail

### Added and modified test modules

| Test Name | Scenario Type | Lines Covered | Status |
|-----------|--------------|---------------|--------|
| `tests/controllers/test_pipeline.py` (new, 499) | Unit: error hierarchy, empty names, step copy, 21 rule cases, rule order, registry, 24 placements, 16 selections, cancellation per index, error wrapping, reporter errors, `BaseException`, token forwarding, repeated runs | `pipeline.py` (95/95 lines, 26/26 branches, with the property tests) | ✅ |
| `tests/controllers/test_pipeline_properties.py` (new, 281) | Property: composition, construction against a rule-table oracle, unknown names in `build_pipeline`, registry with unique and repeated names | `pipeline.py` | ✅ |
| `tests/controllers/test_conversion_pipeline.py` (new, 305) | Unit: request allowed and invalid values, defaults, QFX/OFX and QIF loader branches, encoding and token forwarding, parse error, ten writer routes | `conversion_pipeline.py` request, loader, writer | ✅ |
| `tests/controllers/test_conversion_pipeline_run.py` (new, 499) | Unit: filter steps, option pass-through, default shape, reordered filters, load and write steps, runs, parse warnings, supplied pipeline, default end to end, parser cancellation, three `TaskRunner` outcomes | `conversion_pipeline.py` steps, registry, runner (94/94 lines, 16/16 branches overall) | ✅ |
| `tests/controllers/test_conversion_pipeline_properties.py` (new, 202) | Property: request validation, filter step equals helper and keeps input, empty options, filter commutation | `conversion_pipeline.py` | ✅ |
| `tests/gui_viewers/test_convert_tab_pipeline_parity.py` (new, 313) | Differential: eleven matrix cases against the real `ConvertTab.run_conversion`, four negative controls | both modules and `convert_tab.py` (read-only) | ✅ |
| `tests/gui_viewers/headless_tk.py` (modified, 327) | Test helper: additive stub members | N/A (test infrastructure) | ✅ |

**Coverage:** repository-wide 4422/4637 lines and 1285/1384 branches; every line and branch of the two new modules covered.

**Not covered:** none of the added production lines or branches.

---

## 6. Test Execution Metrics

| Metric | Value | Status |
|--------|-------|--------|
| Total Tests | 1177 | ✅ |
| Tests Passed | 1177 (100%) | ✅ |
| Tests Failed | 0 | ✅ |
| Execution Time | 22.94s total (CI) | ✅ Fast |
| Average Time per Test | about 19ms | ✅ Fast |
| Discovery Time | not recorded | ✅ |
| Functions/Classes Tested | every new function and class has a direct test | ✅ |
| Test File Size | 202 to 499 logical lines for the 7 changed test files | ✅ PASS (all below 500; none at or above 700) |
| Code Coverage (if applicable) | 95.36% lines, 92.85% branches | ✅ |

---

## 7. Code Quality Checks

**For Python:**

| Check | Command | Result | Status |
|-------|---------|--------|--------|
| Black Formatting | `poetry run black --check .` | 174 files unchanged | ✅ |
| Ruff Linting | `poetry run ruff check --no-fix` | All checks passed | ✅ |
| Pyright Type Checking | `poetry run pyright` | 0 errors, 0 warnings | ✅ |
| Lock consistency | `poetry check --lock` | exit 0 | ✅ |
| Pytest Tests | `poetry run pytest -n auto` | 1177 passed | ✅ |

**Notes:**
No pre-existing failure. The test-cadence tier is `CURRENT` (`evidence/baseline/test-cadence-tier.2026-12-03T04-21.md`).

---

## CI Cross-check

| Check | Claimed outcome | Claimed figure | Head | Source |
|-------|-----------------|----------------|------|--------|
| Workflow lint | pass | N/A | 7094e272fe4b5d7b09a0ff3a2a0af11aac8a93f9 | `gh run view 47044802103 --json jobs`; `evidence/qa-gates/ci-run.2026-12-03T05-46.md` |
| quality-checks7 / Python 3.13 static | pass | Black 174 unchanged; Ruff 0; Pyright 0 errors | 7094e272fe4b5d7b09a0ff3a2a0af11aac8a93f9 | `evidence/qa-gates/final-qc-python-static.2026-12-03T05-36.md`; run log lines `174 files would be left unchanged.`, `All checks passed!`, `0 errors, 0 warnings, 0 informations` |
| quality-checks7 / Code Quality & Tests (3.13) | pass | 1177 passed; Line coverage 95.36% (threshold 85% from CLAUDE.md); Branch coverage 92.85% (threshold 75% from CLAUDE.md) | 7094e272fe4b5d7b09a0ff3a2a0af11aac8a93f9 | `evidence/qa-gates/final-qc-pytest.2026-12-03T05-37.md`; `evidence/qa-gates/ci-run.2026-12-03T05-46.md`; reviewer read of the run log |
| Enforce Python coverage thresholds (step) | pass | line 95.36% >= 85%; branch 92.85% >= 75% | 7094e272fe4b5d7b09a0ff3a2a0af11aac8a93f9 | log lines of run 47044802103 (reviewer `gh run view --log`) |
| CI full run | pass | N/A | 7094e272fe4b5d7b09a0ff3a2a0af11aac8a93f9 | `gh run view 47044802103 --json jobs` |
| CI Required Gate | pass | N/A | 7094e272fe4b5d7b09a0ff3a2a0af11aac8a93f9 | `gh run view 47044802103 --json jobs` |

The PR head reported by `gh pr view 43 --json headRefOid` is `7094e272fe4b5d7b09a0ff3a2a0af11aac8a93f9`, equal to the reviewed head from `git log -1` of the branch, and `gh run view 47044802103 --json headSha,conclusion` reports the same head with conclusion `success`.

---

## Evidence Location Compliance

- `git diff --name-only 5d35564..7094e27` lists 52 paths and none under `artifacts/baselines/`, `artifacts/qa/`, `artifacts/evidence/`, or `artifacts/coverage/` (reviewer scan; no path under `artifacts/` at all). All feature evidence is under `.dev/active/0042-phase-12-configurable-pipelines/evidence/<kind>/`.
- The uncommitted records `evidence/qa-gates/ci-run.2026-12-03T05-46.md` and `evidence/other/pr-body.2026-12-03T05-46.md` are at canonical locations.
- `validate_evidence_locations.py --root .` could not run: the repository has no `scripts/` directory. The manual diff scan replaces it. Verdict: PASS.

## Documentation Surface Check

`docs/documentation-estate/docs-profile.json` is absent on the branch head; the check is not applicable and produces no finding.

## Vendored Push-Down Exemptions

No `vendored-coverage-exemptions.json` beside the coverage output (`artifacts/python/` holds `coverage.json` and `lcov.info`). `.push-down-manifest.json` is not in the branch diff. The `pyproject.toml` diff is one added line in `[tool.poetry.group.dev.dependencies]` (`hypothesis = "^6.170.27"`); no `omit` or `exclude` entry is added. Verdict: PASS.

## Dependency Change

- `pyproject.toml`: one added line, `hypothesis = "^6.170.27"`, in the development group. No other constraint changes; no runtime dependency is added (reviewer diff).
- `poetry.lock`: the only removed line is the old `content-hash`; the added blocks are `[[package]] hypothesis 6.170.27` (`groups = ["dev"]`, dependency `sortedcontainers >=2.1.0,<3.0.0`) and `[[package]] sortedcontainers 2.4.0` (`groups = ["dev"]`), and the new `content-hash`. No existing locked version changes (reviewer diff with file-hash lines filtered).
- Authorization: `evidence/other/owner-authorization-hypothesis.2026-12-03T04-29.md` records the owner text "Install what you need" received by the coordinating session and the coordinator's interpretation, limited to the development group; spec version 1.1 records the scope revision. The reviewer accepts the record as the authorization of an added dependency that `python.md` requires; the reviewer cannot verify the owner's turn independently.
- `.gitignore`: one added line, `/.hypothesis/`, root-anchored, beside `/.pytest_cache/`. Verdict: PASS.

## Other Workflow Rules

- `modified-workflow-needs-green-run`: not triggered; no workflow file is in the branch diff.
- Tier classification: `quality-tiers.yml` is absent; not applicable.
- Standing instructions: `CLAUDE.md` and `AGENTS.md` are not in the branch diff.
- Owner directives: the delegation carries no `Owner directives:` block; no decision is recorded.

---

## 8. Gaps and Exceptions

### Identified Gaps

- None blocking.
- Non-blocking: the working tree holds uncommitted records at the reviewed head: `evidence/qa-gates/ci-run.2026-12-03T05-46.md`, `evidence/other/pr-body.2026-12-03T05-46.md`, the AC-30 and AC-31 check-offs in `spec.md`, and the two matching check-offs in `user-story.md` (reviewer `git diff`; only checkbox state changes). Commit these with the review artifacts and confirm CI on the resulting head.
- Non-blocking: the PR body states that the property tests are "configured with `derandomize=True` and `database=None`"; every `@given` test also sets `deadline=None`. Accuracy only (Info finding in the code review).
- Non-blocking: design, documentation, and test observations (role not validated at run time, short docstrings on three production callables, repeated `RecordingReporter`, three files within five lines of the 500-line guidance tier) are recorded in `code-review.2026-12-03T05-49.md`.

### Approved Exceptions

- Duplicated conversion sequence in `ConvertTab.run_conversion` and the default pipeline: specified (spec `## Overview`, `## Constraints & Risks`), stated in both module docstrings and the PR body, and guarded by the differential parity test with four negative controls.
- `conversion_pipeline.py` imports `quicken_helper.gui_viewers.helpers`: decision D2; `helpers.py` and the package `__init__` load no toolkit; relocation is follow-up 5.
- The `hypothesis` development dependency and `sortedcontainers` transitive dependency: owner-authorized (record above).
- The sixth test file `tests/controllers/test_conversion_pipeline_run.py`: test-file size contingency of the plan, recorded in `evidence/other/deviation-conversion-tests.2026-12-03T05-28.md`.
- No baseline entry, suppression, or coverage exclusion was added.

### Removed/Skipped Tests

- None removed and none skipped. The only modified test file is the helper `headless_tk.py`; its diff adds members and replaces three docstring lines and the `ttk_names` tuple line, removing no member. The three dependent modules passed 58 tests before and after the edit (`evidence/qa-gates/headless-helper-control.2026-12-03T05-31.md`).

---

## 9. Summary of Changes

The branch introduces a generic, validated pipeline of named steps with step-level progress, cancellation, and step-named errors, and expresses the QIF conversion flow as its default pipeline over the existing loaders, filters, and writers. The Tk interface is unchanged; the pipeline has no production caller until the sidecar exists.

---

## 10. Compliance Verdict

### Overall Status: ✅ COMPLIANT

Both new production files are typed under Pyright strict, documented, and covered at 100% line and branch; no existing production file changes; the tests are deterministic, start no thread, use no temporary file or suppression, and are placed in the mirrored test tree; the dependency change is limited to the authorized development dependency; and CI is green at the reviewed head.

---

### Policy-by-Policy Summary

#### General Code Change Policy (Section 2)
- ✅ Before Making Changes: issue, spec with scope revisions, user story, research, plan, and preflight present
- ✅ Design Principles: small generic pipeline; conversion reuses existing functions unchanged
- ✅ Module & File Structure: all changed files at or below 499 lines
- ✅ Naming, Docs, Comments: module, class, and function docstrings; intent comments on loops and branches
- ✅ Toolchain Execution: clean single pass; CI green
- ✅ Summarize & Document: follow-ups, deviation, and authorization recorded

#### Language-Specific Code Change Policy (Section 3)

**For Python:**
- ✅ Tooling & Baseline: Black, Ruff, Pyright clean
- ✅ Python Design & Typing: PEP 695 generics; frozen dataclasses; one commented `Any` alias; no suppression
- ✅ Error Handling: cancellation re-raised ahead of the step boundary handler; specific configuration errors

#### General Unit Test Policy (Section 1)
- ✅ Core Principles: independent, isolated, deterministic
- ✅ Coverage & Scenarios: 95.36% / 92.85%; both new files at 100% / 100%
- ✅ Test Structure: AAA; event-sequence and identity assertions
- ✅ External Dependencies: in-memory seams; no temporary files
- ✅ Policy Audit: this document

#### Language-Specific Unit Test Policy (Section 4)

**For Python:**
- ✅ Framework & Scope: pytest with hypothesis; thresholds met
- ✅ Test Style & Structure: one behavior per test
- ✅ Naming & Readability: descriptive names and docstrings
- ✅ Toolchain: pytest only

---

### Metrics Summary

- ✅ 1177/1177 tests passing (100%)
- ✅ 95.36% line coverage, 92.85% branch coverage (thresholds 85% and 75% from `CLAUDE.md`)
- ✅ New production files at 100% line and branch; no existing file lost coverage
- ✅ File size: largest changed file 499 logical lines
- ✅ All code quality checks passing locally and in CI
- ✅ Test execution time: 22.94 seconds in CI

---

### Recommendation

**Approve**

1. Commit `evidence/qa-gates/ci-run.2026-12-03T05-46.md`, `evidence/other/pr-body.2026-12-03T05-46.md`, the AC-30 and AC-31 check-offs, the two user-story check-offs, and these review records, and confirm CI on the resulting head.
2. Optionally add `deadline=None` to the PR body sentence on the property-test settings.

---

## Appendix A: Test Inventory

- Added (6): `tests/controllers/test_pipeline.py`, `tests/controllers/test_pipeline_properties.py`, `tests/controllers/test_conversion_pipeline.py`, `tests/controllers/test_conversion_pipeline_run.py`, `tests/controllers/test_conversion_pipeline_properties.py`, `tests/gui_viewers/test_convert_tab_pipeline_parity.py`
- Modified (1): `tests/gui_viewers/headless_tk.py` (test helper)

---

## Appendix B: Toolchain Commands Reference

**For Python:**
```bash
env -u VIRTUAL_ENV poetry run black --check .
env -u VIRTUAL_ENV poetry run ruff check --no-fix
env -u VIRTUAL_ENV poetry run pyright
env -u VIRTUAL_ENV poetry check --lock
sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov=quicken_helper --cov-branch --cov-report=term-missing
```

**Reviewer verification commands:**
```bash
gh run view 47044802103 --repo drmoisan/quicken_helper --json headSha,conclusion,status,jobs
gh run view 47044802103 --repo drmoisan/quicken_helper --log   # test count, static results, coverage step lines
gh pr view 43 --repo drmoisan/quicken_helper --json headRefOid,baseRefName,state,body
gh repo view drmoisan/quicken_helper --json defaultBranchRef
git diff --name-status 5d3556497d5d8f0f99818ed6a211a2f968269ecc..HEAD
git diff 5d35564..HEAD -- quicken_helper tests pyproject.toml | grep -nE '^\+.*(noqa|type: ignore|pyright: ignore|pragma|sleep|threading|tmp_path|tmpdir|tempfile|time\.time|datetime\.now|perf_counter|monotonic|omit|exclude|HYPOTHESIS_STORAGE|register_profile|ExampleDatabase|print\()'
git diff 5d35564..HEAD -- poetry.lock | grep -E '^[-+]' | grep -v 'file = '
git check-ignore -v .hypothesis/constants; git status --porcelain
python -I -c "<read totals, per-file summaries, and missing_lines of artifacts/python/coverage.json; count logical lines>"
```

---

**Audit Completed By:** feature-review agent  
**Audit Date:** 2026-12-03  
**Policy Version:** Current (as of audit date)
