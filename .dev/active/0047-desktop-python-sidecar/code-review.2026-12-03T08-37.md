# Code Review: Desktop Python Sidecar (#47)

---

**Review Date:** 2026-12-03
**Reviewer:** feature-review agent
**Feature Folder:** `.dev/active/0047-desktop-python-sidecar`
**Feature Folder Selection Rule:** The folder named in the delegation and matching the branch issue number 47.
**Base Branch:** `epic/gui-modernization-integration` (merge base `546ad3f8868960b70dd6f9c2e13b0fa4118bde58`)
**Head Branch:** `feature/desktop-python-sidecar-47` (reviewed head `a92df6e53151910d182acc4ea72f638ea6495895`, pull request #52)
**Review Type:** First review

---

## Executive Summary

The branch adds the stdio JSON-RPC 2.0 sidecar package `quicken_helper/sidecar/` (nine modules), the protocol v1 contract under `contracts/sidecar-protocol/v1/` (21 schemas, 54 examples), the field `ExcelTransaction.txn_id`, eleven test-tree files under `tests/sidecar/`, three tests in `tests/data_model/excel/test_excel_transaction.py`, and the development dependency `jsonschema`. Evidence reviewed: the full diff from `546ad3f` to `a92df6e`; `dispatcher.py`, `tasks.py`, `__main__.py`, and `handlers_session.py` in full; the reader, writer, and builder sections of `framing.py`; the `excel_transaction.py` diff; the entry-point and import tests of `test_sidecar_main.py`; the test names of every sidecar test module; `TaskRunner.submit` and `shutdown` in `quicken_helper/controllers/task_runner.py` (unchanged, read for the task lifecycle); the `pyproject.toml` and `poetry.lock` diffs; the baseline, final-QC, per-file coverage, scope-check, dependency-check, AC-verification, and self-review records; `artifacts/python/coverage.json` of the final run; `artifacts/pr_context.summary.txt` (generated 2026-12-03 08:32 UTC at the reviewed head); the epic manifest; and CI run 47067686935 (check list, test job log).

**What changed:**
- `framing.py` (359 lines): `MessageReader` (binary lines, CRLF/LF strip, blank-line skip, -32700 for invalid UTF-8 or JSON), `MessageWriter` (serialize outside the lock, `allow_nan=False`, write and flush under a lock), D4 code constants and names, `RpcError`, response, error, and notification builders.
- `dispatcher.py` (276 lines): envelope validation (-32600, batch rejected, client notifications logged and ignored), method table, -32601, busy gate (-32007) exempting four control methods, per-message `except Exception` boundary (-32603), write-then-start of `DeferredStart`, and the control methods.
- `tasks.py` (413 lines): `DeferredStart`, `NotificationProgressReporter`, `error_for_exception` (SD8), `finished_params`, `TaskManager` (identifiers, registration before submit, done callback clears busy then writes `task.finished`, `cancel`, `cancel_all`).
- `context.py`, `payloads.py`, `handlers_session.py`, `handlers_match.py`: services, state, typed param readers and serializers, and the twelve domain-method handlers.
- `__main__.py` (144 lines): stream wiring, log level from `QUICKEN_HELPER_SIDECAR_LOG_LEVEL`, stdout redirect to stderr, read loop, shutdown order (cancel, wait for runner, flush), restore of global state in `finally`.
- `excel_transaction.py`: `txn_id: str = field(default="", compare=False)` set from `group.gid` in both builders; docstrings and intent comments added; `__hash__` unchanged.
- `pyproject.toml`, `poetry.lock`: `jsonschema` (dev group) and its dependencies `attrs`, `jsonschema-specifications`, `referencing`, `rpds-py`.

**Top 3 risks:**
1. `TaskManager._start` registers the task before `TaskRunner.submit`. If `submit` raises (for example `RuntimeError` from a `ThreadPoolExecutor` that has been shut down), the entry is never removed and every later non-control request receives -32007. The current `main` shuts the runner down only after the read loop ends, so the path is not reachable today (Info).
2. Pull request #52 is the upstream contract for the Electron shell (#46) and the React views (#48, #49); a change to a v1 method or payload after merge requires coordinated changes in those children. The schemas and the contract completeness test reduce this risk (Info, by design).
3. Four files are within 15 logical lines of the 500-line guidance tier (Info).

**PR readiness recommendation:** **Ready** — no blocking finding; CI is green at the reviewed head.

---

## Findings Table

| Severity | File | Location | Finding | Recommendation | Rationale | Evidence |
|---|---|---|---|---|---|---|
| Minor | `quicken_helper/sidecar/dispatcher.py`; `quicken_helper/sidecar/handlers_session.py` | `_handshake` lines 244-261, `_ping` 263-266, `_shutdown` 268-272, `_cancel` 274-276; nested `operation`, `write_merged`, `write_normalized` closures | `.claude/rules/self-explanatory-code-commenting.md` requires each function and method docstring to state parameters and returns. The four control-method docstrings are one or two lines without `Args:` and `Returns:` (`_handshake` has `Raises:` only); the nested task operations have one-line docstrings. Every class and function does have a docstring, and the enclosing handler docstrings describe the operation results. | Add `Args:` and `Returns:` sections to the four control methods and the nested operations in a later change. | Docstring completeness under the commenting rule. | Code read |
| Info | `quicken_helper/sidecar/tasks.py` | `TaskManager._start`, lines 336-354 | The task is added to `_tasks` before `self._runner.submit(...)`. If `submit` raises, the done callback is never attached, the entry is never removed, and `is_busy` stays true for the rest of the process; the dispatcher's boundary handler answers the failed request with -32603, but every later busy-gated method returns -32007. `ThreadPoolExecutor.submit` raises `RuntimeError` after shutdown; `main` calls `task_runner.shutdown()` only after `serve` returns, so no current path reaches this. | Optional: wrap the `submit` call and remove the registration before re-raising, with a unit test that uses a runner whose `submit` raises. | Fail-safe registry state for a long-lived process. | Code read; `quicken_helper/controllers/task_runner.py` lines 266-289 |
| Info | `quicken_helper/sidecar/payloads.py`, `tests/sidecar/test_sidecar_payloads.py`, `tests/sidecar/test_sidecar_handlers_session.py`, `tests/sidecar/sidecar_harness.py` | whole files | Logical line counts are 489, 493, 489, and 486; each is below the 500-line guidance tier with 7 to 14 lines of margin. Two test files were already split once during final QA for this reason. | Plan a split (for example, the serializers of `payloads.py` into their own module) before the next addition to any of these files. | File-size guidance tier. | `scope-check.2026-12-03T08-25.md`; reviewer `git diff --stat` |
| Info | `.dev/active/0047-desktop-python-sidecar/evidence/qa-gates/scope-check.2026-12-03T08-25.md`, `self-review.2026-12-03T08-30.md` | `Command:` lines | Both records compute `BASE` as `git merge-base origin/main HEAD` (`fa3d3fe`), whereas pull request #52 targets `epic/gui-modernization-integration` (merge base `546ad3f`). The extra paths in the `origin/main` diff are the epic planning artifacts. The reviewer repeated the never-edited and scope diffs against `546ad3f`; the result is the same (no Tk, controller, `.github/`, or `config/` path). Spec criterion S21 also names `main` as the comparison branch. | None for this change; future children of the epic can compute `BASE` from the pull request base branch. | Accuracy of evidence against the actual merge target. | Reviewer `git diff --name-only 546ad3f..HEAD -- <paths>` |
| Info | `contracts/sidecar-protocol/v1/` | whole directory | The contract is the upstream interface for children #46, #48, and #49. Renaming or removing a v1 method requires an epic manifest update (decision D3). The completeness test fails when a D3 method or notification lacks a schema or example, or a D4 code lacks an error example. | None; keep the completeness test as the guard. | Cross-child contract stability. | Epic manifest D2, D3; `test_contract_completeness` |

No Blocker, Major, or Warning finding. No covered file in the branch diff is at or above 700 logical lines (largest: `tests/sidecar/test_sidecar_payloads.py` 493, `quicken_helper/sidecar/payloads.py` 489).

---

## Implementation Audit

### Python implementation audit (if applicable)

#### What changed well

- Message ordering. `Dispatcher.dispatch_value` writes the `{"task_id"}` response and only then calls `DeferredStart.start()`, so the response precedes every `task.progress` and `task.finished` of that task under any executor (SD4). `task.cancel` uses the same pattern: the `cancel_requested` response is written before the token is set, so the cancellation's `task.finished` follows the response.
- Busy state and terminal notification. The done callback removes the task under the lock before writing `task.finished`, so a client that reacts to `task.finished` with a new request is not refused with -32007. `test_finished_follows_progress_and_clears_busy_first` asserts this.
- Inline cancellation. Registration happens before `submit`, so a `task.cancel` issued from inside an inline operation finds the task; `_cancel_registered` sets the token even when the handle is not yet assigned (still inside `submit`). Pending cancellation through `QueuedExecutor` cancels the future and finishes `cancelled`.
- Envelope validation order. The id is checked first (an invalid id is answered with `id` `null`), then `jsonrpc`, `method`, and `params`; a missing `id` is a client notification and produces no output, as SD17 states. The method check precedes the busy gate, so an unknown method is -32601 even while busy.
- Error mapping. `error_for_exception` passes `RpcError` through, maps `PipelineStepError` by cause (`OSError` -32003, `load` step -32004, otherwise -32603 with the cause's type), maps `OSError` to -32003, and logs other exceptions with a traceback before -32603.
- Output integrity. `MessageWriter.write` serializes outside the lock with `allow_nan=False`, so an unserializable message writes nothing; writes and flushes are under one lock, so worker-thread notifications and read-loop responses do not interleave. `main` redirects `sys.stdout` to `sys.stderr` and restores it, the package logger's level, and its handlers in `finally` (`test_main_restores_stdout_and_removes_handler`).
- Preconditions before tasks. `handle_save` checks the session (-32002), the loaded workbook (-32002), and the output path (-32003 `exists`) before `tasks.begin`; `handle_convert` builds `ConversionRequest` synchronously and maps its `ValueError` to -32602. A rejected request therefore registers no task and calls no service.
- `txn_id`. The field uses `compare=False` and the explicit `__hash__` is unchanged, so equality and hashing stay consistent and existing equality-based tests are unaffected; `to_dict()` does not include it.
- Shutdown. `main` cancels registered tasks, waits for the runner (whose done callback writes `task.finished`), then flushes; `test_shutdown_cancels_running_task_before_exit` and `test_end_of_input_returns_zero_and_finishes_running_task` cover both exits.

#### Typing and API notes

- New public API: the `quicken_helper.sidecar` package with `PROTOCOL_VERSION`, `SIDECAR_VERSION`, and `main`; the module-level classes and handler tables are importable but have no caller outside the package.
- Pyright strict reports 0 errors. `cast` is used only after a runtime check has established the type (request object, request id, method string, params object).

#### Error handling and logging

- One broad handler, at the per-message boundary, with `log.exception` naming the method and request id. All logs go to standard error through the package logger configured in `main`; importing any sidecar module configures nothing (`tests/test_import_side_effects.py` passes).
- An invalid `QUICKEN_HELPER_SIDECAR_LOG_LEVEL` value falls back to INFO with a WARNING record.

#### Dependency and repository hygiene

- `pyproject.toml` adds one development dependency line; `poetry.lock` adds `attrs`, `jsonschema`, `jsonschema-specifications`, `referencing`, and `rpds-py`. `poetry check --lock` passes locally and in the CI static job. No module under `quicken_helper/` imports `jsonschema`.
- No added line contains a drive-letter path, a user-profile path, or a personal name (reviewer Grep of the added lines).

---

## Test Quality Audit

The tests assert complete written-message sequences (response, then progress, then a single `task.finished`, nothing later), exact error codes with their D4 `message` names and `data` payloads, progress fractions for known, unknown, empty, and over-complete totals, and emission only on integer-percentage change. The contract tests drive every D3 method and both notifications through the dispatcher with in-memory streams and validate every written message against its schema with `Draft202012Validator` over a `referencing.Registry` built from the committed schemas; every example file is validated; and the completeness test fails for a missing method schema, notification schema, method example, or D4 error example.

Differential parity: `test_convert_run_matches_pipeline_text` runs `convert.run` through the dispatcher and `run_conversion_pipeline` directly on the same in-memory QIF text and request and compares the written text; `test_convert_run_negative_control_differs` alters the request and asserts different text, which shows the comparison detects a divergence.

Index identity: `test_pair_by_index_selects_row_among_equal_values` uses two equal bank rows and two equal Excel rows and asserts that index 1 pairs position 1, which a value-based lookup would not satisfy.

Determinism: tasks run under `InlineExecutor` or the harness `QueuedExecutor`; cancellation is triggered from inside an operation or by the queued executor. No test sleeps, waits on an event, opens a socket, starts a subprocess, or creates a temporary file (scope check Grep and reviewer Grep). The `runpy` entry-point test uses the default thread-pool runner but submits no task, so no worker thread starts.

### Reviewed test and QA artifacts

- `tests/sidecar/sidecar_harness.py` (486 lines), `test_sidecar_framing.py` (202), `test_sidecar_payloads.py` (493), `test_sidecar_tasks.py` (389), `test_sidecar_context.py` (251), `test_sidecar_handlers_session.py` (489), `test_sidecar_handlers_match.py` (453), `test_sidecar_dispatcher.py` (441), `test_sidecar_main.py` (322), `test_sidecar_contract.py` (394), `test_sidecar_convert_parity.py` (142), and the diff of `tests/data_model/excel/test_excel_transaction.py` (291; 55 added, 0 removed).
- `evidence/baseline/pytest-coverage-baseline.2026-12-03T07-34.md`; `evidence/qa-gates/final-qc-python-static.2026-12-03T08-24.md`, `final-qc-pytest.2026-12-03T08-24.md`, `coverage-per-file.2026-12-03T08-24.md`, `scope-check.2026-12-03T08-25.md`, `dependency-check.2026-12-03T07-37.md`, `self-review.2026-12-03T08-30.md`; `evidence/regression-testing/convert-parity.2026-12-03T08-18.md`; `evidence/other/ac-verification.2026-12-03T08-30.md`, `contract-files.2026-12-03T08-13.md`, `pr-statements.2026-12-03T08-30.md`.

### Quality assessment prompts

- **Determinism:** inline and queued executors; no clocks, sleeps, threads, sockets, subprocesses, or temporary files.
- **Isolation:** function-scoped `monkeypatch`; each test builds its own harness objects.
- **Speed:** 1465 tests in 18.93 s in CI.
- **Diagnostics:** message-list equality prints both sides on failure; schema errors report the failing path.
- **Location:** all test files are in the mirrored `tests/` tree; none is colocated with production code.

---

## Security / Correctness Checks

| Check | Status | Evidence |
|---|---|---|
| No secrets in code | ✅ PASS | No credentials or tokens in the diff. |
| No unsafe subprocess or command construction | ✅ PASS | No subprocess, socket, or network import in `quicken_helper/sidecar/` (import test with `DENIED_MODULES`; scope-check import lister `BAD_COUNT=0`). |
| Input validation at boundaries | ✅ PASS | Envelope validation (-32600), per-method param readers that reject unknown keys, wrong types, and out-of-range values (-32602), and index range checks (-32602). |
| Error handling remains explicit | ✅ PASS | One per-message boundary handler with logging; all other errors are typed `RpcError` with D4 codes. |
| Configuration / path handling is safe | ✅ PASS | Output paths are checked for existence unless `overwrite` is true; no coverage `omit`; no suppression token added. |
| CI workflow change | N/A | `.github/` unchanged. |
| Documentation accuracy and tone | ✅ PASS | Docstrings match the traced behavior; records are factual and neutral. Four short docstrings (Minor finding). |

---

## Research Log

No external research was required. The reviewer read the dispatcher, task manager, entry point, and session handlers in full; traced the response-then-start order, the done-callback order, inline and pending cancellation, and the shutdown sequence; read `TaskRunner.submit` and `shutdown` to assess the registration-before-submit path; read the `excel_transaction.py` diff for equality and hash consistency; listed the test names of every sidecar test module against the spec criteria; cross-read the totals and per-file summaries of `artifacts/python/coverage.json`; scanned the added lines for host paths and personal names; and confirmed the PR head, base, body, CI checks, and coverage step log lines with `gh`.

---

## Verdict

The sidecar answers each input line with at most one response, writes every task response before the task's notifications, clears busy state before writing the single `task.finished`, maps exceptions to the D4 codes of SD8, keeps standard output for protocol messages only, and restores global state on exit. The v1 contract is complete and every message and example validates against it in the tests; `convert.run` output equals the pipeline output with a negative control; `txn_id` is carried without changing equality or hashing. All ten new or modified production files are at 100% line and branch coverage, no suppression or exclusion is added, the dependency is development-only, and CI is green at `a92df6e53151910d182acc4ea72f638ea6495895`. No blocking finding.
