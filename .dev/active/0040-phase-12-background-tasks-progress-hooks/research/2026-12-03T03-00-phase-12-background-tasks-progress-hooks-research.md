# Research: Phase 12.2 Backgroundable Tasks and Progress Hooks (Issue #40)

- Issue: #40
- Branch: feature/phase-12-background-tasks-progress-hooks-40
- Research stamp: 2026-12-03T03-00 (supplied by the orchestrator; the researcher has no clock)
- Inputs read: `.dev/active/0040-phase-12-background-tasks-progress-hooks/issue.md`, `spec.md` (Draft 0.1), `CLAUDE.md`, `.claude/rules/python.md`, `.claude/rules/general-unit-test.md`, `.claude/skills/execution-environment/SKILL.md`, and the production and test files cited below.

Marking convention: **[Verified]** means confirmed by reading the cited file or source; **[Assumption]** means not confirmed by a tool and to be confirmed during planning or execution.

## Summary

- No production module uses threads, executors, `after` scheduling, `asyncio`, or a queue; every long operation runs synchronously on the caller's thread. **[Verified]** (a search of `quicken_helper/` for `threading|Thread|concurrent|\.after\(|after_idle|ThreadPool|Executor|asyncio|queue` returned no match.)
- Recommended design: a toolkit-independent progress and cancellation module in `quicken_helper/utilities/progress.py` (option a), plus a thin task runner over an injected `concurrent.futures.Executor` in `quicken_helper/controllers/task_runner.py` (option b, reduced). Generator-based progress (option c) is rejected.
- Operations that accept a reporter and a cancellation token in this change: QIF transaction parsing (through `DataSession.load_qif`), Excel row loading (through `DataSession.load_excel`), and `MatchSession.auto_match`. Export, conversion, and category matching are excluded.
- No Tk wiring in this change.
- Seven production files (two new, five modified) and a mandatory large-path route for the Python batch budget.
- Value statement: the progress protocol and the per-operation hooks are usable immediately by any caller. The thread-pool runner and the task handle have no production caller until the sidecar (or a later GUI) exists; they are included only because the draft acceptance criteria require cancellation and error-propagation tests through a runner. See `## Owner Decision Points`.

## 1. Current State Analysis

### 1.1 Load paths

| Operation | Location | Loop where progress can be reported | Total known up front | Mutates shared state before completion | Caller today |
|---|---|---|---|---|---|
| `DataSession.load_qif` | `quicken_helper/controllers/data_session.py:58-73` | None itself; delegates to the loader | n/a | No. The loader result is assigned to `qif_txns`, `qif_path`, `qif_stats` only after `load_transactions_with_stats` returns (lines 62-65). **[Verified]** | `merge_tab.py:346`; `convert_tab.py` reads the cache only (lines 289-299) |
| `load_transactions_with_stats` | `quicken_helper/controllers/qif_loader.py:68-114` | None; reads the file (lines 97-101), then calls `parse_qif_unified_protocol` (line 104), which reads the file a second time (lines 46-49) | n/a | No shared state; returns locals | `data_session.py:62`; `merge_tab.py:355` and `convert_tab.py:315` by `getattr` |
| QIF parse | `QifFileParserEmitter.parse` → `_parse` → `parse_transactions`, `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py:53-66, 604-630` | `parse_transactions` loop over `entries` (lines 612-614); `entries` is fully built at line 610 before the loop, so the total is known. The accounts, tags, and categories loops (comprehensions at lines 368-372, 383-387, 452-456) are small lists. | Yes, `len(entries)` | No. Builds a fresh `QuickenFile` (line 621) and returns it; the parser sets `self._PATTERN` (line 59), which is per-instance, and `qif_loader.py:50` creates one parser per call. **[Verified]** | `qif_loader.py:51` |
| Excel row load | `match_excel.load_excel_rows`, `quicken_helper/controllers/match_excel.py:149-216` | `for pos, (_, r) in enumerate(df.iterrows())` (line 191); preceded by `read_excel_df` (line 176), a single `pandas.read_excel` call (`quicken_helper/utilities/excel_io.py:26`) that cannot report progress or be interrupted | Yes, `len(df)` after the read | No; returns a local list | `data_session.py:79`; `match_excel.py:114, 140`; `merge_tab.py:400` |
| Excel grouping and mapping | `match_excel.group_excel_rows` (lines 219-255); `map_group_to_excel_txn` comprehension at `data_session.py:81` | Two dictionary loops; linear and inexpensive | Yes | No | as above |
| `DataSession.load_excel` | `data_session.py:75-96` | None itself | n/a | No. Rows, groups, and transactions are computed into locals (lines 79-81) and assigned together (lines 82-85). **[Verified]** | `merge_tab.py:396` |

Observation [Verified]: `load_transactions_with_stats` catches every `Exception` (`qif_loader.py:110-112`) and converts it into a `ParseStats` error with an empty transaction list. A cancellation exception derived from `Exception` would be silently converted into a "parse error" result unless the handler lets it pass. `load_excel_rows` catches every exception, logs it with `log.exception`, and re-raises (`match_excel.py:214-216`), so cancellation would propagate but be logged as a failure.

