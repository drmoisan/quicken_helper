# phase-12-background-tasks-progress-hooks — Spec

- **Issue:** #40
- **Parent (optional):** none
- **Owner:** repository owner
- **Last Updated:** 2026-12-03
- **Status:** Ready for planning
- **Version:** 1.0
- **Work Mode:** full-feature
- **Research:** `.dev/active/0040-phase-12-background-tasks-progress-hooks/research/2026-12-03T03-00-phase-12-background-tasks-progress-hooks-research.md`

## Overview

The remediation roadmap `docs/code-remediation-phase-5-12.md` (archived by issue #22 as `docs/archive/code-remediation-phase-5-12.archive.md`) left Phase 12.2, "Backgroundable tasks / progress hooks", not started. Loading and matching run synchronously on the caller's thread, and no operation reports progress or accepts a cancellation request. The research found no thread, executor, `after` scheduling, `asyncio`, or queue anywhere in `quicken_helper/`.

This change adds a toolkit-independent progress and cancellation module, a thin task runner over an injected `concurrent.futures.Executor`, and optional progress and cancellation hooks on QIF parsing (through `DataSession.load_qif`), Excel row loading (through `DataSession.load_excel`), and `MatchSession.auto_match`. The runner is the foundation for the planned Python sidecar of the replacement GUI; it has no production caller until that sidecar exists. The Tk interface is not changed and its operations continue to block the Tk thread.

## Scope Revisions

The early draft in `issue.md` is superseded where it differs from the following decisions.

| Draft item | Revision | Reason |
|---|---|---|
| Protocol methods "start, advance, finish, cancel" | The reporter protocol has `start`, `advance`, and `finish`. Cancellation is a separate `CancellationToken`. | A reporter is an output channel and a token is an input signal; combining them would force every reporter to carry cancellation state (research `### 3.2`). |
| Task runner runs "QIF load, Excel load, matching, export" off the GUI thread and marshals results back to it | One `TaskRunner` over an injected executor, with `TaskHandle`, `TaskOutcome`, `InlineExecutor`, and a thread-pool factory. No marshaling to the Tk thread. | Marshaling is the responsibility of the caller's event loop (the future sidecar); the Tk interface is to be replaced (research `## 5`). The runner is kept to one class and one factory (research `### 2.2`). |
| "the matching sessions" report progress | Narrowed to `MatchSession.auto_match`. | `CategoryMatchSession.auto_match` works on category name lists, which are typically short; it can adopt the same parameters later (research `### 3.5`). |
| Export hooks | Not delivered. | Writes go directly to the destination path; cancellation mid-write would leave a partial file and needs a write-and-replace design (research `### 3.5`). |
| Conversion (`ConvertTab.run_conversion`) and apply-and-save (`MergeTab._m_apply_and_save`) hooks | Not delivered. | Both are Tk code; `apply_excel_splits` mutates bank transactions before the write, so it cannot leave state unchanged without a copy design (research `### 3.5`). |
| Category matching hooks | Not delivered. | As stated for the matching-session narrowing. |
| Minimal GUI wiring | No Tk wiring. | `quicken_helper/gui_viewers/merge_tab.py` is a file-size baseline file that may not grow; `convert_tab.py`, `app.py`, and `scaling.py` are below the per-file coverage thresholds, so any edit would require raising each whole file to 85% line and 75% branch; the Tk interface is to be replaced (research `## 5`). |
| Reporter `finish` called only on success (research `### 3.2`, `### 4.2`, `### 4.3`) | `finish` is called exactly once for every `start`, on success, on failure, and on cancellation. | Orchestrator scope decision. A reporter that drives a progress display needs one terminal call on every exit path to close that display; the kind of ending is conveyed by the raised exception or by `TaskOutcome.status`. The planner applies this rule in place of the research text wherever they differ, including the parser and `auto_match` tests listed in research `### 7.3`. |
| "deterministic fake runner" | The runner is tested through the production `InlineExecutor` and a manual executor double defined in `tests/controllers/test_task_runner.py`. | Both behaviors are expressible as `Executor` subclasses, so no separate fake runner class is needed (research `### 2.2`, `### 7.1`). |

## Behavior

### Progress reporter contract

- `start(total, *, label="")` is called once per operation run, before the first item. `total` is the number of items when known before the loop (QIF transaction entries, Excel data rows, bank transactions) and `None` otherwise. `label` is a non-empty string naming the operation; its exact text is not part of the contract.
- `advance(1)` is called once after each item has been processed. For a determinate operation that completes, the sum of `advance` counts equals `total`. In `auto_match`, a bank transaction that has no candidate or whose best score is below the threshold still counts as processed.
- `finish()` is called exactly once for each `start`, on every exit path after `start`: success, an exception raised by the operation or by the reporter, and cancellation. It is never called when `start` was not called. When `finish` raises on the success path it is not called again.
- No reporter call is made after `finish`.

### Cancellation token contract

- `CancellationToken` is a one-way flag backed by `threading.Event`. `cancel()` is idempotent and thread-safe; `is_cancelled` reports the flag; `raise_if_cancelled()` raises `OperationCancelledError` when the flag is set.
- `check_cancelled(token)` does nothing when `token` is `None` and otherwise calls `token.raise_if_cancelled()`.
- `OperationCancelledError` derives from `Exception`.
- Cancellation is cooperative. The token is checked only at these points:
  - QIF parse (`QifFileParserEmitter.parse_transactions`): after `start` and before each transaction entry is parsed.
  - Excel row load (`match_excel.load_excel_rows`): before `read_excel_df`, after `read_excel_df` returns and before `start`, and before each data row is converted.
  - `MatchSession.auto_match`: after `start` and before each bank transaction is matched.
- `pandas.read_excel` and the file reads in `qif_loader.py` are not interruptible; a cancellation requested during them takes effect at the next check.

### Hook parameters

- Each hooked function gains two keyword-only parameters: `progress: ProgressReporter = NULL_PROGRESS` and `cancellation: CancellationToken | None = None`. `NULL_PROGRESS` is a shared, stateless `NullProgressReporter`.
- Hooked entry points: `DataSession.load_qif`, `DataSession.load_excel`, `load_transactions_with_stats` and `parse_qif_unified_protocol` in `quicken_helper/controllers/qif_loader.py`, `match_excel.load_excel_rows`, the `QifFileParserEmitter` constructor (stored beside `make_file`; the `IParserEmitter.parse(unparsed_string)` signature is unchanged), and `MatchSession.auto_match` (after `min_score`).
- When both parameters are omitted, return values, session state, logging, and raised exceptions are identical to the behavior before this change.
- A `DataSession` cache hit (same path and a non-empty cached list) makes no reporter call, does not check the token, and returns the cached list.

### Cancellation and session state

- A cancelled operation raises `OperationCancelledError` to a direct caller.
- `load_transactions_with_stats` re-raises `OperationCancelledError` instead of converting it into a `ParseStats` error; every other exception keeps the existing conversion.
- `load_excel_rows` re-raises `OperationCancelledError` without calling `log.exception`; every other exception keeps the existing log-and-re-raise behavior.
- `DataSession.load_qif` and `DataSession.load_excel` leave every field (`qif_path`, `qif_txns`, `qif_stats`, `excel_path`, `excel_rows`, `excel_groups`, `excel_txns`) equal to its value before the call when the call raises.
- `MatchSession.auto_match` computes links into a local `CrossReferenceRegistry[int, int]` and commits with `self._links.replace_all(...)` once, after the last cancellation check and after the loop completes. When the call raises, `pair_indices()` equals its value before the call, including manual pairs. On success, the existing behavior is kept: prior manual pairs are discarded and the return value equals `pairs`.

### Reporter exceptions

The hooks do not catch exceptions raised by a reporter. Such an exception follows the same path as any other exception raised inside the operation:

- From the QIF parse, it is converted by `load_transactions_with_stats` into a `ParseStats` error with an empty transaction list (existing behavior for any parse exception), and `DataSession.load_qif` commits that result as it commits any parse failure.
- From `load_excel_rows`, it is logged through `log.exception` and re-raised; `DataSession.load_excel` leaves its fields unchanged.
- From `auto_match`, it propagates to the caller; `pair_indices()` is unchanged.
- Through `TaskRunner`, it yields outcome `failed` with that exception object, unless it is an `OperationCancelledError`, which yields `cancelled`.
- `finish` is still called once when `advance` raises. When `finish` raises while another exception is propagating, the `finish` exception propagates and the original exception is its `__context__` (default Python behavior).

### Thread-safety expectations

- An operation calls its reporter on the thread that runs the operation, which is a worker thread under the thread-pool runner. Operations hold no lock while calling the reporter.
- A reporter implementation must be thread-safe or must marshal each call to its own event loop. Reporters are called once per item; a reporter that forwards to a UI or a socket is responsible for its own throttling.
- `NullProgressReporter` is stateless and safe to share across threads.
- `DataSession` and `MatchSession` hold no locks. A caller must not call methods of the same session object from two threads at once; a session is owned by at most one in-flight task. The class docstrings state this constraint.

### Task runner

- `TaskRunner(executor)` holds an injected `concurrent.futures.Executor`.
- `submit(operation, *, progress=NULL_PROGRESS, cancellation=None)` submits `operation(progress, token)` to the executor and returns a `TaskHandle`. `token` is `cancellation` when supplied, otherwise a new `CancellationToken`.
- Outcome mapping (`TaskOutcome[T]`, frozen, fields `status`, `value`, `error`):
  - The operation returns: `status="succeeded"`, `value` is the return value, `error` is `None`.
  - The operation raises `OperationCancelledError`: `status="cancelled"`, `value` and `error` are `None`.
  - The operation raises any other exception: `status="failed"`, `value` is `None`, `error` is the original exception object (identity preserved).
  - The future was cancelled before it started: `status="cancelled"`, `value` and `error` are `None`; the operation is never invoked.
- `TaskHandle.cancel()` sets the token and calls `future.cancel()`. Before the operation starts, the future is cancelled and the outcome is `cancelled`. While the operation runs, `future.cancel()` has no effect and the operation observes the token at its next check; an operation that returns without reaching another check yields `succeeded`. After completion, `cancel()` does not change the outcome.
- `TaskHandle.done()` reports whether the future has completed or been cancelled.
- `TaskHandle.outcome()` never blocks; it raises `RuntimeError` when the task is not done.
- `TaskHandle.add_done_callback(callback)` calls `callback` once with the `TaskOutcome`: immediately on the calling thread when the task is already done, otherwise on the thread that completes the future. Exceptions raised by a callback are handled as `concurrent.futures.Future` handles them (logged by the standard library, not propagated); the docstring states this.
- `TaskRunner.shutdown()` delegates to the injected executor's `shutdown()` with its default arguments.
- `InlineExecutor.submit` runs the callable synchronously inside `submit`, following `concurrent.futures.thread._WorkItem.run`: `set_running_or_notify_cancel()`, then the call, then `set_result` or `set_exception`. Its handler is the executor boundary and catches `BaseException`, as the standard-library worker does; the docstring states this.
- `create_thread_pool_runner(*, max_workers=1)` returns a `TaskRunner` over `ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix=...)`. A `max_workers` value below 1 raises `ValueError` (standard-library behavior).
- State model: `pending` to `running` to one of `succeeded`, `failed`, `cancelled`; `pending` to `cancelled` when `cancel()` precedes the start.
- No module creates an executor, a thread, or a token at import time.

## Inputs / Outputs

- Inputs: the existing file paths and encodings; the optional `progress` and `cancellation` keyword arguments.
- Outputs: unchanged return values; reporter calls; `OperationCancelledError` on cancellation; `TaskOutcome` through the runner.
- Config keys and defaults: none added.
- Versioning or backward-compatibility constraints: every new parameter is keyword-only with a default; no existing positional signature changes; `IParserEmitter.parse` is unchanged.

## API / CLI Surface

New module `quicken_helper/utilities/progress.py`:

```python
class OperationCancelledError(Exception): ...
class ProgressReporter(Protocol):
    def start(self, total: int | None, *, label: str = "") -> None: ...
    def advance(self, count: int = 1) -> None: ...
    def finish(self) -> None: ...
class NullProgressReporter: ...  # no-op implementation of ProgressReporter
NULL_PROGRESS: ProgressReporter
class CancellationToken:
    def cancel(self) -> None: ...
    @property
    def is_cancelled(self) -> bool: ...
    def raise_if_cancelled(self) -> None: ...
def check_cancelled(token: CancellationToken | None) -> None: ...
```

New module `quicken_helper/controllers/task_runner.py`:

```python
type TaskStatus = Literal["succeeded", "failed", "cancelled"]
@dataclass(frozen=True)
class TaskOutcome[T]: status: TaskStatus; value: T | None = None; error: BaseException | None = None
class TaskHandle[T]: cancel(); done() -> bool; outcome() -> TaskOutcome[T]; add_done_callback(callback)
class InlineExecutor(Executor): submit(fn, /, *args, **kwargs) -> Future[T]
class TaskRunner:
    def __init__(self, executor: Executor) -> None: ...
    def submit[T](self, operation: Callable[[ProgressReporter, CancellationToken], T], *,
                  progress: ProgressReporter = NULL_PROGRESS,
                  cancellation: CancellationToken | None = None) -> TaskHandle[T]: ...
    def shutdown(self) -> None: ...
def create_thread_pool_runner(*, max_workers: int = 1) -> TaskRunner: ...
```

Example (sidecar-style use; illustrative only):

```python
runner = create_thread_pool_runner()
handle = runner.submit(
    lambda progress, token: session.load_qif(path, progress=progress, cancellation=token),
    progress=my_thread_safe_reporter,
)
handle.add_done_callback(post_outcome_to_request_loop)
```

## Data & State

- Data transformations and invariants: a session is committed only after an operation completes; a raised exception (cancellation or other) leaves `DataSession` fields and the `MatchSession` registry unchanged, except for the existing `load_qif` handling of parse errors described under `### Reporter exceptions`.
- Caching or persistence details: `DataSession` caching is unchanged; a cache hit makes no reporter call.
- Migration or backfill requirements: none.

## Constraints & Risks

- Tests use no real thread waits, no `sleep`, and no wall-clock reads (`.claude/rules/general-unit-test.md` `## Determinism Infrastructure`). The runner is tested through `InlineExecutor` and a manual executor double defined in `tests/controllers/test_task_runner.py`. The thread-pool factory is tested only by construction and `shutdown()` without submitting work; `ThreadPoolExecutor` starts no thread until `submit`.
- No temporary files in tests; file reads go through monkeypatched seams with in-memory content.
- `tests/test_import_side_effects.py` keeps passing.
- Pyright strict may reject the `Executor.submit` override signature; the first task that creates `task_runner.py` runs Pyright before tests (research `## Pre-Mortem`).
- File size: `qif_file_parser_emitter.py` (635 lines) and `match_excel.py` (512 lines) are above the 500-line guidance tier, and `match_session.py` (465 lines) is close to it. Additions are kept to the minimum in research `### 3.4`; the `auto_match` per-transaction selection is extracted into one private helper.
- Batch budget: the change touches more than three Python production files, so the orchestrator selects the large route.
- No edit to `quicken_helper/gui_viewers/`, `tests/gui_viewers/test_merge_tab.py`, `pyproject.toml`, `poetry.lock`, or `.github/`. No new dependency, coverage exclusion, pragma, `# noqa`, or `# type: ignore`.

## Implementation Strategy

- Production files added: `quicken_helper/utilities/progress.py`, `quicken_helper/controllers/task_runner.py`.
- Production files modified: `quicken_helper/controllers/data_session.py`, `quicken_helper/controllers/qif_loader.py`, `quicken_helper/controllers/match_excel.py`, `quicken_helper/controllers/match_session.py`, `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py`.
- `progress.py` lives under `utilities` because `data_model` imports it and `data_model` does not depend on `controllers`. `quicken_helper/utilities/__init__.py` is not changed.
- Test files added: `tests/utilities/test_progress.py`, `tests/controllers/test_task_runner.py`, `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_progress.py`, `tests/controllers/test_qif_loader_progress.py`, `tests/controllers/test_match_excel_progress.py`, `tests/controllers/test_match_session_progress.py`.
- Test files modified: `tests/controllers/test_data_session.py` (stub signatures and cancellation tests) and `tests/controllers/test_qif_loader_protocol.py` (stub signatures only).
- Intentional test updates (stub signatures widened to accept `progress` and `cancellation`, for example through `**_kwargs`), with no assertion changed:
  - `tests/controllers/test_data_session.py`: `QifLoaderRecorder.__call__` and `ExcelRecorder.load_excel_rows`.
  - `tests/controllers/test_qif_loader_protocol.py`: `fake_parse_qif_unified` (line 56), the `lambda p, encoding="utf-8"` stubs at lines 139, 160, and 177, and `fake_parse` (line 216).
- Dependency changes: none; only `concurrent.futures`, `threading`, `dataclasses`, and `typing` from the standard library.
- Logging: no new log statements are required; cancellation in `load_excel_rows` is not logged through `log.exception`.
- Rollout: callers that omit the new parameters are unaffected; no feature flag.

## Acceptance Criteria

Evidence paths are relative to `.dev/active/0040-phase-12-background-tasks-progress-hooks/`.

### Progress and cancellation module

- [ ] AC-1: `quicken_helper/utilities/progress.py` defines `ProgressReporter` (a `typing.Protocol` with `start(total, *, label="")`, `advance(count=1)`, and `finish()`), `NullProgressReporter`, `NULL_PROGRESS`, `CancellationToken`, `check_cancelled`, and `OperationCancelledError` (a subclass of `Exception`), with the signatures in `## API / CLI Surface`. Verification: tests in `tests/utilities/test_progress.py` call each method of `NULL_PROGRESS` with determinate and `None` totals and assert a `None` return and no exception, and assert `issubclass(OperationCancelledError, Exception)`; Pyright strict reports 0 errors.
- [ ] AC-2: `CancellationToken` starts uncancelled, `cancel()` sets it and is idempotent, `raise_if_cancelled()` raises `OperationCancelledError` only when set, and `check_cancelled` does nothing for `None` or an uncancelled token and raises for a cancelled token. Verification: tests in `tests/utilities/test_progress.py` cover each state and each `check_cancelled` input.

### Task runner

- [ ] AC-3: `TaskRunner.submit` over `InlineExecutor` yields `TaskOutcome(status="succeeded", value=<return value>, error=None)` for an operation that returns, and `done()` is `True` after `submit` returns. Verification: test in `tests/controllers/test_task_runner.py`.
- [ ] AC-4: An operation that raises an exception other than `OperationCancelledError` yields `status="failed"`, `value=None`, and an `error` that is the same object as the raised exception (`is` comparison). Verification: test in `tests/controllers/test_task_runner.py`.
- [ ] AC-5: Cancellation during a run: an operation whose reporter's `advance` cancels the token after a chosen item, and which checks the token before each item, yields `status="cancelled"` with `value` and `error` both `None`, and the reporter receives `finish` exactly once. Verification: test in `tests/controllers/test_task_runner.py` using `InlineExecutor` and a recording reporter.
- [ ] AC-6: Cancellation before start: with the manual executor double, `TaskHandle.cancel()` on a pending task cancels the future, sets the token, and yields `status="cancelled"`; running the queue afterwards does not invoke the operation. Verification: test in `tests/controllers/test_task_runner.py` asserting the operation's call count is zero.
- [ ] AC-7: `TaskHandle.outcome()` raises `RuntimeError` on a pending task without blocking; `TaskHandle.cancel()` after completion leaves the outcome unchanged. Verification: tests in `tests/controllers/test_task_runner.py` using the manual executor double and `InlineExecutor`.
- [ ] AC-8: `add_done_callback` calls the callback once with the outcome, both when registered before completion (manual executor double, invoked when the queue runs) and when registered after completion (invoked immediately). Verification: tests in `tests/controllers/test_task_runner.py` recording each callback invocation.
- [ ] AC-9: When `cancellation` is supplied to `submit`, the operation receives that same token object; when it is omitted, the operation receives a new uncancelled `CancellationToken`. Verification: tests in `tests/controllers/test_task_runner.py` with identity and state assertions.
- [ ] AC-10: `TaskRunner.shutdown()` calls the injected executor's `shutdown`; `create_thread_pool_runner()` returns a `TaskRunner` whose executor is a `ThreadPoolExecutor`, and `create_thread_pool_runner(max_workers=0)` raises `ValueError`. Verification: tests in `tests/controllers/test_task_runner.py` that construct and shut down the factory runner without calling `submit` on it.

### Hooked operations

- [ ] AC-11: QIF parse reporting: for QIF text containing `n` transaction entries, a `QifFileParserEmitter` constructed with a recording reporter records `start(n, label=<str>)`, then `n` calls of `advance(1)`, then `finish()`, and the parsed result equals the result of a parser constructed without the hook parameters. Verification: tests in `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_progress.py`, including `n` equal to 0.
- [ ] AC-12: QIF parse cancellation: a token cancelled by the reporter after item `k` raises `OperationCancelledError` before entry `k + 1` is parsed, records exactly `k` `advance` calls, and records `finish()` exactly once; an already-cancelled token raises after `start` with zero `advance` calls and one `finish()`. Verification: tests in `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_progress.py`.
- [ ] AC-13: `parse_qif_unified_protocol` and `load_transactions_with_stats` forward `progress` and `cancellation` to the parser, and `load_transactions_with_stats` re-raises `OperationCancelledError` instead of returning a `ParseStats` error, while other exceptions still return a `ParseStats` error. The pass-through test is recorded as failing before the production change. Verification: tests in `tests/controllers/test_qif_loader_progress.py`; fail-before and pass-after runs recorded under `evidence/regression-testing/`.
- [ ] AC-14: Excel row reporting and cancellation: with `read_excel_df` monkeypatched to return an in-memory frame of `n` rows, `load_excel_rows` records `start(n, label=<str>)`, `n` calls of `advance(1)`, and `finish()`; a token cancelled before the read raises `OperationCancelledError` without calling `read_excel_df` or `start`; a token cancelled during the read raises after the read and before `start`; a token cancelled by the reporter after row `k` raises with exactly `k` `advance` calls and one `finish()`; no cancellation path calls `log.exception`. Verification: tests in `tests/controllers/test_match_excel_progress.py` using `caplog` or a monkeypatched logger.
- [ ] AC-15: `DataSession.load_qif` and `DataSession.load_excel` forward `progress` and `cancellation` to their loaders; on `OperationCancelledError`, each field listed in `### Cancellation and session state` equals its value before the call, both for an empty session and for a session holding a previous load; a cache hit makes no reporter call. Verification: tests in `tests/controllers/test_data_session.py`.
- [ ] AC-16: `MatchSession.auto_match` reporting: with `m` bank transactions, a recording reporter records `start(m, label=<str>)`, `m` calls of `advance(1)` (including transactions with no candidate or a score below the threshold), and `finish()`; the returned pairs and `pair_indices()` equal those of a call without the hook parameters on an identically constructed session. Verification: tests in `tests/controllers/test_match_session_progress.py`, including `m` equal to 0.
- [ ] AC-17: `MatchSession.auto_match` cancellation midway leaves `pair_indices()` equal to its value before the call, including manual pairs created with `manual_match`, and calls `finish()` once. The test is recorded as failing before the production change. Verification: test in `tests/controllers/test_match_session_progress.py`; fail-before and pass-after runs recorded under `evidence/regression-testing/`.
- [ ] AC-18: Reporter exceptions are not swallowed by the hooks: a reporter whose `advance` raises a `RuntimeError` makes `auto_match` raise that error with `pair_indices()` unchanged, makes `load_excel_rows` re-raise it, and makes `load_transactions_with_stats` return a `ParseStats` error; in each case `finish()` is called once. Verification: tests in `tests/controllers/test_match_session_progress.py`, `tests/controllers/test_match_excel_progress.py`, and `tests/controllers/test_qif_loader_progress.py`.
- [ ] AC-19: Behavior without a reporter is unchanged: every existing test in `tests/controllers/`, `tests/data_model/`, and `tests/gui_viewers/` passes with no change other than the stub signature updates named in `## Implementation Strategy`, and no assertion in an existing test is altered. Verification: final pytest gate under `evidence/qa-gates/` and review of the test diff.
- [ ] AC-20: The class docstrings of `DataSession` and `MatchSession` state that a session must not be used from two threads at once, and the docstrings of `ProgressReporter`, `TaskRunner`, `TaskHandle.add_done_callback`, and `InlineExecutor.submit` state the thread-safety, callback-thread, and executor-boundary semantics in `## Behavior`. Verification: review of the diff in the feature review.

### Determinism and repository constraints

- [ ] AC-21: New and modified tests contain no `time.sleep`, no `threading.Thread`, no wall-clock read, no timed wait, no `submit` on a thread-pool runner, and no temporary file or directory (`tmp_path`, `tmpdir`, `tempfile`). Verification: Grep of the added and modified test files, recorded under `evidence/qa-gates/`.
- [ ] AC-22: No module creates an executor, a thread, or a token at import time, and `tests/test_import_side_effects.py` passes. Verification: final pytest gate under `evidence/qa-gates/` and review of the module bodies of `progress.py` and `task_runner.py`.
- [ ] AC-23: The branch diff against the pull request base contains no change to any file under `quicken_helper/gui_viewers/` or `.github/`, to `tests/gui_viewers/test_merge_tab.py`, `pyproject.toml`, or `poetry.lock`, and adds no dependency, coverage exclusion, `# pragma: no cover`, `# noqa`, `# type: ignore`, or `# pyright: ignore`. Verification: `git diff --name-only` and a Grep of the diff, recorded under `evidence/qa-gates/`.

### Quality gates

- [ ] AC-24: Each new or modified production file (`quicken_helper/utilities/progress.py`, `quicken_helper/controllers/task_runner.py`, `quicken_helper/controllers/data_session.py`, `quicken_helper/controllers/qif_loader.py`, `quicken_helper/controllers/match_excel.py`, `quicken_helper/controllers/match_session.py`, `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py`) has line coverage of at least 85% and branch coverage of at least 75%, and no changed line in a modified file loses coverage relative to the Phase 0 baseline. Verification: per-file figures from the final coverage run under `evidence/qa-gates/`, compared with the Phase 0 baseline under `evidence/baseline/`.
- [ ] AC-25: Repository totals in the final coverage run are at least 85% line and 75% branch, as stated in `CLAUDE.md` `## Coverage Thresholds`. Verification: totals from `artifacts/python/coverage.json` recorded under `evidence/qa-gates/`.
- [ ] AC-26: `poetry run black --check .`, `poetry run ruff check --no-fix`, and `poetry run pyright` (strict, 0 errors) each pass in one clean toolchain pass, followed by the full test suite through `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest` with exit code 0. Verification: final QA gate records under `evidence/qa-gates/`.
- [ ] AC-27: Each new production and test file has fewer than 500 logical lines, and each modified production and test file has fewer than 700 logical lines. Verification: measured line counts recorded under `evidence/qa-gates/`.
- [ ] AC-28: The pull request body states that the Tk interface is unchanged and its operations still block the Tk thread, that the task runner has no production caller until the sidecar exists, and lists the excluded operations from `## Scope Revisions`. Verification: the pull request body text recorded under `evidence/other/`.
- [ ] AC-29: Workflow `CI` concludes `success` on the pull request head commit, including `CI Required Gate`. This criterion is CI-dependent: the item orchestrator verifies it at the CI green gate and checks it off then. Verification: CI run identifier, head SHA, and conclusion recorded under `evidence/qa-gates/`.

## Test Conditions Mapping

| Seeded test condition (from `issue.md`) | Criteria |
|---|---|
| Unit coverage of the progress protocol and the fake runner | AC-1 to AC-10, AC-24 |
| Cancellation midway through a load and a match | AC-12, AC-14, AC-15, AC-17 |
| Error propagation from a background operation to the caller | AC-4, AC-18 |

## Definition of Done

The feature is done when every criterion in `## Acceptance Criteria` is checked off with its evidence recorded, and the checkbox items in `user-story.md` are checked off.

## Follow-ups (for the orchestrator)

These items are outside this issue. The orchestrator may record each as a potential item under `.dev/potential/`.

- Sidecar wiring: connect `TaskRunner`, `ProgressReporter`, and `CancellationToken` to the Python sidecar of the replacement GUI, including marshaling of reporter calls and outcomes onto the sidecar's request loop and one-task-per-session ownership.
- Export hooks: progress and cancellation for `io_service.write_qif` and `write_csv` (`legacy/qif_writer.py`), which require a write-to-temporary-and-replace design so that cancellation leaves no partial file.
- Conversion hooks: progress and cancellation for the load, filter, and write steps behind `ConvertTab.run_conversion`, moved out of the Tk tab.
- Apply-and-save hooks: progress and cancellation for `apply_excel_splits` and the write in `MergeTab._m_apply_and_save`, which require a copy design because bank transactions are mutated before the write.
- Category matching hooks: `CategoryMatchSession.auto_match` and `fuzzy_autopairs`.
- Duplicate QIF file read: `parse_qif_unified_protocol` and `load_transactions_with_stats` read the file twice (research `### 3.5`).
- Optional `DataSession` split into a pure compute step and a commit step that a request loop applies (research `### 4.6`).
