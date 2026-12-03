# desktop-python-sidecar — Research (Issue #47)

- Feature folder: `.dev/active/0047-desktop-python-sidecar/`
- Epic: gui-modernization (`.dev/epics/gui-modernization/epic.md`), wave 0, complexity C3
- Binding inputs: epic decisions D1, D2, D3, D4, D5, and the `TxnID` part of D9
- Mode: preparation; no source change was made
- Filename timestamp: the researcher has no clock tool; the stamp `2026-12-03T06-10` was chosen after the newest evidence stamp in the feature folder (`test-cadence-tier.2026-12-03T06-04.md`). The orchestrator renames the file if a clock-read stamp is required.

All findings below were verified by reading the cited files. Statements marked "unverified" were not confirmed by a tool run.

## 1. Current State: APIs the Handlers Call

### 1.1 `quicken_helper/controllers/data_session.py` — `DataSession` (dataclass)

- Fields: `qif_path`, `qif_txns: list[ITransaction]`, `qif_stats: ParseStats | None`, `excel_path`, `excel_rows: list[ExcelRow]`, `excel_groups: list[ExcelTxnGroup]`, `excel_txns: list[ExcelTransaction]`.
- `load_qif(path, *, encoding="utf-8", progress=NULL_PROGRESS, cancellation=None) -> list[ITransaction]` — calls `qif_loader.load_transactions_with_stats`. A QIF parse error is committed as an empty list with its statistics (not raised). Raises `OperationCancelledError`; fields keep prior values on any raise.
- `load_excel(path, *, progress=NULL_PROGRESS, cancellation=None) -> list[ExcelTransaction]` — `match_excel.load_excel_rows`, then `group_excel_rows`, then `map_group_to_excel_txn` per group. Raises `OperationCancelledError` and `ValueError` (missing required column).
- Cache rule: same path and non-empty cached list returns the cache with no reporter call and no token check. The sidecar must expect a load that emits no progress.
- Thread safety (class docstring): no locks; a session is owned by at most one in-flight task.

### 1.2 `quicken_helper/controllers/match_session.py` — `MatchSession`