### 1.2 Matching paths

| Operation | Location | Loop | Total known | Mutates shared state before completion | Caller today |
|---|---|---|---|---|---|
| `MatchSession.auto_match` | `quicken_helper/controllers/match_session.py:300-358` | `for bi, bt in enumerate(self._bank_txns)` (line 334); inner `compare_txn` loop over same-amount candidates (lines 344-346) | Yes, `len(self._bank_txns)` | **Yes.** `self._links.clear()` runs at line 325 before the loop, and `self._links.link(bi, best_j)` runs inside it (line 355). An interruption mid-loop would leave the registry cleared and partly refilled. **[Verified]** | `merge_tab.py:466`; `match_excel.py:145` (`run_excel_qif_merge`) |
| `MatchSession.__init__` coercion | `match_session.py:83-90, 185-186` | `_coerce_txns` loop | Not always (`Iterable[object]`) | Constructs the object; no prior state | `merge_tab.py:429`; `match_excel.py:143, 283` |
| `MatchSession.nonmatch_reason` | `match_session.py:401-443` | One bank transaction against all Excel transactions | Yes | No | GUI on demand |
| `CategoryMatchSession.auto_match` | `quicken_helper/controllers/category_match_session.py:82-98` | Delegates to `fuzzy_autopairs` (`match_excel.py:379-410`), an O(n·m) `SequenceMatcher` double loop | Yes (`len(qif_cats) * len(excel_cats)`) | Links pairs into the registry one at a time after `fuzzy_autopairs` returns (lines 97-98); the long part is pure | `category_popout.py` |
| `match_helpers._flatten_qif_txns` | `quicken_helper/controllers/match_helpers.py:22-70` | Legacy dict flattening | Yes | No | legacy shim `match_excel._flatten_qif_txns` |

### 1.3 Conversion and export

| Operation | Location | Loop | Mutation | Caller |
|---|---|---|---|---|
| `ConvertTab.run_conversion` | `quicken_helper/gui_viewers/convert_tab.py:359-445` | Sequential steps: load (line 398), `filter_date_range` (line 405), `apply_multi_payee_filters` (line 412), write (lines 423-439). Progress today is text lines through `logln`, which calls `update_idletasks()` (line 254) to repaint during the blocking call. | Writes the output file | Tk button |
| Filters | `quicken_helper/gui_viewers/helpers.py:75-195` | Linear loops over transactions | None (pure) | `convert_tab.py` |
| `io_service.write_qif` / `write_csv` | `quicken_helper/controllers/io_service.py:83-161` | Delegates to `legacy/qif_writer.py` (`write_qif` loop at line 439; CSV loops at lines 233, 284, 328, 367) | Writes directly to the destination path | `convert_tab.py:423-432`; `merge_tab.py:556` |
| `MergeTab._m_apply_and_save` | `quicken_helper/gui_viewers/merge_tab.py:527-561` | `apply_excel_splits` (`match_excel.py:477-511`) mutates bank transactions in place, then writes | Mutates bank transactions before the write | Tk button |

### 1.4 Existing asynchrony and callbacks

- Threads, executors, `after`, `after_idle`, `asyncio`, queues: none. **[Verified]**
- Callbacks: only dependency-injection callables (`Callable` parameters in `app.py:145-146`, `category_popout.py:18-19`, `config_logging.py:144-145`, `qif_file_parser_emitter.py:48`), none of which report progress. **[Verified]**
- The only responsiveness measure is `ConvertTab.logln` calling `update_idletasks()` (`convert_tab.py:254`). **[Verified]**

## 2. Candidate Approaches

### 2.1 Recommended: progress protocol and cancellation token (option a) with a thin executor-backed runner (option b, reduced)

Description: operations accept two optional keyword-only parameters, a `ProgressReporter` and a `CancellationToken`. They check the token cooperatively once per loop item and report through the reporter. A separate runner submits a callable to an injected `concurrent.futures.Executor` and returns a handle that delivers a success, failure, or cancellation outcome. The thread pool is one factory function; the runner logic is exercised through a synchronous executor.

Advantages:
- The core has no GUI or event-loop dependency; a sidecar marshals reporter calls onto its own loop (for example `asyncio` `call_soon_threadsafe`), and a Tk caller could poll a queue with `after`. **[Verified by design; no toolkit import is needed.]**
- Existing callers are unaffected: defaults preserve behavior, and `merge_tab.py` and `convert_tab.py` keep their current calls.
- Uses only the standard library (`concurrent.futures`, `threading.Event`); no new dependency.
- The runner can be tested with no thread by injecting a synchronous executor.

Limitations:
- Cancellation is cooperative: `pandas.read_excel` (`excel_io.py:26`) and the file reads in `qif_loader.py` cannot be interrupted; the token is checked before and after them.
- `DataSession` mixes computation and commit. A background `load_qif` assigns attributes on the worker thread; concurrent access from another thread is not safe (see `### 4.6`).

