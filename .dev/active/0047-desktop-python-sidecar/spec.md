# desktop-python-sidecar — Spec

- **Issue:** #47
- **Parent (optional):** epic gui-modernization (#44), wave 0, complexity C3
- **Owner:** repository owner
- **Last Updated:** 2026-12-03
- **Status:** Draft
- **Version:** 1.0
- **Work Mode:** full-feature
- **Research:** `.dev/active/0047-desktop-python-sidecar/research/2026-12-03T06-10-desktop-python-sidecar-research.md`
- **Binding epic decisions:** D1, D2, D3, D4, D5, and the `TxnID` part of D9 in `.dev/epics/gui-modernization/epic.md`

## Overview

The planned Electron and React interface needs a process boundary to the existing Python controllers. No such boundary exists; the controllers are called directly by the Tk tabs.

This feature adds the package `quicken_helper/sidecar/`, started with `python -m quicken_helper.sidecar`. The sidecar reads newline-delimited JSON-RPC 2.0 requests from standard input, writes responses and notifications to standard output, and writes log output to standard error. It exposes protocol v1 of epic decision D3, with the error codes of D4, through handlers that call the existing controllers. Long-running methods run through `TaskRunner` with `ProgressReporter` and `CancellationToken`. The v1 contract is published as JSON Schema (draft 2020-12) files and example messages under `contracts/sidecar-protocol/v1/`. The Excel group identifier (`TxnID`) is carried on mapped Excel transactions so that the payload can expose it.

## Scope

- New package `quicken_helper/sidecar/` with the module set of SD1.
- New contract tree `contracts/sidecar-protocol/v1/` with the file list of SD2.
- One change outside the package: the `txn_id` field on `ExcelTransaction` in `quicken_helper/data_model/excel/excel_transaction.py` (SD18).
- New tests under `tests/sidecar/`, and added tests in `tests/data_model/excel/test_excel_transaction.py`.
- `jsonschema` added to the Poetry development group, with `poetry.lock` updated in the same change.

## Non-Goals

- No Electron, TypeScript, or React code; those are later children of the epic.
- No network transport, port, socket, or authentication surface (D1).
- No persistence of pairings across a reload of the input files (D9).
- No edit of `quicken_helper/gui_viewers/merge_tab.py`, `convert_tab.py`, `app.py`, or `scaling.py`, and no edit of their tests.
- No change to controller behavior in `quicken_helper/controllers/`; the sidecar adapts to the existing APIs. Progress and cancellation support for `CategoryMatchSession.auto_match` and the copy semantics of `apply_excel_splits` stay deferred (issue #40 follow-ups).
- No runtime schema validation inside the sidecar; `jsonschema` is a development dependency used by tests only (SD19).
- No PyInstaller packaging (D12, child 6).

## Behavior

### Protocol framing

- One UTF-8 JSON message per line, terminated by `\n` (D1). The reader reads bytes from the binary standard input handle, removes a trailing `\r\n` or `\n`, decodes UTF-8, and skips blank lines.
- A line that is not valid UTF-8 or not valid JSON produces an error response with code -32700 and `id` `null`.
- A parsed value that is not a JSON-RPC 2.0 request object (missing or wrong `jsonrpc`, non-string `method`, `params` that is neither an object nor absent, an `id` that is neither a string nor an integer, or a JSON array batch) produces -32600. Batch requests are not supported in v1 (SD17).
- A request object without `id` is a client notification. v1 defines no client notification, so the sidecar logs it to standard error at WARNING and writes nothing (SD17).
- Every outgoing message passes through one `MessageWriter`, which serializes with `ensure_ascii=False`, compact separators, and `allow_nan=False`, appends `\n`, encodes UTF-8, writes the whole line to the binary standard output handle under a `threading.Lock`, and flushes. No other code writes to standard output (SD15).
- At start, `main()` captures the binary standard output handle for the writer and sets `sys.stdout` to `sys.stderr`, so a stray `print` cannot corrupt the stream.
- Logging uses a single standard-error stream handler at level INFO, overridable by the environment variable `QUICKEN_HELPER_SIDECAR_LOG_LEVEL`; no log file is created (SD14).

### Lifecycle

- `main(*, stdin=None, stdout=None, services=None, runner=None) -> int` accepts injected binary streams, services, and a `TaskRunner`. Production wiring uses the process standard streams, the default `SidecarServices`, and `create_thread_pool_runner(max_workers=1)`.
- Methods are served before `system.handshake`; the handshake is a version check, not a gate (SD3).
- `system.shutdown` writes its response, stops the read loop, cancels a running task, calls `TaskRunner.shutdown()` (which waits for the worker), lets the done callback write `task.finished`, flushes, and returns exit code 0. End of input on standard input follows the same sequence without a response (SD16).
- An exception raised while handling one message is caught at the per-message boundary of the read loop only, logged to standard error with the method name and request id, and answered with -32603 when the request had an id. No other broad exception handler exists in the package.

### Task model

- At most one long-running task exists at a time (D4 -32007). A long-running handler validates params and preconditions synchronously; a failure is returned as an error response and no task is created.
- On success the handler returns a `DeferredStart` value. The dispatcher writes the `{ "task_id": ... }` response first and then submits the operation, so the order is the same under an inline executor and a thread-pool executor (SD4).
- For each task the client receives: the response, then zero or more `task.progress` notifications, then a single `task.finished` notification. Progress is emitted only from inside the operation, so no progress follows `task.finished`.
- Task identifiers are strings `task-<n>`, with `n` a per-process counter starting at 1 (SD5).
- The task manager clears the busy state and removes the task from its registry in the done callback before it writes `task.finished`, so a client may start the next task on receipt of `task.finished`.
- `task.cancel` sets the task's cancellation token and cancels its future. It returns `{ "task_id", "cancel_requested": true }`; the outcome is reported by `task.finished`. A task identifier that is unknown or already finished returns -32005.
- A cancelled task finishes with `outcome` `cancelled` and `error` `{ "code": -32006, "message": "task_cancelled" }`. Cooperative cancellation limits of the controllers apply: a write step that has started completes, and the outcome then reflects the real result.
- Progress notifications carry `fraction` = completed / total clamped to 0..1, or `null` when the total is unknown, and `message` = the label given to `ProgressReporter.start`. A notification is emitted on `start` and whenever the integer percentage changes; no clock is read (SD6). A load served from the `DataSession` cache emits no progress.

## Protocol v1 Surface

All params objects reject unknown keys with -32602; omitted `params` is treated as `{}`. "Long-running" methods return `{ "task_id": string }` at once and report the listed result in `task.finished.result`. Every listed method can also return -32600, -32601 (for a misspelled name), and -32603.

| Method | Params | Result (`task.finished.result` for long-running) | Long-running | Error codes |
|---|---|---|---|---|
| `system.handshake` | `protocol_version: string` (`"<major>.<minor>"`), `client_name?: string` | `protocol_version: "1.0"`, `sidecar_version: string`, `methods: string[]` (sorted v1 method names) | no | -32602, -32001 |
| `system.ping` | none | `status: "ok"` | no | -32602 |
| `system.shutdown` | none | `status: "shutting_down"` | no | -32602 |
| `session.load_qif` | `path: string`, `encoding?: string` (default `"utf-8"`) | `path`, `transaction_count`, `stats` (`parse_stats`) | yes | -32602, -32007; in `task.finished`: -32003, -32004, -32006 |
| `session.load_excel` | `path: string` | `path`, `row_count`, `group_count`, `transaction_count` | yes | -32602, -32007; in `task.finished`: -32003, -32004, -32006 |
| `convert.run` | `input_path`, `output_path`, `output_format?`, `csv_profile?`, `explode_splits?`, `date_from?`, `date_to?`, `payee_queries?: string[]`, `payee_match_mode?`, `payee_case_sensitive?`, `payee_combine?`, `encoding?`, `overwrite?: boolean` (default `false`); defaults equal the `ConversionRequest` defaults | `output_path`, `transactions_written`, `stats` (`parse_stats` or `null`) | yes | -32602, -32003 (existing output without `overwrite`), -32007; in `task.finished`: -32003, -32004, -32006, -32603 |
| `match.transactions.run` | `min_score?: integer` 0..100 (default 50) | `pair_count`, `unmatched_bank_count`, `unmatched_excel_count` | yes | -32602, -32002, -32007; in `task.finished`: -32006 |
| `match.transactions.list` | `include_reasons?: boolean` (default `false`) | `bank: transaction[]`, `excel: transaction[]`, `pairs: pair[]` | no | -32602, -32002, -32007 |
| `match.transactions.pair` | `bank_index: integer`, `excel_index: integer` | `pairs: pair[]` | no | -32602, -32002, -32007 |
| `match.transactions.unpair` | `bank_index?: integer`, `excel_index?: integer` (at least one) | `pairs: pair[]` | no | -32602, -32002, -32007 |
| `match.categories.run` | `threshold?: number` 0..1 (default 0.84) | `pair_count`, `unmatched_qif_count`, `unmatched_excel_count` | yes | -32602, -32002, -32007; in `task.finished`: -32003, -32006 |
| `match.categories.list` | none | `qif: category_row[]`, `excel: category_row[]`, `pairs: category_pair[]` | no | -32602, -32002, -32007 |
| `match.categories.pair` | `excel_index: integer`, `qif_index: integer` | `pairs: category_pair[]` | no | -32602, -32002, -32007 |
| `match.categories.unpair` | `excel_index: integer` | `pairs: category_pair[]` | no | -32602, -32002, -32007 |
| `session.save` | `target: "merged_qif" \| "normalized_excel"`, `output_path: string`, `only_matched?: boolean` (default `false`, `merged_qif` only), `overwrite?: boolean` (default `false`) | `target`, `output_path`, `transactions_written: integer \| null` | yes | -32602, -32002, -32003 (existing output without `overwrite`), -32007; in `task.finished`: -32003, -32006 |
| `task.cancel` | `task_id: string` | `task_id`, `cancel_requested: true` | no | -32602, -32005 |

Notifications (sidecar to client):

| Notification | Params |
|---|---|
| `task.progress` | `task_id: string`, `fraction: number` 0..1 or `null`, `message: string` |
| `task.finished` | `task_id: string`, `outcome: "succeeded" \| "failed" \| "cancelled"`, and `result` (when `succeeded`) or `error` (D4 error object, when `failed` or `cancelled`) |

Error codes (D4; `message` is the name, `data` is optional context):

| Code | Name | Produced by |
|---|---|---|
| -32700 | parse error | line that is not valid UTF-8 or JSON |
| -32600 | invalid request | envelope violation or batch array |
| -32601 | method not found | method name outside the v1 table |
| -32602 | invalid params | param parse failure, out-of-range index, `ConversionRequest` `ValueError` |
| -32603 | internal error | unexpected exception at the per-message boundary or in a task |
| -32001 | `protocol_version_mismatch` | `system.handshake` with a different major version |
| -32002 | `invalid_state` | method whose required load or session is absent |
| -32003 | `io_error` | `OSError` in a task, `PipelineStepError` with an `OSError` cause, or an existing output without `overwrite` |
| -32004 | `input_parse_error` | QIF parse with errors and no transactions, Excel `ValueError` for a missing column, `PipelineStepError` from the `load` step with a non-`OSError` cause |
| -32005 | `task_not_found` | `task.cancel` with an unknown or finished task identifier |
| -32006 | `task_cancelled` | `task.finished` of a cancelled task |
| -32007 | `busy` | long-running method, or a `match.*.list`/`pair`/`unpair` method, while a task is registered |

Shared payload types (`common.schema.json`):

- `transaction`: `index` (zero-based position in the session list), `date` (ISO `YYYY-MM-DD` text, or `null` for the 1900-01-01 sentinel), `amount` (decimal text), `payee`, `memo`, `category`, `account` (name or `""`), `checknum`, `cleared` (enumeration value text), `splits` (`[{ category, memo, amount }]`, amount as decimal text), `split_count`, `paired_index` (integer or `null`). Excel rows add `txn_id` and `rationale`. Bank rows add `nonmatch_reason` (string) only when `include_reasons` is `true` and the row is unpaired.
- `pair`: `{ bank_index, excel_index }`, sorted by `bank_index` (`MatchSession.pairing_snapshot()`).
- `category_row`: `{ index, name, paired_index }`.
- `category_pair`: `{ excel_index, qif_index }`, sorted by `excel_index`.
- `parse_stats`: `{ lines_read, transactions_parsed, transactions_skipped, errors: string[] }`.
- `task_ref`: `{ task_id }`.
- Decimal amounts are always JSON strings, never JSON numbers.

## Design Decisions

- **SD1 Module set.** `quicken_helper/sidecar/` has these production modules:

  | Module | Responsibility |
  |---|---|
  | `__init__.py` | Package marker; `PROTOCOL_VERSION = "1.0"`; `SIDECAR_VERSION` read from the installed distribution metadata of `quicken-helper`. |
  | `__main__.py` | `main(*, stdin, stdout, services, runner) -> int`: stream capture, standard-output redirect, standard-error logging, read loop, end-of-input and shutdown handling; `raise SystemExit(main())` under the `__name__` guard. |
  | `framing.py` | `MessageReader` and `MessageWriter`; D4 code constants and names; `RpcError(code, message, data)`; response, error, and notification builders. |
  | `dispatcher.py` | `Dispatcher`: envelope validation, method table, busy gate, `DeferredStart` ordering, and the protocol-control methods `system.handshake`, `system.ping`, `system.shutdown`, and `task.cancel`. |
  | `tasks.py` | `TaskManager` over `TaskRunner` (identifier allocation, busy state, registry, cancel, done callback writing `task.finished`); `NotificationProgressReporter`; `DeferredStart`; mapping of `TaskOutcome` and exceptions to D4 error objects. |
  | `context.py` | `SidecarServices` (frozen dataclass of injected callables with production defaults), `SidecarState` (`DataSession`, optional `MatchSession`, optional `CategoryMatchSession`, invalidation on load), and `HandlerContext`. |
  | `payloads.py` | Pure typed param readers (raising `RpcError` -32602) and pure serializers for transactions, splits, category rows, pairs, and parse statistics. |
  | `handlers_session.py` | `session.load_qif`, `session.load_excel`, `session.save`, `convert.run`. |
  | `handlers_match.py` | `match.transactions.run`/`list`/`pair`/`unpair` and `match.categories.run`/`list`/`pair`/`unpair`. |

  Reason: D5 requires framing, dispatch, and handlers in separate modules. The research's separate `server`, `jsonrpc`, `errors`, `params`, `serialize`, `state`, `services`, and `handlers_system` modules are merged into the neighbouring module that owns the same concern, which keeps the import graph acyclic (`framing` and `payloads` are leaves; `tasks` and `context` depend on them; handlers depend on those; `dispatcher` depends on handlers; `__main__` depends on `dispatcher`). The protocol-control methods live in the dispatcher because they act on the protocol and the task registry, not on domain sessions. Each module is planned at or below 500 lines.

- **SD2 Contract file list.** `contracts/sidecar-protocol/v1/` contains:
  - `envelope.schema.json` (request, success response, error response, notification), `errors.schema.json` (error object and code enumeration of D4), `common.schema.json` (shared payload types above).
  - `methods/<method>.schema.json` for each v1 request method of D3, each defining `params` and `result`; long-running methods also define `finished_result`.
  - `notifications/task.progress.schema.json` and `notifications/task.finished.schema.json`.
  - `examples/<name>.<case>.json`: one request and one response per method, one `task.finished` example per long-running method on success, one `task.progress` example, one `task.finished` example per outcome, and one error response example per D4 code.
  Schemas use draft 2020-12, `additionalProperties: false` on params objects, and relative `$ref` resolved in tests through a `referencing.Registry` built from the files on disk. Reason: D2.

- **SD3 Handshake semantics.** `protocol_version` must match `^\d+\.\d+$`, otherwise -32602. A different major version returns -32001 with `data: { "supported_versions": ["1.0"] }`. A matching major with any minor is accepted, and the result reports `"1.0"`. Other methods are not gated on a prior handshake. Reason: D3 requires refusal only on a major mismatch; gating adds state with no protection, because the only client is the shell, which handshakes first under D8.

- **SD4 Response-before-submission ordering.** Long-running handlers return `DeferredStart(result, start)`; the dispatcher writes the response, then calls `start()`. Reason: under `InlineExecutor` the task completes inside `submit`, and without this rule `task.finished` would precede the response (research section 2).

- **SD5 Task identifiers.** `task-<n>` strings from a per-process counter. Reason: deterministic in tests and opaque to the client.

- **SD6 Progress emission.** Emission on `start` and on integer-percentage change; `fraction` `null` for an unknown total; no emission on `finish`. Reason: bounded message volume for per-item `advance` calls without reading a clock (research section 8).

- **SD7 Busy scope.** While a task is registered, every long-running method and every `match.transactions.list`/`pair`/`unpair` and `match.categories.list`/`pair`/`unpair` returns -32007. `system.handshake`, `system.ping`, `system.shutdown`, and `task.cancel` are always served. Reason: `DataSession`, `MatchSession`, and `CategoryMatchSession` hold no locks and are owned by at most one in-flight task; serving reads or mutations during a task would race with the worker thread.

- **SD8 Error mapping.** The mapping table under Protocol v1 Surface is normative. A `failed` task carries the mapped D4 object; an unexpected exception maps to -32603 with `data: { "exception_type": <class name> }`, and the traceback is logged to standard error only. Reason: one deterministic mapping, in `tasks.py`, tested per code.

- **SD9 QIF parse failures.** A QIF load whose statistics contain errors and whose transaction list is empty finishes `failed` with -32004 and the `parse_stats` object in `data`; the `DataSession` QIF fields are then cleared to the empty state the controller committed. A partial parse (errors and at least one transaction) finishes `succeeded` with the statistics in the result. Reason: the controller commits a failed parse as an empty list rather than raising, and the client needs a distinct failure signal.

- **SD10 Session invalidation.** Any successful `session.load_qif` or `session.load_excel` drops the current `MatchSession` and `CategoryMatchSession`, including a load served from the `DataSession` cache. Reason: D9 limits pairings to the lifetime of the loaded files, and a uniform rule keeps indices valid.

- **SD11 Preconditions (-32002).** `match.transactions.run` and `match.categories.run` require both sides loaded. `match.transactions.list`/`pair`/`unpair` require a `MatchSession`. `match.categories.list`/`pair`/`unpair` require a `CategoryMatchSession`. `session.save` with `merged_qif` requires a `MatchSession`; with `normalized_excel` it requires a `CategoryMatchSession` and a loaded Excel path. Reason: each method reads state that only an earlier method creates.

- **SD12 Index identity.** Bank index `i` is the position in `DataSession.qif_txns`, Excel index `j` the position in `DataSession.excel_txns`; category indices are positions in the sorted, de-duplicated name lists held by the `CategoryMatchSession`. Requests name rows by index only (D3). An index outside its list returns -32602; the handler translates category indices to names before calling `CategoryMatchSession`. `match.categories.pair` maps a `(False, message)` result to -32602 with the message. Unpairing a row that has no pair is a no-op that returns the current pairs. Reason: D3 index identity, and the controllers already raise `IndexError` for out-of-range positions.

- **SD13 Category name sources.** `match.categories.run` builds QIF names with `match_excel.extract_qif_categories` over dictionaries holding the `category` and `splits` of every loaded QIF transaction (built by `payloads.py`, not by `to_dict`, which raises for the sentinel date), and Excel names with `match_excel.extract_excel_categories(excel_path)` with the default column `Canonical MECE Category`. It calls `auto_match(threshold)` and checks the cancellation token before and after the call. Reason: using all loaded transactions makes category indices independent of transaction pairing; `auto_match` has no token parameter (issue #40 follow-up).

- **SD14 Logging.** Standard-error-only logging at INFO; `QUICKEN_HELPER_SIDECAR_LOG_LEVEL` overrides the level; an invalid value falls back to INFO with a WARNING log line; no log file. Reason: D1 reserves standard output for protocol, and the shell captures standard error.

- **SD15 Byte-level streams.** Binary handles with explicit UTF-8 and `\n`. Reason: Windows text-mode standard output translates `\n` to `\r\n` and may use a non-UTF-8 code page (research section 8).

- **SD16 Shutdown ordering.** Response, stop reading, cancel the running task, `TaskRunner.shutdown()`, final `task.finished` from the done callback, flush, exit 0. End of input follows the same order without a response. Reason: the client receives a terminal notification for every task it started.

- **SD17 Batches and client notifications.** A batch array returns one -32600 error with `id` `null`. A request without `id` is logged and ignored. Reason: v1 defines no batch use or client notification; rejecting batches keeps the one-response-per-line rule.

- **SD18 `TxnID` on `ExcelTransaction`.** Add `txn_id: str = field(default="", compare=False)` to `ExcelTransaction`. `build_transaction_no_splits` and `build_transaction_with_splits` set `txn_id` to `group.gid`, so `map_group_to_excel_txn` carries it on both paths. The `map_group_to_excel_txn` docstring line `id <- group.gid` is corrected to name `txn_id`. The explicit `__hash__` is unchanged, and `compare=False` keeps the dataclass-generated `__eq__` unchanged. The name `txn_id` mirrors `ExcelRow.txn_id`; it is not `id`, because the Tk Merge tab reads `getattr(e, "id", "")` and must not change. `io_service` writers use `to_dict()`, which does not include the new field. Existing tests and disposition:
  - `tests/data_model/excel/test_excel_transaction.py`: `test_excel_transaction_hash_is_stable`, `test_map_group_to_excel_txn_rejects_empty_group`, `test_build_transaction_no_splits_maps_single_row`, `test_build_transaction_no_splits_keeps_defaults_for_blank_row`, `test_build_transaction_with_splits_maps_memo_and_rationale`, and `test_get_security_max_and_map_security_attributes` stay unchanged and pass. New tests in the same file assert `txn_id == group.gid` for each builder path and assert that transactions differing only in `txn_id` compare equal and hash equal.
  - `tests/controllers/test_data_session.py`: the tests that monkeypatch `map_group_to_excel_txn` stay unchanged and pass.
  - `tests/gui_viewers/test_merge_tab.py`: unchanged and passes.
  Reason: D9 assigns the dropped `TxnID` finding to this child because the Excel payload exposes it.

- **SD19 Runtime validation.** Params are parsed by hand-written typed readers in `payloads.py`; `jsonschema` is imported only by tests. If Pyright strict reports missing stubs for `jsonschema`, `types-jsonschema` is added to the development group; no suppression is used. Reason: D2 makes `jsonschema` a development dependency.

- **SD20 `session.save` targets.** `merged_qif` follows the Tk merge save: `match_excel.apply_excel_splits(session, clear_top_category=True)`, then `match_excel.build_matched_only_txns(session)` when `only_matched` is `true` or `session.bank_txns` otherwise, then `io_service.write_qif(output_path)`; `transactions_written` is the written count. `normalized_excel` calls `CategoryMatchSession.apply_to_excel(excel_path, output_path)`; `transactions_written` is `null`. `apply_excel_splits` mutates bank transactions in place, as in the Tk tab; the copy design stays deferred (issue #40 follow-up 4). Reason: parity with the Tk save paths without a controller change.

- **SD21 Overwrite flag.** `convert.run` and `session.save` accept `overwrite` (default `false`). When the output path exists and `overwrite` is `false`, the request returns -32003 synchronously with `data: { "path", "reason": "exists" }` and no task starts. Existence is checked through the injected `SidecarServices.path_exists`. Reason: the renderer can ask the user and resend with `true`; the check is deterministic in tests with no filesystem access.

- **SD22 Non-match reasons.** `match.transactions.list` accepts `include_reasons`; when `true`, unpaired bank rows carry `MatchSession.nonmatch_reason(i)`. Reason: Tk parity without adding a method name to D3.

- **SD23 Load parameters.** `session.load_qif` passes `path` and `encoding` to `DataSession.load_qif`; `session.load_excel` passes `path` to `DataSession.load_excel`. Paths are used as given; a missing file surfaces as an `OSError` and finishes `failed` with -32003. Reason: the controllers own file access; a pre-check would duplicate it and race with the load.

- **SD24 Services seam.** `SidecarServices` holds the loaders, the conversion runner (`run_conversion_pipeline`), the category extractors, `apply_excel_splits`, `build_matched_only_txns`, `write_qif`, `path_exists`, and the `CategoryMatchSession` save call, each with a production default. Reason: tests inject fakes (including a loader that sends `task.cancel` mid-run) without temporary files, threads, or waits.

- **SD25 Entry-point test.** The `runpy.run_module` test runs `quicken_helper.sidecar` as `__main__` with `sys.stdin` and `sys.stdout` patched to in-memory streams holding a `system.shutdown` request, so the real `main` runs to exit code 0; it does not replace `main`. This amends the entry-point acceptance criterion during planning of issue #47. Reason: `runpy.run_module` re-executes `__main__.py`, which redefines `main`, so a replaced `main` is never called; running the real `main` covers the `__name__` guard and the production wiring.

## Constraints

- Python 3.12 floor (`requires-python = ">=3.12"` unchanged); Pyright strict with 0 errors; Black and Ruff clean with no new suppression.
- Per-file coverage of 85% line and 75% branch (`CLAUDE.md` `## Coverage Thresholds`) for every new or modified Python production file; no production file is excluded from measurement.
- File size: each new module is planned at or below 500 lines; no file reaches 801 lines; `config/file-size-baseline.json` is not edited.
- Tests use in-memory streams (`io.BytesIO`), `TaskRunner(InlineExecutor())` or a test-side queued executor, and injected fakes. No temporary files, no real waits, no sleeps, no `threading.Event` waits, no network, no subprocess.
- Test files live under `tests/sidecar/` and are named `test_sidecar_<module>.py` (for example `test_sidecar_framing.py`, `test_sidecar_dispatcher.py`, `test_sidecar_tasks.py`, `test_sidecar_context.py`, `test_sidecar_payloads.py`, `test_sidecar_handlers_session.py`, `test_sidecar_handlers_match.py`, `test_sidecar_main.py`), plus `test_sidecar_contract.py` and `test_sidecar_convert_parity.py`. Shared helpers live in the non-test module `tests/sidecar/sidecar_harness.py`. Basenames are unique across `tests/`.
- No edit of the protected Tk modules or their tests. The sidecar imports nothing from `merge_tab.py`, `convert_tab.py`, `app.py`, or `scaling.py`, and imports no `tkinter`.
- D3 method and notification names and D4 codes and names are used exactly as written in the epic; renaming one requires an update of the epic narrative in the same change.
- `jsonschema` is stated in the pull request body with its reason.
- Plan size: the atomic plan for this spec fits within 20 tasks and 250 lines.
- Evidence is written under `.dev/active/0047-desktop-python-sidecar/evidence/<kind>/`.

## Risks

- **Stream corruption by stray output.** Mitigated by SD15 and the standard-output redirect; covered by a test that a `print` during handling reaches standard error, not the protocol stream.
- **Worker-thread writes interleaving with responses.** Mitigated by the single locked `MessageWriter`.
- **Inline-executor ordering.** Mitigated by SD4; a test asserts response-first order.
- **Cooperative cancellation gaps.** The `write` step, `apply_excel_splits`, and `CategoryMatchSession.auto_match` have no internal check points; a cancel during them completes the step. The outcome reports the real result; documented in SD13 and SD20.
- **In-place mutation on `merged_qif` save.** A repeated save re-applies splits, as in the Tk tab; idempotence is not guaranteed and is deferred to issue #40 follow-up 4.
- **`jsonschema` typing under Pyright strict.** Mitigated by SD19.
- **Lock file drift.** CI runs `poetry check --lock`; `poetry.lock` is committed with the dependency.
- **`ExcelTransaction` equality.** Mitigated by `compare=False` (SD18) and an equality and hash test.

## Acceptance Criteria

- [ ] Each request method listed in epic decision D3 (`system.handshake`, `system.ping`, `system.shutdown`, `session.load_qif`, `session.load_excel`, `convert.run`, `match.transactions.run`, `match.transactions.list`, `match.transactions.pair`, `match.transactions.unpair`, `match.categories.run`, `match.categories.list`, `match.categories.pair`, `match.categories.unpair`, `session.save`, `task.cancel`) is implemented under its exact name, and `system.handshake` returns that list sorted in `methods`.
- [ ] Each notification of epic decision D3 (`task.progress`, `task.finished`) is emitted with the params defined in this spec.
- [ ] `contracts/sidecar-protocol/v1/` contains `envelope.schema.json`, `errors.schema.json`, `common.schema.json`, a `methods/<method>.schema.json` for each D3 request method, `notifications/task.progress.schema.json`, `notifications/task.finished.schema.json`, and an `examples/` directory, all in JSON Schema draft 2020-12.
- [ ] Contract tests drive every D3 method and notification through the dispatcher with in-memory streams and validate each written response, error, and notification against its schema with `jsonschema`.
- [ ] A contract test validates every file under `contracts/sidecar-protocol/v1/examples/` against its schema with `jsonschema`, and a completeness test fails when a D3 method or notification lacks a schema or example, or a D4 code lacks an error example.
- [ ] A differential test runs `convert.run` through the dispatcher and `run_conversion_pipeline` directly on the same in-memory QIF input and request, and asserts identical written output text; a negative control with an altered request asserts different text.
- [ ] Tests assert the per-task order response, then zero or more `task.progress`, then a single `task.finished` with no later message for that task, under `TaskRunner(InlineExecutor())`.
- [ ] Tests assert `task.progress` `fraction` values for a known total and `null` for an unknown total, with emission on `start` and on integer-percentage change only.
- [ ] Mid-run cancellation (a fake loader that sends `task.cancel` from inside the operation) and pre-start cancellation (a queued test executor) each finish with `outcome` `cancelled` and error code -32006, with no real waits.
- [ ] Each D4 error code (-32700, -32600, -32601, -32602, -32603, -32001, -32002, -32003, -32004, -32005, -32006, -32007) is produced by at least one tested path, and each produced error object carries the D4 name as `message`.
- [ ] A second long-running request, or a `match.*.list`, `pair`, or `unpair` request, while a task is registered returns -32007; `system.handshake`, `system.ping`, `system.shutdown`, and `task.cancel` are served during a task.
- [ ] `system.handshake` with a different major version returns -32001; a matching major with a different minor is accepted; a malformed version string returns -32602.
- [ ] Transaction and category payloads carry a zero-based `index`; `match.transactions.pair`/`unpair` and `match.categories.pair`/`unpair` accept indices only; an out-of-range index returns -32602; tests assert that pairing by index selects the row at that position when rows with equal values exist.
- [ ] A successful load of either side drops the existing `MatchSession` and `CategoryMatchSession`, and a following `match.*.list` returns -32002.
- [ ] `session.save` with `merged_qif` and with `normalized_excel` writes through the injected services, and an existing output path with `overwrite` `false` returns -32003 before any task starts.
- [ ] `ExcelTransaction` has `txn_id: str = field(default="", compare=False)`; both builder paths of `map_group_to_excel_txn` set `txn_id` to `group.gid`; transactions differing only in `txn_id` compare equal and hash equal; Excel transaction payloads carry `txn_id`.
- [ ] The existing tests in `tests/data_model/excel/test_excel_transaction.py`, `tests/controllers/test_data_session.py`, and `tests/gui_viewers/test_merge_tab.py` pass without modification of their existing test functions.
- [ ] No module under `quicken_helper/sidecar/` imports `socket`, `http`, `asyncio` servers, or any network library, and a test asserts that a full in-memory session (handshake, load, shutdown) completes using only the injected streams.
- [ ] Standard output carries protocol messages only: a test asserts that every written line parses as a JSON-RPC message, and that log output and a `print` during handling reach standard error.
- [ ] `python -m quicken_helper.sidecar` is the entry point: `quicken_helper/sidecar/__main__.py` calls `main()` under the `__name__` guard, a `runpy.run_module` test of `quicken_helper.sidecar` with patched process streams runs the real `main` to a clean exit (SD25), and `main()` returns 0 after `system.shutdown` and after end of input.
- [ ] `quicken_helper/gui_viewers/merge_tab.py`, `convert_tab.py`, `app.py`, and `scaling.py` and their tests are unchanged on the branch (`git diff` against `main` lists none of them), and the tests under `tests/gui_viewers/` pass.
- [ ] `jsonschema` is in the Poetry development group only, `poetry.lock` is updated, `poetry check --lock` passes, and no module under `quicken_helper/` imports `jsonschema`.
- [ ] Every new or modified Python production file meets 85% line and 75% branch coverage, read per file from `artifacts/python/coverage.json`, and no production file is excluded from measurement.
- [ ] `poetry run pyright` reports 0 errors in strict mode, and Black and Ruff pass with no new suppression comment.
- [ ] `requires-python` stays `>=3.12`, and the package uses no language or standard-library feature newer than Python 3.12.
- [ ] Every new test file is under `tests/sidecar/`, named `test_sidecar_<module>.py`, and has a basename unique across `tests/`.
- [ ] No test creates a temporary file or directory, sleeps, waits on a real timer or event, opens a network connection, or starts a subprocess.

## Traceability to Epic Decisions

| Epic decision | Spec sections | Acceptance criteria topics |
|---|---|---|
| D1 Transport | Behavior: Protocol framing; SD14, SD15, SD17 | stdio only; stdout protocol only; logs to stderr |
| D2 Contract location | SD2, SD19 | contract tree; schema and example validation; `jsonschema` development dependency |
| D3 Protocol v1 surface | Protocol v1 Surface; SD3, SD4, SD5, SD6, SD12, SD20, SD21, SD22 | method and notification names; handshake; ordering; progress; index identity; save |
| D4 Error codes | Error code table; SD7, SD8, SD9, SD11, SD21 | each code produced by a tested path; busy; version mismatch |
| D5 Python layout | SD1, SD24; Behavior: Lifecycle and Task model | entry point; module separation; injected streams; `TaskRunner` use |
| D9 `TxnID` | SD10, SD18 | `txn_id` field and builders; session invalidation on load |
| Owner constraints | Constraints | Tk modules unchanged; coverage; Pyright strict; Python 3.12; unique basenames; no temporary files or waits |