- `MatchSession(txns, excel_txns, *, min_score_default=50)`; inputs are coerced to `ITransaction` in order, so bank index `i` equals the position in `DataSession.qif_txns` and Excel index `j` equals the position in `DataSession.excel_txns`.
- Listing: properties `bank_txns`, `excel_txns`, `pairs`, `unmatched_bank`, `unmatched_excel` (lists of objects).
- Index accessors (issue #38): `excel_index_for(bank_index) -> int | None`, `bank_index_for(excel_index) -> int | None`, `pair_indices() -> list[tuple[int, int]]` sorted by bank index, `pairing_snapshot() -> list[dict[str, int]]` with keys `bank_index` and `excel_index`.
- `auto_match(min_score=None, *, progress=NULL_PROGRESS, cancellation=None) -> list[tuple[ITransaction, ITransaction]]`.
- `manual_match(bank_index, excel_index) -> None` (evicts conflicting pairs); `manual_unmatch(bank_index=None, excel_index=None) -> None`; both raise `IndexError("<side>_index out of range: <idx>")` through `_assert_index`.
- `nonmatch_reason(bank_index, top_n=3) -> str` (the Tk Merge tab shows this text).

### 1.3 `quicken_helper/controllers/category_match_session.py` — `CategoryMatchSession`

- `CategoryMatchSession(qif_cats: list[str], excel_cats: list[str])`; lists are copied; mapping is held in `CrossReferenceRegistry[str, str]` (Excel name to QIF name).
- `auto_match(threshold=0.84)` — no progress or cancellation parameters (deferred by #40 follow-up 5). `manual_match(excel_name, qif_name) -> tuple[bool, str]`; `manual_unmatch(excel_name) -> bool`; `unmatched() -> tuple[list[str], list[str]]`; property `mapping -> dict[str, str]`; `apply_to_excel(xlsx_in, xlsx_out=None, col_name="Canonical MECE Category") -> Path` (reads and writes workbooks).
- Name sources: `match_excel.extract_qif_categories(txns: list[dict])` and `match_excel.extract_excel_categories(xlsx_path, col_name=...)`, both case-insensitively de-duplicated and sorted. Names are unique per side, so a zero-based index maps to exactly one name. `quicken_helper/gui_viewers/category_popout.py` uses these two functions; `CategoryMatchSession` has no production consumer today.

### 1.4 `quicken_helper/controllers/cross_reference_registry.py` — `CrossReferenceRegistry[L, R]`

- `link`, `unlink_left`, `unlink_right`, `right_of`, `left_of`, `has_left`, `has_right`, `clear`, `replace_all`, `snapshot`, `__len__`. Handlers reach it only through `MatchSession` and `CategoryMatchSession`; no direct handler call is required.

### 1.5 Conversion pipeline — `quicken_helper/controllers/conversion_pipeline.py`

- Entry point: `run_conversion_pipeline(request: ConversionRequest, *, pipeline=None, progress=NULL_PROGRESS, cancellation=None) -> ConversionContext`.
- `ConversionRequest` (frozen): `input_path`, `output_path`, `output_format` (`csv`|`qif`), `csv_profile` (`default`|`quicken-windows`|`quicken-mac`), `explode_splits`, `date_from`, `date_to`, `payee_queries: tuple[str, ...]`, `payee_match_mode`, `payee_case_sensitive`, `payee_combine`, `encoding`. `__post_init__` raises `ValueError` for an out-of-set enumeration value (it checks at run time because values may arrive from JSON).
- `ConversionContext`: `request`, `transactions: tuple[dict, ...]` (records after filtering), `stats: ParseStats | None`.
- Steps `load`, `filter_date_range`, `filter_payees`, `write`; `default_conversion_pipeline(*, loader=..., writer=...)` accepts injected I/O. `write_conversion_output` writes `request.output_path`; the pipeline returns no text.
- `Pipeline.run` (`quicken_helper/controllers/pipeline.py`): `progress.start(step_count, label=<pipeline name>)`, then per step `check_cancelled`, run, `advance(1)`; `finish()` in `finally`. A non-cancellation step error is wrapped in `PipelineStepError(step_name=...)` with the original as `__cause__`.
- The module imports `quicken_helper.gui_viewers.helpers`. `quicken_helper/gui_viewers/__init__.py` imports only `csv_profiles` and `helpers` and loads `App` lazily, so importing the pipeline does not import `tkinter`.

### 1.6 `quicken_helper/controllers/io_service.py`

- `ParseStats` dataclass: `lines_read`, `transactions_parsed`, `transactions_skipped`, `errors: list[str]` (first five kept).
- `write_qif(transactions, path, *, encoding="utf-8", newline="\n")` and `write_csv(transactions, path, profile="quicken-windows", *, encoding="utf-8")`; any writer exception is re-raised as `OSError`. `_normalize_txn` prefers `to_dict()` for `ITransaction`, so a new dataclass field on `ExcelTransaction` never reaches a writer.
- No load function lives in `io_service`; loads go through `DataSession` (QIF via `qif_loader.load_transactions_with_stats`, Excel via `match_excel.load_excel_rows`).
- Merge save sequence (from `MergeTab._m_apply_and_save`): `match_excel.apply_excel_splits(session, clear_top_category=True)`, then `match_excel.build_matched_only_txns(session)` or `session.bank_txns`, then `io_service.write_qif`. `apply_excel_splits` mutates bank transactions in place (#40 follow-up 4).

### 1.7 `quicken_helper/controllers/task_runner.py` and `quicken_helper/utilities/progress.py`

- `TaskRunner(executor: concurrent.futures.Executor)`; `submit(operation: Callable[[ProgressReporter, CancellationToken], T], *, progress=NULL_PROGRESS, cancellation=None) -> TaskHandle[T]`; `shutdown()` calls `executor.shutdown()` (default `wait=True`).
- `TaskHandle`: `cancel()` (sets token and `future.cancel()`), `done()`, `outcome() -> TaskOutcome[T]` (raises `RuntimeError` when not done), `add_done_callback(callback)`. The callback runs on the worker thread, on the cancelling thread for a pre-start cancel, or immediately when already done.
- `TaskOutcome`: `status` in `succeeded`|`failed`|`cancelled`, `value`, `error` (original exception). `OperationCancelledError` maps to `cancelled`.
- `create_thread_pool_runner(*, max_workers=1) -> TaskRunner` (no thread starts before the first submission).
- `ProgressReporter` protocol: `start(total: int | None, *, label="")`, `advance(count=1)`, `finish()`; called on the operation's thread with no lock held; `finish` once per `start` on every exit path. `CancellationToken`: `cancel()`, `is_cancelled`, `raise_if_cancelled()`; `check_cancelled(token | None)`.

## 2. Deterministic Driving of TaskRunner

- The seam exists: `InlineExecutor` in `task_runner.py` runs the callable inside `submit`, so the handle is done when `submit` returns and the done callback runs immediately on the calling thread. `tests/controllers/test_task_runner.py` already uses it.
- Two gaps on the sidecar side, each closed by a sidecar-owned seam (no controller change):
  1. Ordering. Under `InlineExecutor` the task finishes inside `submit`, so `task.finished` would be written before the `{ "task_id": ... }` response. The sidecar therefore writes the response first and submits afterwards: a long-method handler returns a `DeferredStart(result, start)` value; the dispatcher writes the response and then calls `start()`. The order is then identical under inline and thread-pool executors.
  2. Mid-run cancellation without threads. A test fake loader (injected through the services seam in section 7) calls the dispatcher with a `task.cancel` request from inside the operation and then calls `check_cancelled`; the outcome is `cancelled` with no wait. Pre-start cancellation is tested with a test-side queued executor whose `submit` returns a pending `Future` that the test runs later or cancels.
- The server takes a `TaskRunner` by constructor injection; production wiring uses `create_thread_pool_runner(max_workers=1)`.

## 3. `map_group_to_excel_txn` and TxnID

- Location: `quicken_helper/data_model/excel/excel_transaction.py`, re-exported by `quicken_helper/data_model/excel/__init__.py`.
- Returns `ExcelTransaction` (a `@dataclass` subclass of `QTransaction` adding `rationale: str = ""`, with an explicit `__hash__`). It delegates to `build_transaction_no_splits(group, row)` or `build_transaction_with_splits(group, rows)`; neither reads `group.gid`, and `ExcelTransaction` has no identifier field. The docstring line "id ← group.gid" describes a mapping that the code does not perform. `ExcelRow.txn_id` and `ExcelTxnGroup.gid` hold the value; `match_excel.group_excel_rows` groups by `txn_id` and sorts by `(date, gid)`.
- Production callers: `DataSession.load_excel`; `match_excel.run_excel_qif_merge`; `match_excel.groups_to_excel_transactions`; `quicken_helper/gui_viewers/merge_tab.py` (must not be edited). The Tk tab reads `getattr(e, "id", "")` for its `TxnID` labels and previews.
- Tests that call or patch it:
  - `tests/data_model/excel/test_excel_transaction.py`: `test_excel_transaction_hash_is_stable`, `test_map_group_to_excel_txn_rejects_empty_group`, `test_build_transaction_no_splits_maps_single_row`, `test_build_transaction_no_splits_keeps_defaults_for_blank_row`, `test_build_transaction_with_splits_maps_memo_and_rationale`, `test_get_security_max_and_map_security_attributes`. They assert individual attributes; none asserts the absence of an identifier or a full-object equality.
  - `tests/controllers/test_data_session.py`: two tests monkeypatch `data_session_module.map_group_to_excel_txn` with a recorder; unaffected.
  - `tests/gui_viewers/test_merge_tab.py`: imports the function and assigns it on the module; no assertion on `TxnID` (a search of `tests/` for `TxnID`, `.id`, and `"id"` found no assertion on an Excel transaction identifier).
- Smallest change: add `txn_id: str = field(default="", compare=False)` to `ExcelTransaction` and set `txn.txn_id = group.gid` in both builders; correct the docstring. `compare=False` keeps the dataclass-generated `__eq__` unchanged (value-equal Excel transactions with different identifiers stay equal, as today), and the explicit `__hash__` is unchanged. The name `txn_id` (not `id`) mirrors `ExcelRow.txn_id` and leaves the Tk labels, which read `id`, unchanged. Side effect: the dataclass `repr` gains `txn_id`; no test asserting that `repr` was found.
- New tests: one per builder asserting `txn_id == group.gid`, and one asserting that two transactions differing only in `txn_id` compare equal and hash equal.

## 4. Serialization of Transactions and Categories

- Tk display (`quicken_helper/gui_viewers/merge_tab.py` `_m_refresh_lists` and previews; `helpers.fmt_txn`, `helpers.fmt_excel_row`): bank rows show date, amount, payee; Excel rows show identifier, date, amount, split count; previews add memo, category, first split item and category, and rationale.
- `QTransaction.to_dict()` omits default-valued keys and raises `ValueError` for the 1900-01-01 sentinel date, so it is unsuitable as a schema-stable payload. A dedicated serializer with fixed keys is recommended (section 7.3).
- `QSplit` fields: `category`, `amount: Decimal`, `memo`, `tag`. Amounts are `Decimal` and are serialized as strings (as `to_dict` does), never as JSON numbers.
- Category rows: `{ "index", "name", "paired_index" }` over the sorted, de-duplicated lists of section 1.3.

## 5. `convert.run` Equivalence

- The pipeline writes `request.output_path` and returns a `ConversionContext`; it returns no text. `convert.run` builds a `ConversionRequest` from its params, calls `run_conversion_pipeline` inside the task, and reports `{ output_path, transactions_written: len(context.transactions), stats }` in `task.finished.result`. Writing a file path (not returning text) matches the Tk tab and avoids large payloads.
- Identity proof: the handler calls the same entry point with the same request, so output identity holds by construction. The test follows `tests/gui_viewers/test_convert_tab_pipeline_parity.py`: patch `qif_loader.open_for_read` and `qif_writer._open_for_write` with in-memory stores, run `convert.run` through the dispatcher and `run_conversion_pipeline` directly on the same inline QIF text and request, and assert equal written text, with one negative control (altered request) showing the texts differ.
- Error mapping: `ConversionRequest` `ValueError` at param parsing is `-32602`; `PipelineStepError` with an `OSError` cause is `-32003`; with another cause from `load`, `-32004`; otherwise `-32603`.

## 6. Dependencies, Toolchain, and Test Layout

- `pyproject.toml`: `requires-python = ">=3.12"`; Pyright `typeCheckingMode = "strict"`, `pythonVersion = "3.12"`, `pythonPlatform = "Windows"`, tests not excluded; Ruff selects `E,F,I,B,UP,S,TID,TCH`; dev group has `pytest`, `pytest-cov`, `pytest-xdist` (3.8.0 locked), `hypothesis`, `coverage`.
- `jsonschema` is absent from `pyproject.toml` and `poetry.lock` (search for `name = "jsonschema"` returned nothing). It is added with `env -u VIRTUAL_ENV poetry add --group dev jsonschema`, which also locks `referencing` and `jsonschema-specifications` (unverified until the add runs). CI runs `poetry check --lock`, so the lock file is committed in the same change.
- Pyright strict and `jsonschema`: Pyright bundles typeshed third-party stubs, which include `jsonschema` (likely; unverified in this repository). Phase 0 confirms with a one-line import in a test; if strict mode reports missing stubs, add `types-jsonschema` to the dev group rather than a suppression.
- Runtime validation: `jsonschema` is a development dependency (D2), so the sidecar validates request params with hand-written typed parsers; schemas are enforced by tests only.
- Test layout: `tests/` has no `__init__.py` and no `conftest.py`, so pytest uses rootdir-based imports and test basenames must be unique across the tree. A search for `test_{framing,dispatch,dispatcher,handlers,protocol,serialization,server,main,contract,tasks,errors,payloads,schema}*.py` found no file; prefixing every new file with `test_sidecar_` removes any collision risk. Helpers shared across sidecar tests go in a uniquely named non-test module (precedent: `tests/gui_viewers/headless_tk.py`).
- Cross-file `$ref` with draft 2020-12 requires a `referencing.Registry` built from the loaded schema files in the test helper.

## 7. Tk Files and Their Tests

- Tests importing the four protected modules: `tests/gui_viewers/test_app.py`, `test_convert_tab.py`, `test_convert_tab_pipeline_parity.py`, `test_merge_tab.py`, `test_merge_tab_actions.py`, `test_merge_tab_previews.py`, `test_gui_viewers_package.py`. No test file named for `scaling.py` exists under `tests/gui_viewers/`.
- The sidecar imports nothing from `merge_tab.py`, `convert_tab.py`, `app.py`, or `scaling.py`. The only change outside `quicken_helper/sidecar/` is `excel_transaction.py`, which the Tk tab consumes through `getattr(e, "id", "")`; with the field named `txn_id`, Tk behavior and these tests are unchanged.

## 8. Risks

- Stdin reads vs. worker notifications: the main thread blocks on `readline()` while worker threads emit `task.progress` and `task.finished`. Every write goes through one `MessageWriter` that serializes and writes a whole line under a `threading.Lock` and flushes; no other code writes to stdout.
- Stray stdout output: any `print` or third-party write to stdout corrupts the stream. `main()` captures the binary stdout handle for the writer, then sets `sys.stdout = sys.stderr`. Logging uses a stderr `StreamHandler` (`config_logging.py` `console` handler already defaults to stderr); `configure_logging` also creates a log file, so the sidecar configures stderr-only logging (open question 4).
- Windows newline and encoding: text-mode stdout on Windows translates `\n` to `\r\n` and may use a non-UTF-8 code page. The reader uses `sys.stdin.buffer.readline()` and decodes UTF-8 (tolerating a trailing `\r`); the writer encodes `json.dumps(msg, ensure_ascii=False, separators=(",", ":"), allow_nan=False) + "\n"` to UTF-8 bytes and writes to `sys.stdout.buffer`. JSON escapes embedded newlines, so one message per line holds.
- Busy rule (D4 `-32007`): a second long-running request while a task is registered returns `busy`. Because `DataSession`, `MatchSession`, and `CategoryMatchSession` hold no locks, session-reading and session-mutating requests (`*.list`, `*.pair`, `*.unpair`) also return `busy` while a task runs; `system.*` and `task.cancel` are always served (open question 1). The busy flag is cleared in the done callback before `task.finished` is written, so a client may start the next task on receipt.
- Notification ordering per task: response, then zero or more `task.progress`, then exactly one `task.finished`. Progress is emitted only from inside the operation, which ends before the done callback, so no progress follows `finished`.
- Progress volume: `load_transactions_with_stats` advances once per item. The reporter emits on `start` and when the integer percentage changes (clock-free, deterministic); with `total=None` it emits on `start` only.
- Cooperative cancellation limits: the `write` step and `apply_excel_splits` have no check points, and a cancel during a write still completes it (`TaskHandle.cancel` docstring; #40 follow-ups 2 and 4). `CategoryMatchSession.auto_match` has no token; the handler checks the token before and after it.
- `session.save` mutates bank transactions in place (`apply_excel_splits`), as the Tk tab does. A repeated save re-applies splits; idempotence was not verified (open question 3).
- Shutdown ordering: `system.shutdown` (or stdin EOF) writes the response, cancels the running task, calls `TaskRunner.shutdown()` (waits for the worker), lets the done callback write `task.finished` with `cancelled` (or the real outcome if the operation passed its last check point), flushes, and exits 0. The reader stops reading after `system.shutdown`.
- `ExcelTransaction` equality: the dataclass-generated `__eq__` would include a new field unless `compare=False` is set (section 3).

## Recommended Design

### Modules under `quicken_helper/sidecar/` (D5)

| Module | Responsibility |
|---|---|
| `__init__.py` | Package marker; exports `PROTOCOL_VERSION = "1.0"`. |
| `__main__.py` | `raise SystemExit(main())` only. |
| `server.py` | `main(*, stdin=None, stdout=None, services=None, runner=None) -> int`: stream setup (binary handles, stdout redirect, stderr logging), read loop, EOF and shutdown handling. |
| `framing.py` | `MessageReader` (bytes line to parsed JSON or a parse failure) and `MessageWriter` (locked, UTF-8, `\n`-terminated, flushed). |
| `jsonrpc.py` | Request validation (`-32600`), response, error, and notification builders; `RpcError(code, message, data)`; error code constants of D4. |
| `dispatch.py` | Method table, `-32601`/`-32602`/`-32603` handling, `DeferredStart` ordering rule. |
| `tasks.py` | `TaskManager`: task id allocation, busy flag, registry of `TaskHandle`s, `cancel(task_id)` (`-32005`), done-callback to `task.finished`; `NotificationProgressReporter`. |
| `errors.py` | Pure mapping from `TaskOutcome` and exceptions to D4 error objects. |
| `params.py` | Typed param parsers per method (pure; `-32602` on failure). |
| `serialize.py` | Pure transaction, split, category, stats, and pairing serializers. |
| `state.py` | `SidecarState`: `DataSession`, optional `MatchSession`, optional `CategoryMatchSession`; invalidation on reload (`-32002` checks). |
| `services.py` | `SidecarServices` frozen dataclass of injected callables (loaders, conversion runner, category extractors, `apply_excel_splits`, `build_matched_only_txns`, `write_qif`, `apply_to_excel`, `path_exists`) with production defaults. |
| `handlers_system.py` | `system.handshake`, `system.ping`, `system.shutdown`, `task.cancel`. |
| `handlers_session.py` | `session.load_qif`, `session.load_excel`, `session.save`, `convert.run`. |
| `handlers_match.py` | `match.transactions.*`, `match.categories.*`. |

Each module stays below 500 lines. State model: `loaded` flags per side; `match.transactions.run` needs both sides (`-32002` otherwise) and replaces any `MatchSession`; a new load of either side drops the `MatchSession` and `CategoryMatchSession` (D9: pairings live for the loaded files). Index requests out of range return `-32602`. The existing `TxnID` change in `quicken_helper/data_model/excel/excel_transaction.py` is the one change outside the package.

### Payload field choices

- Transaction: `index`, `date` (ISO text, `null` for the sentinel date), `amount` (text), `payee`, `memo`, `category`, `account` (name or `""`), `checknum`, `cleared` (enum value text), `splits` (`[{ category, memo, amount }]`), `split_count`. Excel rows add `txn_id` and `rationale`.
- `match.transactions.list` result: `{ bank: [...], excel: [...], pairs: pairing_snapshot() }`, each row also carrying `paired_index` (`excel_index_for` / `bank_index_for`). Optional param `include_reasons` (default `false`) adds `nonmatch_reason` text to unpaired bank rows for Tk parity.
- `match.transactions.pair` `{ bank_index, excel_index }`; `unpair` `{ bank_index? , excel_index? }` (at least one). `match.categories.pair` `{ excel_index, qif_index }`; `unpair` `{ excel_index }`; the handler translates indices to names.
- `match.categories.list`: `{ qif: [{index, name, paired_index}], excel: [...], pairs: [{excel_index, qif_index}] }`.
- `session.load_qif` result `{ path, transaction_count, stats }`; `session.load_excel` result `{ path, row_count, group_count, transaction_count }`.
- `session.save` `{ target: "merged_qif" | "normalized_excel", output_path, only_matched?: bool, overwrite?: bool }`; result `{ output_path, transactions_written }` or `{ output_path }`.
- `task.finished.error` uses the D4 object `{ code, message, data? }`; `cancelled` carries `-32006`.

### Schema files under `contracts/sidecar-protocol/v1/` (D2)

- `envelope.schema.json` (request, success response, error response, notification), `errors.schema.json` (error object, code enumeration), `common.schema.json` (`transaction`, `split`, `category_row`, `pair`, `parse_stats`, `task_ref`).
- `methods/<method>.schema.json` per request, each with `params` and `result` definitions: `system.handshake`, `system.ping`, `system.shutdown`, `session.load_qif`, `session.load_excel`, `session.save`, `convert.run`, `match.transactions.run`, `match.transactions.list`, `match.transactions.pair`, `match.transactions.unpair`, `match.categories.run`, `match.categories.list`, `match.categories.pair`, `match.categories.unpair`, `task.cancel`. Long-running methods define a separate `finished_result` used by `task.finished`.
- `notifications/task.progress.schema.json`, `notifications/task.finished.schema.json`.
- `examples/` one request and response per method, one example per notification and outcome, and one error example per D4 code, named `<method>.<case>.json`.

### Test strategy

- Location `tests/sidecar/`, every file named `test_sidecar_<module>.py`; helper module `tests/sidecar/sidecar_harness.py` (in-memory `io.BytesIO` stdin and stdout, a recorder writer, schema registry loader, queued test executor).
- Unit tests per pure module (`params`, `serialize`, `errors`, `jsonrpc`, `framing` with CRLF input, invalid UTF-8, blank lines).
- Dispatcher and handler tests with `TaskRunner(InlineExecutor())` and fake `SidecarServices`: success, `-32002` paths, index out of range, busy (via the queued executor holding a task), `-32005`, pre-start and mid-run cancellation, ordering (response before notifications).
- Contract tests: every written message validated against its schema; every file under `examples/` validated; a completeness test that each D3 method and notification has a schema and examples, and each D4 code has an example and a producing test.
- End-to-end in memory: `server.main(stdin=BytesIO(lines), stdout=BytesIO())` for handshake, a load, and shutdown; `__main__` covered by `runpy.run_module` with `server.main` monkeypatched.
- `convert.run` differential test of section 5; `TxnID` tests of section 3.
- Production wiring test: default services and `create_thread_pool_runner` construct and shut down without a submission (no thread starts).

## Automation Feasibility

No human interaction is required. All behavior is reachable through in-memory streams, an inline or queued executor, and injected services. The only network-dependent step is `poetry add --group dev jsonschema`, which an executor with Bash performs.

## Numeric Derivation Evidence

Proposed acceptance wording should name "each method and notification of D3" and "each code of D4"; the counts below are supplied for the planner.

- Claim: D3 defines 16 request methods.
  - Complete Family: request methods of D3. Exhaustive Search Scope: `.dev/epics/gui-modernization/epic.md` D3 paragraph. Inclusion Rules: names listed after "Requests:". Exclusion Rules: notification names.
  - Primary Search Strategy: sequential read of the Requests sentence. Primary Member Set: `system.handshake`, `system.ping`, `system.shutdown`, `session.load_qif`, `session.load_excel`, `convert.run`, `match.transactions.run`, `match.transactions.list`, `match.transactions.pair`, `match.transactions.unpair`, `match.categories.run`, `match.categories.list`, `match.categories.pair`, `match.categories.unpair`, `session.save`, `task.cancel`. Primary Count: 16.
  - Cross-check Search Strategy: grouping by namespace prefix. Cross-check Member Set: system {handshake, ping, shutdown}; session {load_qif, load_excel, save}; convert {run}; match.transactions {run, list, pair, unpair}; match.categories {run, list, pair, unpair}; task {cancel}. Cross-check Count: 3+3+1+4+4+1 = 16.
  - Member-set Comparison: identical normalized sets. Long-running subset (D3 parenthetical): `session.load_qif`, `session.load_excel`, `convert.run`, `match.transactions.run`, `match.categories.run`, `session.save` = 6.
- Claim: D3 defines 2 notifications (`task.progress`, `task.finished`); primary read of "Notifications:" and cross-check by the `task.` prefix outside the Requests list give the same set.
- Claim: D4 defines 12 error codes.
  - Primary Strategy: sequential read of D4. Primary Member Set: -32700, -32600, -32601, -32602, -32603, -32001, -32002, -32003, -32004, -32005, -32006, -32007. Primary Count: 12.
  - Cross-check Strategy: partition into JSON-RPC standard (5: -32700, -32600, -32601, -32602, -32603) and application range -32001..-32007 (7). Cross-check Count: 12. Member-set Comparison: identical.

## Pre-Mortem

- Review checklists: reviewers check docstrings, loop and branch comments, and no suppressions; a broad `except` in the read loop is flagged. Mitigation: only the read loop's per-message boundary catches broadly, logs with context, and returns `-32603`; this is stated in the plan as the entry-point boundary.
- Coverage: per-file 85% line and 75% branch on every new sidecar module and on `excel_transaction.py`. Risk: `server.py` stdio wiring and the thread-pool default path are uncovered. Mitigation: injectable streams, the `runpy` test, and the construction-only wiring test; the plan reads `coverage.json` per touched file.
- Mirror parity: not applicable for harness mirrors; the feature adds no file under `.claude/`, `.agents/`, `.codex/`, or a bundle, and changes no fact of the execution-environment brief. The protocol schemas are the shared contract with the TypeScript children; renaming a D3 name requires the epic narrative update in the same change.
- File size: risk that one handler module grows past 500 lines. Mitigation: the three handler modules split by domain; no existing file near a tier is extended except `excel_transaction.py` (small change).
- Test isolation: no temporary files; schema and example files are read from the repository tree, not written; outputs go to in-memory stores through patched writer seams; unique `test_sidecar_` basenames; no `threading.Event` waits or sleeps.
- CI-only behavior: the Linux static job runs Pyright with `pythonPlatform = "Windows"`; `poetry check --lock` fails if `poetry.lock` is not committed with `jsonschema`; `.gitattributes` normalizes example files to LF, so no test depends on CRLF files (CRLF input is built in memory).
- Evidence: per-file coverage, the `convert.run` differential result, and the busy and cancellation tests are recorded under `.dev/active/0047-desktop-python-sidecar/evidence/<kind>/` with clock-read stamps; the pull request body states the `jsonschema` dependency and its reason.

## Open Questions

1. Busy scope: do `*.list`, `*.pair`, `*.unpair` return `-32007` while a task runs? Recommended default: yes; `system.*` and `task.cancel` are always served.
2. Handshake gating: must other methods wait for `system.handshake`? Recommended default: no gating; handshake refuses a different major version with `-32001`.
3. `session.save` targets and copy semantics: recommended default `target` of `merged_qif` (Tk merge save, in-place `apply_excel_splits`, matching Tk) and `normalized_excel` (`CategoryMatchSession.apply_to_excel`); the copy design of #40 follow-up 4 stays deferred.
4. Logging: recommended default stderr-only logging at INFO, no log file, level overridable by an environment variable named in the spec.
5. Overwrite policy: recommended default `overwrite: false` refuses an existing output with `-32003`; the renderer asks the user and resends with `true`.
6. QIF parse errors: recommended default a load with `stats.errors` and zero transactions finishes `failed` with `-32004` and the stats in `data`; a partial parse succeeds with the stats in the result.
7. `nonmatch_reason`: recommended default the optional `include_reasons` list parameter rather than a new method, so D3 names stay unchanged.
8. `TxnID` field name: recommended default `txn_id` with `compare=False`; naming it `id` would change the Tk labels without editing the Tk files.