Alignment with repository conventions: protocols in `typing.Protocol` (`.claude/rules/python.md` `### Strong typing by default`), keyword parameters with defaults (`.claude/rules/general-code-change.md` `## Public APIs and Compatibility`), injected seams instead of patching (`### Dependency seams`).

### 2.2 Rejected alternatives

- Generator-based progress (option c): each long operation would become a generator that yields progress events and returns its value through `StopIteration`. This changes the return type of every touched public function, forces every existing caller (`merge_tab.py`, `convert_tab.py`, `match_excel.run_excel_qif_merge`) to drive the generator, and conflicts with the rule that `merge_tab.py` may not grow and that `convert_tab.py` should not be edited. Rejected.
- Full task-runner abstraction as a `TaskRunner` protocol with three separate implementations (inline, thread-pool, fake): the inline and fake behaviors are both expressible as executors (`concurrent.futures.Executor` subclasses), so separate runner classes would duplicate the outcome-mapping logic. Reduced to one runner class over an injected executor.

## 3. Recommended Design

### 3.1 Module locations and layering

- `quicken_helper/utilities/progress.py` (new). It must live under `utilities`, not `controllers`, because the QIF parser in `data_model` imports it, and `data_model` already depends on `quicken_helper.utilities` (`qif_file_parser_emitter.py:21-24`) but not on `controllers`. **[Verified]**
- `quicken_helper/controllers/task_runner.py` (new).
- `quicken_helper/utilities/__init__.py` re-exports nothing new (keeps the change out of that file). **[Verified: the package `__init__` lists explicit names only, lines 1-23.]**

### 3.2 Public API of `quicken_helper/utilities/progress.py`

```python
class OperationCancelledError(Exception):
    """Raised by an operation that observed a cancellation request."""

@runtime_checkable  # optional; only if a test or caller needs isinstance
class ProgressReporter(Protocol):
    def start(self, total: int | None, *, label: str = "") -> None: ...
    def advance(self, count: int = 1) -> None: ...
    def finish(self) -> None: ...

class NullProgressReporter:
    """No-op reporter; stateless and safe to share across threads."""
    def start(self, total: int | None, *, label: str = "") -> None: ...
    def advance(self, count: int = 1) -> None: ...
    def finish(self) -> None: ...

NULL_PROGRESS: ProgressReporter = NullProgressReporter()

class CancellationToken:
    """Thread-safe, one-way cancellation flag backed by threading.Event."""
    def cancel(self) -> None: ...
    @property
    def is_cancelled(self) -> bool: ...
    def raise_if_cancelled(self) -> None: ...  # raises OperationCancelledError

def check_cancelled(token: CancellationToken | None) -> None:
    """Raise OperationCancelledError when token is not None and is cancelled."""
```

Contract decisions:
- Cancellation is not a reporter method. The draft (`issue.md:18`) lists "cancel" on the protocol; a reporter is an output channel, and the token is an input signal, so they are separate objects.
- `start` is called once per operation, with `total=None` for an indeterminate count. `advance` is called after each processed item. `finish` is called only on successful completion; cancellation and failure are conveyed by the raised exception and, through the runner, by the outcome.
- Operation parameters: `progress: ProgressReporter = NULL_PROGRESS` and `cancellation: CancellationToken | None = None`, both keyword-only. The shared default reporter is stateless; the token default is `None` because a shared token instance would be mutable global state.
- Exception base: `OperationCancelledError(Exception)`, following the Python convention for user-defined exceptions and the precedent of `concurrent.futures.CancelledError`. The two broad handlers on the selected paths receive an explicit pass-through clause placed before them: `qif_loader.py:110` (otherwise cancellation becomes a parse error) and `match_excel.py:214` (otherwise cancellation is logged as a load failure). Deriving from `BaseException` (the `asyncio.CancelledError` choice) would bypass both handlers without edits but also bypasses every `except Exception` boundary in the GUI tabs; it is not recommended.
- Thread safety of reporters: operations call the reporter on the thread that runs the operation, which is a worker thread under the thread-pool runner. A reporter implementation must therefore be thread-safe or must marshal each call to its own loop; operations hold no lock while calling it. The reporter is called once per item; a reporter that forwards to a UI or a socket is responsible for its own throttling.
- `CancellationToken` uses `threading.Event`; constructing one starts no thread. **[Verified: `threading.Event` is a condition-variable flag.]**

### 3.3 Public API of `quicken_helper/controllers/task_runner.py`

```python
type TaskStatus = Literal["succeeded", "failed", "cancelled"]

@dataclass(frozen=True)
class TaskOutcome[T]:
    status: TaskStatus
    value: T | None = None
    error: BaseException | None = None

class TaskHandle[T]:
    def __init__(self, future: Future[T], token: CancellationToken) -> None: ...
    def cancel(self) -> None          # token.cancel(); future.cancel() (effective only before start)
    def done(self) -> bool
    def outcome(self) -> TaskOutcome[T]   # raises RuntimeError when not done; never blocks
    def add_done_callback(self, callback: Callable[[TaskOutcome[T]], None]) -> None

class InlineExecutor(Executor):
    """Runs each submitted callable synchronously inside submit()."""
    def submit(self, fn, /, *args, **kwargs) -> Future[T]: ...

class TaskRunner:
    def __init__(self, executor: Executor) -> None: ...
    def submit[T](
        self,
        operation: Callable[[ProgressReporter, CancellationToken], T],
        *,
        progress: ProgressReporter = NULL_PROGRESS,
        cancellation: CancellationToken | None = None,
    ) -> TaskHandle[T]: ...
    def shutdown(self) -> None: ...

def create_thread_pool_runner(*, max_workers: int = 1) -> TaskRunner:
    """Return a TaskRunner over ThreadPoolExecutor(max_workers, thread_name_prefix=...)."""
```

