# Policy Compliance Audit: Desktop Python Sidecar (Issue #47)

---

**Audit Date:** 2026-12-03  
**Code Under Test:** merge base `546ad3f8868960b70dd6f9c2e13b0fa4118bde58` of the base branch `epic/gui-modernization-integration` and reviewed head `a92df6e53151910d182acc4ea72f638ea6495895` (branch `feature/desktop-python-sidecar-47`, pull request #52); the diff between them lists the changed files  
**Review Type:** First review

**Coverage Metrics by Language:**

| Language | Files Changed | Tests | Test Result | Baseline Coverage | Post-Change Coverage | New Code Coverage |
|----------|--------------|-------|-------------|-------------------|---------------------|-------------------|
| Python (`.py`) | 22 files (9 production added, 1 production modified; 11 test-tree files added, 1 test file modified) | 1465 tests (1177 at the `Phase 0 baseline`) | ✅ 1465 pass, 0 fail | 95.36% lines (4422/4637), 92.85% branches (1285/1384) | 96.04% lines (5211/5426), 93.50% branches (1423/1522) PASS: each of the nine new `quicken_helper/sidecar/` modules 100.00% / 100.00%; modified `excel_transaction.py` 100.00% / 100.00% (93/93, 38/38; Phase 0 90/90, 38/38); no existing file lost coverage against the `Phase 0 baseline` | 100% lines (879/879 statements of the ten new or modified production files covered; 176/176 branches) |
| JSON (`contracts/sidecar-protocol/v1/`) | 75 files (21 schemas, 54 examples) | validated by `tests/sidecar/test_sidecar_contract.py` | ✅ pass | N/A | N/A | N/A (data contract, not executable code) |
| TOML / lock (`pyproject.toml`, `poetry.lock`) | 2 files | N/A | N/A (dependency configuration) | N/A | N/A | N/A |
| Markdown (feature folder) | 37 files | N/A | N/A (documentation and evidence) | N/A | N/A | N/A |

### Coverage Evidence Checklist

- TypeScript baseline coverage artifact: N/A - out of scope (no TypeScript file in the branch diff)
- TypeScript post-change coverage artifact: N/A - out of scope (no TypeScript file in the branch diff)
- PowerShell baseline coverage artifact: N/A - out of scope (no PowerShell file in the branch diff)
- PowerShell post-change coverage artifact: N/A - out of scope (no PowerShell file in the branch diff)
- Python baseline coverage artifact: `.dev/active/0047-desktop-python-sidecar/evidence/baseline/pytest-coverage-baseline.2026-12-03T07-34.md`
- Python post-change coverage artifact: `.dev/active/0047-desktop-python-sidecar/evidence/qa-gates/final-qc-pytest.2026-12-03T08-24.md` (full suite with coverage; reviewer cross-read of `artifacts/python/coverage.json`, written by that run at 08:24 UTC per `artifacts/test-execution/run-scope.pytest.json` `scope: full`: totals 5211/5426 lines and 1423/1522 branches; per-file figures listed in section 1.2.1)
- Per-language comparison summary: `.dev/active/0047-desktop-python-sidecar/evidence/qa-gates/coverage-per-file.2026-12-03T08-24.md` and section 1.2.1 below

Baseline coverage is read from the plan's `Phase 0 baseline` artifact, one run of the language's gate.

**CI-proven checks:** Format, lint, and type-check results are read from the final-QA artifacts and CI run 47067686935 at the reviewed head and are not re-run during the review. Each CI check the review relies on is recorded in `## CI Cross-check`.

---

## Executive Summary

The branch adds the package `quicken_helper/sidecar/` (`__init__.py`, `__main__.py`, `framing.py`, `dispatcher.py`, `tasks.py`, `context.py`, `payloads.py`, `handlers_session.py`, `handlers_match.py`), the protocol v1 contract under `contracts/sidecar-protocol/v1/` (envelope, errors, and common schemas, 16 method schemas, 2 notification schemas, 54 examples), the field `ExcelTransaction.txn_id` (`compare=False`) set from `group.gid` in both builders of `quicken_helper/data_model/excel/excel_transaction.py`, eleven files under `tests/sidecar/`, three tests appended to `tests/data_model/excel/test_excel_transaction.py`, the development dependency `jsonschema` in `pyproject.toml` and `poetry.lock`, and the feature records (`git diff --name-status 546ad3f..a92df6e`, reviewer run; 136 paths). No file under `quicken_helper/gui_viewers/`, `quicken_helper/controllers/`, `tests/gui_viewers/`, `tests/controllers/`, `.github/`, or `config/` is changed (reviewer `git diff --name-only`).

**Policy documents evaluated:**
- ✅ `.claude/rules/general-code-change.md`
- ✅ `.claude/rules/general-unit-test.md`
- ✅ `.claude/rules/quality-tiers.md` (not adopted: `quality-tiers.yml` is absent on the head; tier classification not applicable)
- ✅ `.claude/rules/self-explanatory-code-commenting.md`
- ✅ `.claude/rules/tonality.md`
- ✅ `.dev/epics/gui-modernization/epic.md` `## Owner Constraints (binding on every child)` and decisions D1 to D5, D9

**Language-specific policies evaluated:**
- ✅ `.claude/rules/python.md` + `.claude/rules/python-suppressions.md`
- N/A `.claude/rules/powershell.md` (no PowerShell file in the branch diff)
- N/A `.claude/rules/typescript.md` (no TypeScript file in the branch diff)
- N/A Bash: shfmt + shellcheck + bats (no `.sh` or `.bats` file in the branch diff)

Toolchain results: the final QA loop records Black (194 files unchanged), Ruff (all checks passed), Pyright strict (0 errors), and `poetry check --lock` (exit 0) in one pass, and the full pytest suite with 1465 passed. Repository-wide coverage is 96.04% line and 93.50% branch (Phase 0: 95.36% and 92.85%). CI run 47067686935 at the reviewed head passes all six checks; the reviewer confirmed this with `gh pr checks 52` and `gh pr view 52 --json headRefOid,baseRefName,state` (`headRefOid` equal to the reviewed head, base `epic/gui-modernization-integration`), and read the log lines `1465 passed in 18.93s`, `Line coverage 96.04% (threshold 85% from CLAUDE.md)`, and `Branch coverage 93.50% (threshold 75% from CLAUDE.md)` from the test job log.

No blocking finding. Non-blocking items are listed in section 8 and in `code-review.2026-12-03T08-37.md`.

**Temporary artifacts cleanup:**
- ✅ No temporary or one-time script was added to the repository; the coverage, lock-diff, import-lister, contract-generator, and task-check helpers lived in the session scratch directory (`SCRATCH/issue-47-*.py`, `SCRATCH/issue-47-*.sh`).
- ✅ No ongoing tooling script was added.
- Scripts created during development: scratch-only; none in the branch diff.

---

## Rejected Scope Narrowing

None. The delegation prompt names the base branch, merge base, reviewed head, feature folder, AC sources, and the epic manifest, and asks for the full feature-review-workflow contract. It contains no narrowing of scope to a plan, task, phase, file subset, or language. The audit covers the full branch diff against `epic/gui-modernization-integration` (136 paths).

---

## 1. General Unit Test Policy Compliance

### 1.1 Core Principles

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Independence** - Tests run in any order | ✅ PASS | Each test builds its own streams, `RecordingWriter`, `TaskRunner`, services, and state through `tests/sidecar/sidecar_harness.py` factories; `monkeypatch` is function-scoped. The suite passed under `-n auto` locally (1465) and in CI (1465). |
| **Isolation** - Each test targets single behavior | ✅ PASS | One behavior per test; `pytest.mark.parametrize` covers the per-method reader cases, the SD8 outcome rows, the four pair/unpair methods, and the save targets. |
| **Fast Execution** - Tests complete quickly | ✅ PASS | Full suite `1465 passed in 18.93s` in CI; final-QA duration 32 s including coverage. |
| **Determinism** - Consistent results | ✅ PASS | Tasks run under `TaskRunner(InlineExecutor())` or the harness `QueuedExecutor`; cancellation is triggered from inside the operation or by a queued executor. Reviewer Grep of `tests/sidecar/` for `tmp_path`, `tempfile`, `time.sleep`, `threading`, `socket`, `subprocess`: no match outside docstring text and the denied-module list in `test_sidecar_main.py`. The `runpy` entry-point test runs the real `main` with the default thread-pool runner, but submits no task (input is `system.shutdown` only), so no worker thread starts. |
| **Readability & Maintainability** - Clear structure | ✅ PASS | Module docstrings state scope and seams; every test has a docstring; `# Arrange`, `# Act`, `# Assert` sections. Shared fakes live in one harness module. |

### 1.2 Coverage and Scenarios

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Baseline Coverage Documented** | ✅ PASS | **Baseline:** 95.36% lines, 92.85% branches; `excel_transaction.py` 90/90, 38/38; the nine sidecar modules have no pre-change run<br>**Command:** `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/ --cov=quicken_helper --cov-branch --cov-report=term-missing -rA`<br>**Artifact:** `evidence/baseline/pytest-coverage-baseline.2026-12-03T07-34.md`<br>**Timestamp:** 2026-12-03 07:34 |
| **No Coverage Regression** | ✅ PASS | **Post-change coverage:** 96.04% lines (5211/5426), 93.50% branches (1423/1522)<br>**Change:** +0.68% lines, +0.65% branches against the `Phase 0 baseline`<br>**Status:** `coverage-per-file.2026-12-03T08-24.md` `--compare-all phase0` compares 83 existing files, one changed (`excel_transaction.py`, lines added and covered), `FAIL count 0`. |
| **Changed Files Meet Thresholds** | ✅ PASS | **Post-change coverage:** reviewer read of `artifacts/python/coverage.json`: all ten new or modified production files at 100% line and 100% branch (table in 1.2.1).<br>**Thresholds:** 85% line, 75% branch (root `CLAUDE.md` `## Coverage Thresholds`, governing under the threshold precedence)<br>**Status:** every file meets both thresholds. |
| **New Code Coverage ≥90%** | ✅ PASS | 100% lines (879/879 statements of the ten new or modified production files; 176/176 branches). |
| **Comprehensive Coverage** | ✅ PASS | Framing (CRLF/LF, blank lines, invalid UTF-8, invalid JSON, end of input, NaN rejection, D4 names); every method's param reader (accepted, defaulted, each rejected case); serializers (sentinel date, string amounts, `txn_id`); task registry, progress fractions, cancellation pending and inline, SD8 outcome mapping; every handler success and precondition path; dispatcher envelope, busy gate, control methods, handshake versions; `main` lifecycle, log level, stdout redirect, end of input, shutdown with a running task; contract validation of every message and example; `convert.run` parity with a negative control. |
| **Positive Flows** - Valid inputs | ✅ PASS | `test_handshake_lists_sorted_d3_methods`, `test_load_qif_success_result_and_drops_sessions`, `test_transactions_run_pairs_and_stores_session`, `test_in_memory_session_handshake_load_shutdown`, `test_convert_run_matches_pipeline_text`. |
| **Negative Flows** - Invalid inputs | ✅ PASS | `test_reader_reports_invalid_utf8_as_parse_error`, `test_reader_reports_invalid_json_as_parse_error`, `test_handshake_malformed_version_returns_32602`, `test_out_of_range_index_returns_32602`, `test_save_without_required_session_returns_32002`, `test_cancel_unknown_task_returns_32005`. |
| **Edge Cases** - Boundary conditions | ✅ PASS | `test_progress_fraction_clamped_to_one`, `test_progress_fraction_unknown_total_is_null`, `test_pair_by_index_selects_row_among_equal_values`, `test_unpair_unpaired_row_returns_current_pairs`, `test_serialize_sentinel_date_is_null`, `test_cancel_finished_task_returns_32005`. |
| **Error Handling** - Error paths | ✅ PASS | `test_outcome_error_mapping` (SD8 rows), `test_load_qif_parse_failure_finishes_32004`, `test_load_excel_missing_column_finishes_32004`, `test_convert_pipeline_step_error_mapping`, `test_each_d4_error_response_validates` (all twelve D4 codes). |
| **Concurrency** - If applicable | ✅ PASS | Concurrency is represented deterministically: the busy gate (`test_busy_rejects_long_running_and_session_methods`, `test_control_methods_served_while_busy`), pre-start cancellation through `QueuedExecutor`, cancellation from inside an inline operation, and `test_shutdown_cancels_running_task_before_exit`. No real thread is started, as the determinism rules require. |
| **State Transitions** - If applicable | ✅ PASS | `test_successful_load_drops_match_sessions`, `test_load_drops_sessions_then_list_returns_32002`, `test_finished_follows_progress_and_clears_busy_first`, `test_task_ids_increment_from_one`. |

### 1.2.1 Per-Language Coverage Comparison

- Python (`.py`): Baseline: 95.36% lines / 92.85% branches (from the `Phase 0 baseline` artifact) -> Post-change: 96.04% lines / 93.50% branches. Change: +0.68% lines / +0.65% branches. New/changed-code coverage: 100% lines (879/879 statements of the ten new or modified production files covered; 176/176 branches). New files: `sidecar/__init__.py` 100.00% line (4/4) and no branch; `sidecar/__main__.py` 100.00% line (57/57) and 100.00% branch (10/10); `sidecar/framing.py` 100.00% (86/86) and 100.00% (10/10); `sidecar/dispatcher.py` 100.00% (93/93) and 100.00% (24/24); `sidecar/tasks.py` 100.00% (129/129) and 100.00% (30/30); `sidecar/context.py` 100.00% (77/77) and 100.00% (8/8); `sidecar/payloads.py` 100.00% (178/178) and 100.00% (40/40); `sidecar/handlers_session.py` 100.00% (74/74) and 100.00% (8/8); `sidecar/handlers_match.py` 100.00% (88/88) and 100.00% (8/8). Modified files: `data_model/excel/excel_transaction.py` 100.00% line (93/93) and 100.00% branch (38/38), Phase 0 100.00% (90/90) and 100.00% (38/38), no regression on changed lines. No existing file lost coverage (`--compare-all phase0` FAIL count 0). Governing thresholds: 85% line and 75% branch (root `CLAUDE.md` `## Coverage Thresholds` at the reviewed head). Disposition: PASS. Evidence: `evidence/baseline/pytest-coverage-baseline.2026-12-03T07-34.md`, `evidence/qa-gates/final-qc-pytest.2026-12-03T08-24.md`, `evidence/qa-gates/coverage-per-file.2026-12-03T08-24.md`, reviewer read of `artifacts/python/coverage.json`, CI run 47067686935 step `Enforce Python coverage thresholds`.
- TypeScript, PowerShell, C#: zero changed files on the branch; no coverage verdict required.

### 1.3 Test Structure and Diagnostics

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Clear Failure Messages** | ✅ PASS | Message-list equality prints the full recorded message list on failure; schema validation failures report the `jsonschema` error path; the import test asserts an empty set of offending imports. |
| **Arrange-Act-Assert Pattern** | ✅ PASS | `# Arrange`, `# Act`, `# Assert` sections in the added tests (reviewer read of `test_sidecar_main.py`, `test_sidecar_dispatcher.py`, `test_sidecar_tasks.py`). |
| **Document Intent** | ✅ PASS | Descriptive names and a docstring on every added test; spec decision references (SD numbers) in docstrings. |

### 1.4 External Dependencies and Environment

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Avoid External Dependencies** | ✅ PASS | Streams are in-memory binary buffers; services are injected fakes (`SidecarServices` fields replaced); `path_exists` is an injected callable. The contract tests read the committed schema files under `contracts/` (read-only repository data, no temporary file). The import test reads the nine committed sidecar sources. |
| **Use Mocks/Stubs** | ✅ PASS | Fakes are injected through `SidecarServices`, `TaskRunner`, and the `main` keyword parameters; `test_default_services_forward_to_controllers` patches each controller attribute where `context.py` reads it. |
| **Environment Stability** | ✅ PASS | Local and Windows CI runs report the same 1465 passes and the same totals (96.04% / 93.50%). |

### 1.5 Policy Audit Requirement

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Pre-submission Review** | ✅ PASS | This document is the required policy audit for pull request #52 at the reviewed head. |

---

## 2. General Code Change Policy Compliance

### 2.1 Before Making Changes

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Clarify the objective** | ✅ PASS | `issue.md` (Work Mode `full-feature`), `spec.md` (27 criteria, SD1 to SD25), `user-story.md` (12 criteria), epic manifest `.dev/epics/gui-modernization/epic.md`, research under `research/`. |
| **Read existing change plans** | ✅ PASS | `plan.2026-12-03T01-04.md`; preflight records `evidence/other/preflight-fixes.2026-12-03T06-29.md`, `06-36.md`, and `preflight-clearance.2026-12-03T07-23.md`. |
| **Document the plan** | ✅ PASS | Task checks P1-T1 to P3-T4, phase gates P1 to P3, final-QA artifacts, scope check, self-review, AC verification, PR statements. |

### 2.2 Design Principles

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Simplicity first** | ✅ PASS | One reader, one locked writer, one dispatcher with a method table, one task registry, two handler modules, one payload module of pure readers and serializers. No framework. |
| **Reusability** | ✅ PASS | Handlers reuse `DataSession`, `MatchSession`, `CategoryMatchSession`, `run_conversion_pipeline`, and `TaskRunner` unchanged; `check_output_free` is shared by `session.save` and `convert.run`. |
| **Extensibility** | ✅ PASS | Handler tables (`SESSION_HANDLERS`, `MATCH_HANDLERS`) merge into the dispatcher; services are a frozen dataclass of injectable callables; `main` takes keyword-only stream, service, and runner parameters. |
| **Separation of concerns** | ✅ PASS | Framing (bytes and JSON), dispatch (envelope and routing), tasks (registry and notifications), payloads (pure validation and serialization), and handlers (controller calls) are separate modules (epic D5). Stream I/O is isolated behind the injected reader and writer. |

### 2.3 Module & File Structure

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Cohesive modules** | ✅ PASS | Nine production modules with single purposes; ten test modules mirroring them plus a contract test and a parity test. |
| **At or below the 800-line hard limit** | ✅ PASS | Logical line counts at the reviewed head (reviewer `git diff --stat` and `scope-check.2026-12-03T08-25.md`): production 31 to 489 (`payloads.py` 489), tests 142 to 493 (`test_sidecar_payloads.py` 493), `excel_transaction.py` 357, `test_excel_transaction.py` 291. No covered file in the diff is at or above 700 lines. `config/file-size-baseline.json` is not in the diff. |
| **Public vs internal** | ✅ PASS | `_valid_id`, `_invalid_request`, `_Task`, `_strip_terminator`, `_parse_line`, `_PROTOCOL_MAJOR`, `_LOG_FORMAT` and the private dispatcher methods are underscore-prefixed. |
| **No circular dependencies** | ✅ PASS | `framing` depends on the standard library; `payloads`, `tasks`, `context` depend on `framing` and the controllers; handlers depend on those; `dispatcher` depends on the handlers; `__main__` depends on `dispatcher`. Nothing outside `quicken_helper/sidecar/` imports the package. The import test (`DENIED_MODULES`) asserts no import of `socket`, `http`, `asyncio`, `urllib`, `ssl`, `tkinter`, `jsonschema`, or `quicken_helper.gui_viewers`. |

### 2.4 Naming, Docs, and Comments

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Descriptive names** | ✅ PASS | `MessageReader`, `MessageWriter`, `RpcError`, `Dispatcher`, `TaskManager`, `NotificationProgressReporter`, `DeferredStart`, `SidecarServices`, `SidecarState`, `HandlerContext`, `check_output_free`, `error_for_exception`. |
| **Docs/docstrings** | ✅ PASS | Module docstrings state the protocol rules and spec decisions; classes carry Purpose, Usage, Thread safety, Invariants, and Attributes sections. Four dispatcher control-method docstrings and the nested task operations use the short form without `Args:` and `Returns:` (Minor finding in the code review). |
| **Comment why, not what** | ✅ PASS | Decision comments above the envelope checks, the busy gate ordering, the `DeferredStart` write-then-start order, the SD8 mapping, the parse-failure branch of `session.load_qif`, and the read loop. |

### 2.5 After Making Changes - Toolchain Execution

| Requirement | Status | Evidence |
|------------|--------|----------|
| **1. Formatting** | ✅ PASS | **Command:** `env -u VIRTUAL_ENV poetry run black --check .`<br>**Result:** 194 files would be left unchanged (`final-qc-python-static.2026-12-03T08-24.md`); CI `quality-checks7 / Python 3.13 static` pass at the reviewed head |
| **2. Linting** | ✅ PASS | **Command:** `env -u VIRTUAL_ENV poetry run ruff check --no-fix`<br>**Result:** all checks passed, 0 findings |
| **3. Type checking** | ✅ PASS | **Command:** `env -u VIRTUAL_ENV poetry run pyright`<br>**Result:** 0 errors, 0 warnings, 0 informations (strict) |
| **4. Testing** | ✅ PASS | **Command:** `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov=quicken_helper --cov-branch --cov-report=term-missing`<br>**Result:** 1465 passed, 0 failed |
| **Full toolchain loop** | ✅ PASS | One clean final-QA pass of the static stages and `poetry check --lock`, followed by the full suite (`final-qc-python-static.2026-12-03T08-24.md`, `final-qc-pytest.2026-12-03T08-24.md`), after two recorded restarts (docstring wording; test-file split below 500 lines). The contract stage is `test_sidecar_contract.py` within the suite. CI is green at the reviewed head. |
| **Explicit reporting** | ✅ PASS | Commands and results recorded under `evidence/baseline/`, `evidence/regression-testing/`, `evidence/qa-gates/`, and `evidence/other/`. |

### 2.6 Summarize and Document

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Summarize changes** | ✅ PASS | Commit `a92df6e` message; pull request #52 body (compiled from `evidence/other/pr-statements.2026-12-03T08-30.md`). |
| **Design choices explained** | ✅ PASS | Spec decisions SD1 to SD25; module docstrings cite them; PR body sections on architecture, dependencies, risks, and rollback. |
| **Update supporting documents** | ✅ PASS | AC check-offs in `spec.md` and `user-story.md` (checkbox state only, reviewer diff); AC verification record. |
| **Provide next steps** | ✅ PASS | PR body states the `poetry install` requirement for the new development dependency and the rollback path. |

---

## 3. Language-Specific Code Change Policy Compliance

### Section 3A: Python Code Change Policy Compliance (if applicable)

#### 3A.1 Tooling & Baseline

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Formatting with Black** | ✅ PASS | **Command:** `poetry run black --check .`<br>**Result:** 194 files unchanged |
| **Linting with Ruff** | ✅ PASS | **Command:** `poetry run ruff check --no-fix`<br>**Result:** all checks passed |
| **Type checking with Pyright** | ✅ PASS | **Command:** `poetry run pyright`<br>**Result:** 0 errors (strict mode) |
| **Testing with Pytest** | ✅ PASS | **Command:** `poetry run pytest -n auto` (through the launcher)<br>**Result:** 1465 passed |

#### 3A.2 Python Design & Typing

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Strong typing** | ✅ PASS | Every function annotated; PEP 695 `type` aliases (`TaskOperation`); `JsonObject`, `RequestId`, `BinarySource`, `BinarySink` aliases and protocols in `framing.py`. `cast` is used for narrowed JSON values after validation. Reviewer Grep of `quicken_helper/sidecar/`, `tests/sidecar/`, `excel_transaction.py` for `noqa`, `type: ignore`, `pyright:`, `pragma: no cover`: no match. |
| **Dataclasses for value objects** | ✅ PASS | `DeferredStart`, `SidecarServices`, the param records in `payloads.py` are frozen dataclasses; `txn_id` uses `field(default="", compare=False)`. |
| **Protocols/ABCs for interfaces** | ✅ PASS | Stream types are protocols; the reporter implements the existing `ProgressReporter` protocol. |
| **Avoid utility classes** | ✅ PASS | Readers, serializers, and handlers are functions; classes carry state (writer lock, task registry, session state). |

#### 3A.3 Python Error Handling

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Specific exceptions** | ✅ PASS | `RpcError(code, message, data)` carries each D4 code; `ValueError` from `ConversionRequest` and from the Excel loader is mapped to -32602 and -32004 with `raise ... from error`. The only `except Exception` is the per-message boundary in `Dispatcher.dispatch_value`, which logs with `log.exception` naming the method and request id and answers -32603 with `exception_type` (spec `### Lifecycle`). |
| **Logging over print** | ✅ PASS | Standard `logging`; the package logger gets one standard-error handler inside `main` and the `finally` block restores it; `sys.stdout` is redirected to `sys.stderr` during `main` so stray output cannot corrupt the protocol stream. No `print` in production code. |
| **Invariants at construction** | ✅ PASS | Param readers reject unknown keys, wrong types, and out-of-range values before any task starts; preconditions (-32002) and output-path checks (-32003) run synchronously before `tasks.begin`. |

---

## 4. Language-Specific Unit Test Policy Compliance

### Section 4A: Python Unit Test Policy Compliance (if applicable)

#### 4A.1 Framework and Scope

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Use Pytest** | ✅ PASS | Pytest with `pytest.mark.parametrize`, `monkeypatch`, and `pytest.raises`; `jsonschema` `Draft202012Validator` with a `referencing.Registry` in the contract tests. |
| **Coverage expectation** | ✅ PASS | Repository-wide total from CI step `Enforce Python coverage thresholds`: `Line coverage 96.04% (threshold 85% from CLAUDE.md)`, `Branch coverage 93.50% (threshold 75% from CLAUDE.md)`, recorded in `## CI Cross-check` (pass). |

#### 4A.2 Test Style and Structure

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Focused unit tests** | ✅ PASS | One behavior per test. |
| **Mocking sparingly** | ✅ PASS | The real dispatcher, task manager, framing, and payload code run in the dispatcher, contract, and main tests; the parity test runs the real `run_conversion_pipeline` on both sides with only the file seams replaced. |
| **Organization** | ✅ PASS | `tests/sidecar/test_sidecar_<module>.py` mirror `quicken_helper/sidecar/<module>.py`; `test_sidecar_contract.py` and `test_sidecar_convert_parity.py` are the plan's cross-module files; `sidecar_harness.py` is a helper module. Basenames are unique under `tests/` (scope check). No test file is colocated with production code. |

#### 4A.3 Naming and Readability

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Naming conventions** | ✅ PASS | `test_<unit>_<behavior>` form; D4 codes in names where the code is the assertion (`..._returns_32005`). |
| **Docstrings/comments** | ✅ PASS | Module docstrings in all new files; docstrings on every added test and helper. |

#### 4A.4 Running the Toolchain

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Use Pytest** | ✅ PASS | **Command:** `poetry run pytest -n auto -m "not integration and not golden" --cov --cov-branch` (CI)<br>**Result:** 1465 passed |
| **No Alternative Test Runners** | ✅ PASS | Only pytest. |

---

## 5. Test Coverage Detail

### Added and modified test modules

| Test Name | Scenario Type | Lines Covered | Status |
|-----------|--------------|---------------|--------|
| `tests/sidecar/sidecar_harness.py` (new, 486) | Test helper: in-memory streams, `RecordingWriter`, `QueuedExecutor`, schema registry, dispatch harness, shared fakes | N/A (test infrastructure) | ✅ |
| `tests/sidecar/test_sidecar_framing.py` (new, 202) | Unit: reader framing, parse errors, writer, D4 names, builders | `framing.py`, `__init__.py` | ✅ |
| `tests/sidecar/test_sidecar_payloads.py` (new, 493) | Unit: per-method param readers (accepted, defaulted, rejected), serializers | `payloads.py` (178/178, 40/40) | ✅ |
| `tests/sidecar/test_sidecar_tasks.py` (new, 389) | Unit: identifiers, order, progress fractions, cancellation, SD8 mapping | `tasks.py` (129/129, 30/30) | ✅ |
| `tests/sidecar/test_sidecar_context.py` (new, 251) | Unit: default services forward to controllers; session invalidation | `context.py` (77/77, 8/8) | ✅ |
| `tests/sidecar/test_sidecar_handlers_session.py` (new, 489) | Unit: load, save, convert success and error paths | `handlers_session.py` (74/74, 8/8) | ✅ |
| `tests/sidecar/test_sidecar_handlers_match.py` (new, 453) | Unit: eight `match.*` methods, index pairing, cancellation around `auto_match` | `handlers_match.py` (88/88, 8/8) | ✅ |
| `tests/sidecar/test_sidecar_dispatcher.py` (new, 441) | Unit: envelope, method table, busy gate, handshake, control methods, cancellation | `dispatcher.py` (93/93, 24/24) | ✅ |
| `tests/sidecar/test_sidecar_main.py` (new, 322) | Unit: lifecycle, log level, stdout redirect, shutdown, end of input, import denial, `runpy` entry point | `__main__.py` (57/57, 10/10) | ✅ |
| `tests/sidecar/test_sidecar_contract.py` (new, 394) | Contract: every message and every example validated; completeness | all sidecar modules | ✅ |
| `tests/sidecar/test_sidecar_convert_parity.py` (new, 142) | Differential: `convert.run` vs `run_conversion_pipeline`; negative control | `handlers_session.py`, `dispatcher.py` | ✅ |
| `tests/data_model/excel/test_excel_transaction.py` (modified, 291; 55 added, 0 removed) | Unit: `txn_id` on both builder paths; equality and hash exclude `txn_id` | `excel_transaction.py` (93/93, 38/38) | ✅ |

**Coverage:** repository-wide 5211/5426 lines and 1423/1522 branches; every line and branch of the ten new or modified production files covered.

**Not covered:** none of the added production lines or branches.

---

## 6. Test Execution Metrics

| Metric | Value | Status |
|--------|-------|--------|
| Total Tests | 1465 | ✅ |
| Tests Passed | 1465 (100%) | ✅ |
| Tests Failed | 0 | ✅ |
| Execution Time | 18.93s total (CI) | ✅ Fast |
| Average Time per Test | about 13ms | ✅ Fast |
| Discovery Time | not recorded | ✅ |
| Functions/Classes Tested | every new function and class has a direct or dispatcher-level test | ✅ |
| Test File Size | 142 to 493 logical lines for the 12 changed test-tree files | ✅ PASS (all below 500; none at or above 700) |
| Code Coverage (if applicable) | 96.04% lines, 93.50% branches | ✅ |

---

## 7. Code Quality Checks

**For Python:**

| Check | Command | Result | Status |
|-------|---------|--------|--------|
| Black Formatting | `poetry run black --check .` | 194 files unchanged | ✅ |
| Ruff Linting | `poetry run ruff check --no-fix` | All checks passed | ✅ |
| Pyright Type Checking | `poetry run pyright` | 0 errors, 0 warnings | ✅ |
| Lock consistency | `poetry check --lock` | exit 0 (informational layout warning only) | ✅ |
| Pytest Tests | `poetry run pytest -n auto` | 1465 passed | ✅ |

**Notes:**
No pre-existing failure. The final-QA pass type is `full`, tier `CURRENT`.

---

## CI Cross-check

| Check | Claimed outcome | Claimed figure | Head | Source |
|-------|-----------------|----------------|------|--------|
| Workflow lint | pass | N/A | a92df6e53151910d182acc4ea72f638ea6495895 | `gh pr checks 52` (run 47067686935) |
| quality-checks7 / Python 3.13 static | pass | Black 194 unchanged; Ruff 0; Pyright 0 errors | a92df6e53151910d182acc4ea72f638ea6495895 | `evidence/qa-gates/final-qc-python-static.2026-12-03T08-24.md`; `gh pr checks 52` |
| quality-checks7 / Code Quality & Tests (3.13) | pass | 1465 passed; Line coverage 96.04% (threshold 85% from CLAUDE.md); Branch coverage 93.50% (threshold 75% from CLAUDE.md) | a92df6e53151910d182acc4ea72f638ea6495895 | `evidence/qa-gates/final-qc-pytest.2026-12-03T08-24.md`; reviewer read of job 144118802241 log |
| Enforce Python coverage thresholds (step) | pass | line 96.04% >= 85%; branch 93.50% >= 75% | a92df6e53151910d182acc4ea72f638ea6495895 | log lines of job 144118802241 (reviewer `gh run view 47067686935 --job 144118802241 --log`) |
| desktop / TypeScript toolchain | pass | N/A (no TypeScript file on this branch; job defined on the integration base) | a92df6e53151910d182acc4ea72f638ea6495895 | `gh pr checks 52` |
| CI full run | pass | N/A | a92df6e53151910d182acc4ea72f638ea6495895 | `gh pr checks 52` |
| CI Required Gate | pass | N/A | a92df6e53151910d182acc4ea72f638ea6495895 | `gh pr checks 52` |

The PR head reported by `gh pr view 52 --json headRefOid` is `a92df6e53151910d182acc4ea72f638ea6495895`, equal to the reviewed head from `git log -1` of the branch. The review ran concurrently with CI; at the first poll two jobs were pending, and at the second poll all seven checks reported `pass`.

---

## Evidence Location Compliance

- `git diff --name-only 546ad3f..a92df6e` lists 136 paths and none under `artifacts/` (reviewer scan); in particular none under `artifacts/baselines/`, `artifacts/qa/`, `artifacts/evidence/`, or `artifacts/coverage/`. All feature evidence is under `.dev/active/0047-desktop-python-sidecar/evidence/<kind>/`.
- `validate_evidence_locations.py --root .` could not run: the repository has no `scripts/` directory. The manual diff scan replaces it. Verdict: PASS.

## Documentation Surface Check

`docs/documentation-estate/docs-profile.json` is absent on the branch head; the check is not applicable and produces no finding.

## Vendored Push-Down Exemptions

No `vendored-coverage-exemptions.json` beside the coverage output (`artifacts/python/` holds `coverage.json` and `lcov.info`). `.push-down-manifest.json` is not in the branch diff. `[tool.coverage.run]` in `pyproject.toml` has `source = ["quicken_helper"]` and no `omit` entry; the `pyproject.toml` diff is one added line in `[tool.poetry.group.dev.dependencies]`. Verdict: PASS.

## Dependency Change

- `pyproject.toml`: one added line, `jsonschema = "^4.26.0"`, in the development group. No runtime dependency is added (reviewer diff).
- `poetry.lock`: added package blocks `attrs`, `jsonschema`, `jsonschema-specifications`, `referencing`, `rpds-py` (reviewer Grep of added `name =` lines); `evidence/qa-gates/dependency-check.2026-12-03T07-37.md` records the lock comparison as package additions only.
- Authorization: epic decision D2 names `jsonschema` as the Python development dependency for contract validation, and the epic owner constraint requires that new dependencies be stated in the child's pull request body with the reason. The PR #52 body states the dependency, its group, and its reason (`gh pr view 52 --json body`, reviewer read). No module under `quicken_helper/` imports `jsonschema` (reviewer Grep; enforced by `DENIED_MODULES` in `test_sidecar_main.py`). Verdict: PASS.

## Epic Owner Constraints

- Tk modules `merge_tab.py`, `convert_tab.py`, `app.py`, `scaling.py` and `tests/gui_viewers/` are not in the branch diff (reviewer `git diff --name-only`). PASS.
- No personal names or absolute host paths in committed files: reviewer Grep of the added lines for drive-letter paths, `/Users/`, `AppData`, and the owner's name: no match. PASS.
- Deterministic tests, unique basenames, Pyright strict, Python 3.12 floor (`requires-python = ">=3.12"` unchanged): PASS (sections 1.1, 4A.2, 3A.1).

## Other Workflow Rules

- `modified-workflow-needs-green-run`: not triggered; no workflow file is in the branch diff.
- Tier classification: `quality-tiers.yml` is absent; not applicable.
- Standing instructions: `CLAUDE.md` and `AGENTS.md` are not in the branch diff.
- Owner directives: the delegation carries no `Owner directives:` block and `artifacts/orchestration/owner-directives.jsonl` does not exist; no decision is recorded.
- Review templates: the repository has no `.dev/templates/policy_audit/` folder; the templates were read from `SCRATCH/templates`.

---

## 8. Gaps and Exceptions

### Identified Gaps

- None blocking.
- Non-blocking: the scope check and self-review records computed `BASE` as the merge base with `origin/main` (`fa3d3fe`), whereas pull request #52 targets `epic/gui-modernization-integration` (merge base `546ad3f`). The difference is the epic planning commits; the reviewer repeated the never-edited and scope diffs against `546ad3f` with the same result (Info finding in the code review).
- Non-blocking: design and documentation observations (short docstrings on the dispatcher control methods and nested task operations; a task entry that stays registered if `TaskRunner.submit` raises; four files within 15 lines of the 500-line guidance tier) are recorded in `code-review.2026-12-03T08-37.md`.

### Approved Exceptions

- The `jsonschema` development dependency and its transitive packages: epic decision D2; stated in the PR body.
- The modified test file `tests/data_model/excel/test_excel_transaction.py`: additions only (55 added, 0 removed), permitted by the plan.
- No baseline entry, suppression, or coverage exclusion was added.

### Removed/Skipped Tests

- None removed and none skipped. The only modified test file adds three tests and removes no line.

---

## 9. Summary of Changes

The branch introduces a stdio JSON-RPC 2.0 sidecar that exposes protocol v1 (16 methods, 2 notifications, 12 error codes) over the existing controllers, publishes the v1 contract as JSON Schema files with examples, and carries the Excel group identifier on mapped Excel transactions. The Tk interface is unchanged.

---

## 10. Compliance Verdict

### Overall Status: ✅ COMPLIANT

All ten new or modified production files are typed under Pyright strict, documented, and covered at 100% line and branch; repository totals rose against the `Phase 0 baseline`; the tests are deterministic, use in-memory streams and injected services, start no worker thread, use no temporary file or suppression, and are placed in the mirrored test tree; the dependency change is limited to the development group and stated in the PR body; the Tk modules are unchanged; and CI is green at the reviewed head.

---

### Policy-by-Policy Summary

#### General Code Change Policy (Section 2)
- ✅ Before Making Changes: issue, spec, user story, epic manifest, research, plan, and preflight present
- ✅ Design Principles: framing, dispatch, tasks, payloads, and handlers separated; controllers reused unchanged
- ✅ Module & File Structure: all changed files at or below 493 lines
- ✅ Naming, Docs, Comments: module, class, and function docstrings; decision comments on branches and loops
- ✅ Toolchain Execution: clean single pass; CI green
- ✅ Summarize & Document: PR statements and AC verification recorded

#### Language-Specific Code Change Policy (Section 3)

**For Python:**
- ✅ Tooling & Baseline: Black, Ruff, Pyright clean
- ✅ Python Design & Typing: frozen dataclasses; typed JSON aliases; no suppression
- ✅ Error Handling: D4 errors through `RpcError`; one documented per-message boundary handler

#### General Unit Test Policy (Section 1)
- ✅ Core Principles: independent, isolated, deterministic
- ✅ Coverage & Scenarios: 96.04% / 93.50%; ten production files at 100% / 100%
- ✅ Test Structure: AAA; full message-sequence assertions
- ✅ External Dependencies: in-memory streams and injected services; no temporary files
- ✅ Policy Audit: this document

#### Language-Specific Unit Test Policy (Section 4)

**For Python:**
- ✅ Framework & Scope: pytest with `jsonschema` contract validation; thresholds met
- ✅ Test Style & Structure: one behavior per test
- ✅ Naming & Readability: descriptive names and docstrings
- ✅ Toolchain: pytest only

---

### Metrics Summary

- ✅ 1465/1465 tests passing (100%)
- ✅ 96.04% line coverage, 93.50% branch coverage (thresholds 85% and 75% from `CLAUDE.md`)
- ✅ New and modified production files at 100% line and branch; no existing file lost coverage
- ✅ File size: largest changed file 493 logical lines
- ✅ All code quality checks passing locally and in CI
- ✅ Test execution time: 18.93 seconds in CI

---

### Recommendation

**Approve**

1. Commit these review records to the branch and confirm CI on the resulting head.
2. Optionally address the Minor and Info items in `code-review.2026-12-03T08-37.md` in a later change.

---

## Appendix A: Test Inventory

- Added (11): `tests/sidecar/sidecar_harness.py`, `tests/sidecar/test_sidecar_framing.py`, `tests/sidecar/test_sidecar_payloads.py`, `tests/sidecar/test_sidecar_tasks.py`, `tests/sidecar/test_sidecar_context.py`, `tests/sidecar/test_sidecar_handlers_session.py`, `tests/sidecar/test_sidecar_handlers_match.py`, `tests/sidecar/test_sidecar_dispatcher.py`, `tests/sidecar/test_sidecar_main.py`, `tests/sidecar/test_sidecar_contract.py`, `tests/sidecar/test_sidecar_convert_parity.py`
- Modified (1): `tests/data_model/excel/test_excel_transaction.py` (three tests appended)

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
gh pr checks 52
gh pr view 52 --json headRefOid,baseRefName,state,body
gh run view 47067686935 --job 144118802241 --log   # test count and coverage step lines
git diff --stat 546ad3f8868960b70dd6f9c2e13b0fa4118bde58..HEAD
git diff --name-only 546ad3f..HEAD -- config/ .github/ quicken_helper/gui_viewers quicken_helper/controllers tests/gui_viewers tests/controllers .push-down-manifest.json
git diff 546ad3f..HEAD -- pyproject.toml poetry.lock
python -I SCRATCH/cov47.py artifacts/python/coverage.json   # totals and per-file summaries
```

---

**Audit Completed By:** feature-review agent  
**Audit Date:** 2026-12-03  
**Policy Version:** Current (as of audit date)