Behavior:
- Outcome mapping, in one private function: a cancelled future, or a future whose exception is `OperationCancelledError`, maps to `cancelled`; any other exception maps to `failed` with `error` set; otherwise `succeeded` with `value`. This is the "error propagation from a background operation to the caller" condition (`issue.md:38`).
- `outcome()` never blocks; callers wait through `add_done_callback`. This keeps the API free of timed waits and keeps every test deterministic.
- Callbacks run on the thread that completes the future (the worker thread), or immediately on the calling thread when the future is already done. **[Verified: standard `concurrent.futures.Future.add_done_callback` semantics.]** The sidecar is responsible for posting the outcome to its request loop.
- `cancellation` may be supplied by the caller so that a reporter or a test can hold the same token; when it is `None` the runner creates one.
- `InlineExecutor.submit` mirrors `concurrent.futures.thread._WorkItem.run`: it calls `future.set_running_or_notify_cancel()`, runs the callable, and records the result or the exception with `set_exception`. The CPython worker catches `BaseException` at the same point. **[Verified: `Lib/concurrent/futures/thread.py` (3.12) `_WorkItem.run` uses `except BaseException as exc: self.future.set_exception(exc)`.]** Ruff's selected rule families (`E, F, I, B, UP, S, TID, TCH`, `pyproject.toml:55-64`) do not include `BLE`, so no suppression is needed. **[Verified]** The docstring must state that this handler is the executor boundary.
- Overriding `Executor.submit` under Pyright strict requires a signature compatible with the typeshed `ParamSpec` form. **[Assumption: to be confirmed by a Pyright run in the first task.]**
- Import side effects: neither module may create an executor, a thread, or a token at import. `NULL_PROGRESS` is a stateless instance and is acceptable. `ThreadPoolExecutor.__init__` starts no thread; threads start in `submit` through `_adjust_thread_count`. **[Verified: CPython 3.12 `Lib/concurrent/futures/thread.py`.]** `tests/test_import_side_effects.py` checks only logging configuration and file handlers (lines 63-100), and it executes every module body, so the new modules are covered by it automatically. **[Verified]**

### 3.4 Changes to existing operations

| File | Change | Unchanged-state guarantee |
|---|---|---|
| `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py` | Constructor gains keyword-only `progress` and `cancellation` (stored on the instance, beside the existing `make_file`, line 48). `parse_transactions` (lines 604-615) calls `progress.start(len(entries), label=...)`, then per entry `check_cancelled`, parse, `advance`, then `finish`. The `IParserEmitter.parse(unparsed_string)` signature is unchanged. | Returns a new `QuickenFile`; no shared state. |
| `quicken_helper/controllers/qif_loader.py` | `parse_qif_unified_protocol` and `load_transactions_with_stats` gain the two keyword-only parameters and forward them; `load_transactions_with_stats` adds `except OperationCancelledError: raise` before `except Exception` (line 110). | Returns locals. |
| `quicken_helper/controllers/match_excel.py` | `load_excel_rows` gains the two parameters: `check_cancelled` before and after `read_excel_df`; `start(len(df))`; per row `check_cancelled` and `advance`; `finish`. Pass-through clause before `except Exception` (line 214). `build_session_from_paths` and `run_excel_qif_merge` are not changed. | Returns a local list. |
| `quicken_helper/controllers/data_session.py` | `load_qif` and `load_excel` gain the two parameters and forward them. No reordering is needed. | Already compute into locals and commit after the call returns (lines 62-65, 79-85). **[Verified]** A cache hit (lines 67-72, 92-95) does not call the reporter; the planner decides whether a cache hit reports `start(0)`/`finish()` (recommended: no call, documented). |
| `quicken_helper/controllers/match_session.py` | `auto_match` gains the two keyword-only parameters after `min_score`. The loop links into a local `CrossReferenceRegistry[int, int]` and filters candidates against it (replacing `self._links.has_right` at line 338 and `self._links.link` at line 355); after the loop, `self._links.replace_all(proposed.snapshot())`. `self._links.clear()` at line 325 is removed because `replace_all` clears after validation (`cross_reference_registry.py:187-225`). Extract the per-bank-transaction selection into a private helper returning `int | None` so that `advance` runs once per bank transaction without duplicating it on each `continue`. | The registry is touched once, after the last cancellation check. **[Verified that `replace_all` validates first and clears only on success.]** Existing tests pin the discard-manual-pairs behavior (`tests/controllers/test_match_session_registry.py:208-221`) and the return-equals-`pairs` behavior (lines 223-231); both remain true because `replace_all` replaces the whole content. |

### 3.5 Operations excluded from this change, with reasons

- Export (`io_service.write_qif`, `write_csv`, `legacy/qif_writer.py`): writes go directly to the destination path, so cancellation mid-write would leave a partial file. Correct cancellation needs a write-to-temporary-and-replace design, which is a separate decision; and the write is not the dominant cost relative to parsing. **[Assumption on relative cost; not measured.]**
- `ConvertTab.run_conversion` and `MergeTab._m_apply_and_save`: GUI code under the constraints stated in `## 5`; `apply_excel_splits` mutates bank transactions in place before the write (`match_excel.py:499-511`), so it cannot honor "unchanged state" without a copy design.
- `CategoryMatchSession.auto_match` and `fuzzy_autopairs`: category lists are usually short (names, not transactions). **[Assumption on typical size.]** Can be added later with the same parameters.
- `MatchSession.__init__` coercion and `nonmatch_reason`: linear or single-item work.
- `parse_qif_unified_protocol` and `load_transactions_with_stats` read the file twice (`qif_loader.py:97-104`, `46-49`). This is a pre-existing inefficiency, outside the scope of this issue; recorded for a follow-up.

## 4. Behavior Semantics

### 4.1 Success
`start(total)` once, `advance(1)` once per processed item (sum equals `total` for determinate operations), `finish()` once; the return value and session state equal those of a call without a reporter.

### 4.2 Cancellation before start
Through the runner with a pending future: `TaskHandle.cancel()` cancels the future; the operation never runs; outcome `cancelled`. Through a direct call with an already-cancelled token: `OperationCancelledError` is raised at the first check; the reporter may have received `start` but never `finish`.

### 4.3 Cancellation midway
The next `check_cancelled` raises `OperationCancelledError`; no further `advance`; no `finish`. `DataSession` fields and the `MatchSession` registry equal their values before the call.

### 4.4 Failure
Any other exception propagates unchanged from a direct call; through the runner the outcome is `failed` with the original exception object. `load_transactions_with_stats` keeps converting parse errors into `ParseStats` errors (existing behavior).

### 4.5 Ordering
Within an operation, `check_cancelled` runs before each item's work and `advance` after it. In `load_excel_rows`, the token is checked before and after the non-interruptible `read_excel_df`.

### 4.6 Concurrency constraint
`DataSession` and `MatchSession` have no locks. A caller must not call methods of the same session object from two threads at once; the sidecar should treat a session as owned by one in-flight task. This constraint goes into the class docstrings. A later change could split `DataSession` loads into a pure compute step and a commit step that the request loop applies; it is not needed for this issue.

## 5. Tk Wiring

Recommendation: none in this change. **[Verified constraints]**
- `quicken_helper/gui_viewers/merge_tab.py` is a file-size baseline file that may not grow, and `tests/gui_viewers/test_merge_tab.py` must not be edited (orchestrator constraint).
- `convert_tab.py` (177/236 lines = 75.00%, 30/58 branches = 51.72%), `app.py` (52/59 = 88.14%, 1/2 = 50.00%), and `scaling.py` (28/124 = 22.58%, 3/34 = 8.82%) are below at least one per-file threshold (Phase 0 table of issue #38, `.dev/active/0038-phase-12-cross-reference-registry/evidence/baseline/pytest-coverage-baseline.2026-12-03T02-20.md`). Any edit would require raising the whole file to 85% line and 75% branch.
- Tk wiring needs a queue polled with `after`, which adds GUI-thread code that is hard to test deterministically, for a GUI that the owner plans to replace.

Because the Tk tabs keep calling the operations with default arguments, GUI behavior is unchanged: operations still block the Tk thread, as today.

## 6. Requirements Mapping

| Draft acceptance criterion (`issue.md:24-27`) | Design element |
|---|---|
| Progress protocol and no-op default, with unit tests | `ProgressReporter`, `NullProgressReporter`, `NULL_PROGRESS`, `CancellationToken`, `check_cancelled`, `OperationCancelledError` in `utilities/progress.py`; `tests/utilities/test_progress.py` |
| `DataSession` loads and the matching sessions report progress, no behavior change without a reporter | `load_qif`, `load_excel`, and `MatchSession.auto_match` parameters; existing tests pass unchanged except for the stub signature updates listed in `## 7.2`. `CategoryMatchSession` is out of scope (`### 3.5`); the spec should narrow "the matching sessions" to `MatchSession.auto_match`. |
| Cancellation leaves session state unchanged, tested with a deterministic runner | Local registry plus `replace_all` in `auto_match`; existing compute-then-commit in `DataSession`; runner tests with `InlineExecutor` and a test-side manual executor |
| Coverage of new modules meets thresholds | Every branch of both new modules is reachable without threads (`## 7.1`) |

Proposed state model for the runner: `pending` → `running` → one of `succeeded`, `failed`, `cancelled`; `pending` → `cancelled` when `TaskHandle.cancel()` precedes the start. Transitions are those of `concurrent.futures.Future`.

Required file changes:

| File | Kind | Logical lines now | Projected |
|---|---|---|---|
| `quicken_helper/utilities/progress.py` | new | 0 | about 100 to 140 with docstrings **[Assumption]** |
| `quicken_helper/controllers/task_runner.py` | new | 0 | about 150 to 200 with docstrings **[Assumption]** |
| `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py` | modified | 635 (at or above the 500-line guidance tier) | about 650; stays below 700 **[Assumption]** |
| `quicken_helper/controllers/match_excel.py` | modified | 512 (at or above the 500-line guidance tier) | about 530 |
| `quicken_helper/controllers/match_session.py` | modified | 465 | about 490 to 500; at the 500-line guidance tier |
| `quicken_helper/controllers/qif_loader.py` | modified | 173 | about 185 |
| `quicken_helper/controllers/data_session.py` | modified | 97 | about 115 |

Line counts are the last line numbers shown by the Read tool for each file. **[Verified]** No file reaches the 700-line advisory tier or the 800-line hard limit.

## 7. Testing Implications

### 7.1 Deterministic testing of the runner (no thread, no sleep, no clock)

- Production `InlineExecutor` covers the runner's `submit`, the outcome mapping, `cancel`, `done`, `outcome`, and `add_done_callback`.
- A test-side `ManualExecutor(Executor)` defined in `tests/controllers/test_task_runner.py` queues submitted callables and runs them only on `run_next()`. It covers cancel-before-start (`future.cancel()` succeeds on a pending future), `outcome()` on a pending handle (raises `RuntimeError`), and a callback registered before completion.
- Mid-operation cancellation: the test creates the token, passes it to `submit`, and supplies a recording reporter whose `advance` cancels the token after the k-th call. The operation observes the token at its next check. This is deterministic on `InlineExecutor`.
- `create_thread_pool_runner`: test it by constructing the runner and calling `shutdown()` without submitting work, asserting the executor type. No thread is started because `ThreadPoolExecutor` starts threads only in `submit`. **[Verified: CPython 3.12 source.]** The factory is one or two lines, so the module still reaches full line coverage; no `ThreadPoolExecutor.submit` path runs in unit tests. A thread-backed test would need a real wait and is not permitted in the unit lane.
- No new dependency is required. **[Verified: only `concurrent.futures`, `threading`, `dataclasses`, `typing`.]**

### 7.2 Existing test stubs that must accept the new keyword parameters

Forwarding the parameters unconditionally changes the call shape seen by monkeypatched stubs. The stubs that would then raise `TypeError` are listed below (full enumeration in `## Numeric Derivation Evidence`):

- `tests/controllers/test_data_session.py`: `QifLoaderRecorder.__call__(self, path, encoding)` (lines 50-57) and `ExcelRecorder.load_excel_rows(self, path)` (lines 79-84).
- `tests/controllers/test_qif_loader_protocol.py`: `fake_parse_qif_unified(path, encoding)` (line 56), the three `lambda p, encoding="utf-8"` stubs (lines 139, 160, 177), and `fake_parse(path, encoding)` (line 216). The stubs `boom` (line 99) and `fake` (line 118) already accept `**_kw`.
- In `load_transactions_with_stats`, a `TypeError` from a stub is caught by the broad handler and becomes a stats error, so these tests would fail on their assertions rather than with a `TypeError`.

Not affected **[Verified]**: `tests/gui_viewers/test_merge_tab.py` replaces whole modules in `sys.modules` and `merge_tab.py` is unchanged; `tests/gui_viewers/test_merge_tab_actions.py:200-214` patches `load_transactions_with_stats` as called by `merge_tab.py` with `(path, encoding=...)`, which is unchanged; `tests/gui_viewers/test_convert_tab.py:338-351` installs `lambda p` stubs that already fail on the existing `encoding=` keyword, so the outcome does not change.

Alternative to editing the stubs: forward the parameters only when they differ from the defaults. That adds branches to three production functions to protect test doubles; not recommended.

### 7.3 Tests to add

- `tests/utilities/test_progress.py` (new): null reporter accepts every call; token initial state, `cancel` idempotence, `raise_if_cancelled`; `check_cancelled(None)` and both token states; exception type and message.
- `tests/controllers/test_task_runner.py` (new): succeeded, failed (original exception object preserved), cancelled through `OperationCancelledError`, cancelled before start, `outcome()` before completion, callback before and after completion, caller-supplied token, `shutdown`, factory.
- `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_progress.py` (new): reporter sequence equals `start(n)`, n × `advance`, `finish` for an n-transaction text; cancellation after k items raises and does not call `finish`; default construction unchanged.
- `tests/controllers/test_qif_loader_progress.py` (new): forwarding to the parser seam; `OperationCancelledError` passes through `load_transactions_with_stats` instead of becoming a stats error (fail-before candidate).
- `tests/controllers/test_match_excel_progress.py` (new): row-level reporting with a stubbed `read_excel_df`; token checked before and after the read; cancellation is not logged through `log.exception`.
- `tests/controllers/test_data_session.py` (modified): stub signatures (`## 7.2`); cancellation during `load_qif` and `load_excel` leaves every field equal to its prior value (both from an empty session and from a session holding a previous load).
- `tests/controllers/test_match_session_progress.py` (new): reporter sequence for `auto_match`; cancellation midway leaves `pair_indices()` equal to the prior value, including prior manual pairs; results with and without a reporter are equal (fail-before candidate: under the current code a mid-loop cancellation leaves the registry cleared).
- `tests/controllers/test_qif_loader_protocol.py` (modified): stub signatures only.

All reads go through monkeypatched seams with in-memory content; no temporary file is created (`.claude/rules/general-unit-test.md` `## External Dependencies`).

## 8. Constraints

### 8.1 Coverage of touched files (issue #38 final QA, consumed artifacts: `.dev/active/0038-phase-12-cross-reference-registry/evidence/qa-gates/final-qc-pytest.2026-12-03T02-36.md`, which states that all rows not listed there equal the Phase 0 table in `.dev/active/0038-phase-12-cross-reference-registry/evidence/baseline/pytest-coverage-baseline.2026-12-03T02-20.md`)

| File | Line | Branch | Below threshold | Size tier |
|---|---|---|---|---|
| `quicken_helper/controllers/data_session.py` | 52/52 = 100.00% | 4/4 = 100.00% | No | below 500 |
| `quicken_helper/controllers/qif_loader.py` | 40/40 = 100.00% | 0/0 | No | below 500 |
| `quicken_helper/controllers/match_excel.py` | 155/157 = 98.73% | 54/56 = 96.43% | No | 512 lines: at or above 500 |
| `quicken_helper/controllers/match_session.py` | 150/150 = 100.00% | 43/44 = 97.73% | No | 465 lines; projected near 500 |
| `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py` | 273/278 = 98.20% | 108/118 = 91.53% | No | 635 lines: at or above 500 |
| `quicken_helper/utilities/progress.py` | new | new | judged against 85%/75% | new |
| `quicken_helper/controllers/task_runner.py` | new | new | judged against 85%/75% | new |

Repository totals at that run: line 4082/4326 = 94.36%, branch 1215/1328 = 91.49%. **[Verified from the artifact.]** The percentages above are computed from the recorded counts. Main may have moved since issue #38; the Phase 0 baseline of this issue supersedes these figures.

### 8.2 Other constraints

- Batch budget: seven distinct Python production files exceed the direct-mode cap of three; the orchestrator must select the `large` route so that `.claude/hooks/enforce-python-batch-budget.ps1` does not deny the fourth file (`PYTHON_LARGE_PATH_REQUIRED`).
- `tests/test_import_side_effects.py` must keep passing: no module-level executor, thread, or logging configuration in the new modules.
- Pyright strict with `pythonVersion = "3.12"` (`pyproject.toml:96-98`): PEP 695 generics (`class TaskOutcome[T]`, `type TaskStatus = ...`) are available. **[Verified]**

## Numeric Derivation Evidence

### Claim N1: seven existing test stubs must change signature

- Complete Family: monkeypatched test doubles that replace `load_transactions_with_stats`, `parse_qif_unified_protocol`, or `load_excel_rows` at a call site that the recommended design changes to pass `progress` and `cancellation` (`data_session.py:62` and `:79`; `qif_loader.py:104`), and whose signatures reject those keyword arguments.
- Exhaustive Search Scope: every file under `tests/`.
- Inclusion Rules: the double is installed at a call site that receives the new keyword arguments, and its parameter list has no `**kwargs`.
- Exclusion Rules: doubles accepting `**kwargs`; doubles installed only for call sites that are not changed (`merge_tab.py`, `convert_tab.py` callers); doubles in modules replaced wholesale in `sys.modules`.
- Primary Search Strategy or Query Expression: Grep `load_excel_rows|load_transactions_with_stats|parse_qif_unified_protocol|QifFileParserEmitter\(` over `tests/`, then classify each hit.
- Primary Member Set: `test_data_session.py` `QifLoaderRecorder.__call__`; `test_data_session.py` `ExcelRecorder.load_excel_rows`; `test_qif_loader_protocol.py` line 56 `fake_parse_qif_unified`; line 139 lambda; line 160 lambda; line 177 lambda; line 216 `fake_parse`.
- Primary Count: 7.
- Cross-check Search Strategy or Query Expression: Grep `def (fake|boom|fake_parse|fake_parse_qif_unified)\(|lambda p` with two lines of context over `tests/controllers/test_qif_loader_protocol.py`, plus a full read of the recorder classes and `_install_qif`/`_install_excel` in `tests/controllers/test_data_session.py` (lines 31-117), and reads of `tests/gui_viewers/test_merge_tab.py:530-710`, `tests/gui_viewers/test_merge_tab_actions.py:190-214`, and `tests/gui_viewers/test_convert_tab.py:325-353` to confirm the exclusions.
- Cross-check Member Set: `QifLoaderRecorder.__call__(path, encoding)`; `ExcelRecorder.load_excel_rows(path)`; `fake_parse_qif_unified(path, encoding)`; `lambda p, encoding` at 139, 160, 177; `fake_parse(path, encoding)`; excluded: `boom(*_a, **_kw)`, `fake(*_a, **_kw)`, `test_merge_tab.py` module stubs, `test_merge_tab_actions.py` recorder, `test_convert_tab.py` `lambda p` stubs.
- Cross-check Count: 7.
- Member-set Comparison: the normalized sets (file plus stub identity) are identical; both strategies yield the same seven members and the same exclusions.

### Claim N2: seven production files change

- Complete Family: production files under `quicken_helper/` created or modified by the recommended design in `### 3.4` and `### 3.1`.
- Exhaustive Search Scope: the design tables of this document, checked against the production call chain of each selected operation.
- Inclusion Rules: a file that defines a new symbol or whose function signature or body changes.
- Exclusion Rules: callers that keep default arguments (`merge_tab.py`, `convert_tab.py`, `category_popout.py`).
- Primary Search Strategy or Query Expression: trace from each selected entry point (`DataSession.load_qif`, `DataSession.load_excel`, `MatchSession.auto_match`) down to the loop that reports progress, listing every function on the path that must forward parameters.
- Primary Member Set: `utilities/progress.py`, `controllers/task_runner.py`, `controllers/data_session.py`, `controllers/qif_loader.py`, `data_model/qif_parsers_emitters/qif_file_parser_emitter.py`, `controllers/match_excel.py`, `controllers/match_session.py`.
- Primary Count: 7.
- Cross-check Search Strategy or Query Expression: Grep of `quicken_helper/gui_viewers/` for `load_qif|load_excel|auto_match|load_transactions|parse_qif|load_excel_rows|...`, confirming that every GUI caller uses positional or existing keyword arguments only, so no GUI file is in the set; plus the list of files containing a broad handler on a selected path (`qif_loader.py:110`, `match_excel.py:214`), both already members.
- Cross-check Member Set: the same seven files; no GUI file added.
- Cross-check Count: 7.
- Member-set Comparison: identical.

## Automation Feasibility

Fully automatable. Every change is a Python source or test edit; every check runs through the standard toolchain (Black, Ruff, Pyright, and the pytest launcher). No manual GUI step, external service, or credential is needed. The only orchestrator-owned step is selecting the `large` route for the batch budget.

## Owner Decision Points

- Runner scope: the runner has no production caller until the sidecar exists. Including it satisfies the draft criteria on cancellation through a runner and on error propagation; deferring it to the sidecar issue would reduce this change to six production files and remove the runner tests, with the cancellation criteria then tested on direct calls. Recommendation: include it, kept to one class, one executor, and one factory.
- Spec wording: narrow "the matching sessions" to `MatchSession.auto_match`, and record export and conversion as out of scope, with the reasons in `### 3.5`.

## Pre-Mortem

- Review checklists: a reviewer could flag missing docstrings or intent comments on new loops and branches (`.claude/rules/self-explanatory-code-commenting.md`), or the broad handler in `InlineExecutor`. Mitigation: the plan requires docstrings for every class and function, intent comments on each loop, and a docstring sentence identifying `InlineExecutor.submit` as the executor boundary that mirrors `concurrent.futures`.
- Coverage: the new modules or the changed loops could miss a branch (for example the cache-hit path or the `future.cancel()` path). Mitigation: per-file coverage of all seven files is read from the final pytest gate and compared with this issue's Phase 0 baseline; `ManualExecutor` covers the pending-future branches; tests listed in `### 7.3` cover every new branch.
- Mirror parity: not applicable; the change edits no harness file, bundle copy, or mirrored skill or rule, and no fact stated in the execution-environment brief.
- File size: `qif_file_parser_emitter.py` (635) and `match_excel.py` (512) are above the 500-line guidance tier and `match_session.py` (465) approaches it. Mitigation: keep additions to the minimum listed in `### 3.4`, extract the `auto_match` selection into one private helper, and record measured line counts in the final QA evidence; none may reach 700.
- Test isolation: a test could start a real thread or wait (for example by submitting to `create_thread_pool_runner`). Mitigation: the plan forbids `submit` on the thread-pool runner in tests, uses only `InlineExecutor` and the test-side `ManualExecutor`, and uses no `sleep`, timeout, or clock; tokens are created per test.
- CI-only behavior: Pyright runs on the Linux static job with `pythonPlatform = "Windows"`; the `Executor.submit` override is the most likely strict-mode failure. Mitigation: the first task that creates `task_runner.py` runs Pyright before tests; the Windows test job uses the same pure-Python code paths, with no path or line-ending dependence.
- Evidence: per-file coverage could be read from the wrong artifact or from issue #38 figures instead of this issue's own runs. Mitigation: the plan records the Phase 0 baseline and final per-file coverage under `.dev/active/0040-phase-12-background-tasks-progress-hooks/evidence/` with `Timestamp:`, `Command:`, `EXIT_CODE:`, and `Output Summary:`; the fail-before candidates in `### 7.3` (`auto_match` mid-loop cancellation and `OperationCancelledError` swallowed by `load_transactions_with_stats`) are recorded under `evidence/regression-testing/`.
