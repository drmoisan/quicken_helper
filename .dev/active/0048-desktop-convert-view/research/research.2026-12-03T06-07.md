# desktop-convert-view - Research

- Issue: #48 (child of epic gui-modernization, epic issue #44, wave 2, complexity C2)
- Research stamp: 2026-12-03T06-07 (supplied by the delegating orchestrator; the researcher has no clock tool)
- Inputs read: `.dev/epics/gui-modernization/epic.md`; `.dev/active/0048-desktop-convert-view/issue.md`; `quicken_helper/gui_viewers/convert_tab.py`, `csv_profiles.py`, `helpers.py`; `quicken_helper/controllers/conversion_pipeline.py`, `pipeline.py`; `.dev/active/0042-phase-12-configurable-pipelines/spec.md` (targeted search only); `.dev/active/0028-convert-tab-empty-input-path-guard/issue.md`; `.dev/active/0040-phase-12-background-tasks-progress-hooks/spec.md`; the potentials `2026-12-03-desktop-python-sidecar.md`, `desktop-electron-shell.md`, `desktop-frontend-toolchain.md`; `docs/README.md` (Convert references).
- Source facts are cited by file and symbol. No numeric acceptance criterion is proposed in this document, so no `## Numeric Derivation Evidence` section applies.

## Summary

- The Tk Convert tab is a single synchronous form (`ConvertTab`) with two path fields, an output format choice, a CSV profile list, an explode-splits flag, payee filters (text, match mode, case flag, combine mode), a date range, a run button, and a log pane. No control is ever enabled or disabled; every control is always active.
- `ConvertTab.run_conversion` validates the paths (`validate_conversion_paths`), asks for overwrite confirmation, loads, filters by date then by payee, writes, and reports through message boxes and the log pane. The default pipeline in `quicken_helper/controllers/conversion_pipeline.py` reproduces everything except path validation, overwrite policy, payee text parsing, statistics display, and message boxes (`0042` spec states these stay in the caller).
- `ConversionRequest` already fixes the parameter vocabulary for `convert.run`: `input_path`, `output_path`, `output_format` (`csv` or `qif`), `csv_profile`, `explode_splits`, `date_from`, `date_to`, `payee_queries`, `payee_match_mode`, `payee_case_sensitive`, `payee_combine`, `encoding`. The Tk emit value `data_model` maps to `qif`.
- The sidecar potential does not list convert parameter or result fields, the overwrite policy, the CSV profile list, the parse statistics result, an error `data.field` for input validation, or per-step progress messages. Each is a gap carried in `## Upstream Contract Gaps` with the D3 method it rides on; none needs a new method name.
- The empty-input guard (issue #28) is the exact pair of messages `Please select a valid input QIF file.` (empty, whitespace-only, missing, or directory input) and `Please choose an output file.` (empty or whitespace-only output). The view reproduces the empty and whitespace checks purely; existence and directory checks need the sidecar.
- Cancellation is cooperative: the pipeline checks the token before each of four steps and not after the sink, so a cancel during `write` yields `succeeded`. The view must treat `succeeded` after a cancel request as success.
- Recommended design: a pure reducer, a parameter and validation helper, an error-message mapper, and a presentational view under `desktop/renderer/convert/`, with an injected narrow API interface so every test uses a fake and nothing imports `electron` or Node.
- No step requires human interaction (see `## Automation Feasibility`).

## Tk Convert Tab Inventory

Defaults are the initial values set in `ConvertTab._build`. "Always enabled" means no code path calls `state=` toggling on that widget (verified: the only `state` argument in the module is `readonly` on the comboboxes).

| Control / behavior | Tk symbol | Notes |
|---|---|---|
| Input path text field | `in_path` (`tk.StringVar`), `ttk.Entry` in the `Files` frame | Default empty. Free text; value is stripped at validation and at use. |
| Input Browse button | `ConvertTab._browse_in` | `filedialog.askopenfilename`, title `Select input file`. Filters in order: `QIF / QFX files` (`*.qif`, `*.qfx`, `*.ofx`), `QIF files`, `QFX/OFX files`, `All files`. Sets the field only when a path is returned. Does not derive or change the output path. |
| Output path text field | `out_path` (`tk.StringVar`), `ttk.Entry` | Default empty. Stripped at validation and at use. |
| Output Browse button | `ConvertTab._browse_out` | `filedialog.asksaveasfilename`, title `Select output file`. For emit `data_model`: default extension `.qif`, filters `QIF files`, `All files`. Otherwise default extension `.csv`, filters `CSV files`, `All files`. Sets the field only when a path is returned. |
| Output extension derivation | `ConvertTab._update_output_extension`, bound by `emit_var.trace_add("write", ...)` | Runs only when the emit value changes. Desired extension is `.csv` for emit `csv`, otherwise `.qif`. If the output field is blank and the input field is non-blank, the output becomes the input path with its suffix replaced by the desired extension (`Path.with_suffix`). If the output field is non-blank, its extension is replaced only when the current extension (lowercased) is empty, `.csv`, or `.qif`; an empty extension gets the desired extension appended. Any other extension is left alone. Never runs on input selection or on typing. |
| Emit radio buttons | `emit_var`, values `csv` (label `CSV`) and `data_model` (label `QIF`) | Default `csv`. |
| CSV Profile combobox | `csv_profile`, readonly, values `default`, `quicken-windows`, `quicken-mac` | Default `default`. Always enabled, including for QIF output (ignored then). Profile definitions (headers, row writers) live in `csv_profiles.py` (`WIN_HEADERS`, `MAC_HEADERS`, `write_csv_quicken_windows`, `write_csv_quicken_mac`). |
| Explode splits checkbox | `explode_var`, label `Explode splits (CSV only)` | Default off. Effective only for emit `csv` with profile `default`; ignored for named profiles and for QIF. |
| Payee filters text box | `payees_text` (`tk.Text`, 4 rows), `ConvertTab._parse_payee_filters` | Label `Payee filters (comma or newline separated):`. Parsing: strip the whole text; empty gives no filters; replace commas with newlines, split lines, strip each, drop empty entries. |
| Match mode combobox | `match_var`, readonly, values `contains`, `exact`, `startswith`, `endswith`, `glob`, `regex` | Default `contains`. Semantics in `helpers.local_filter_by_payee` and the legacy `filter_by_payee`. |
| Case sensitive checkbox | `case_var` | Default off. |
| Combine combobox | `combine_var`, readonly, values `any`, `all` | Default `any`. `any` is a union in first-seen order; `all` applies the queries successively. |
| Date from / Date to fields | `date_from`, `date_to` (`ttk.Entry`, width 16) | Default empty. Hint label `(Formats: mm/dd'yy, mm/dd/yyyy, yyyy-mm-dd)`. Parsed by `helpers.parse_date_maybe` (formats `%m/%d'%y`, `%m/%d/%Y`, `%Y-%m-%d`; curly apostrophe and backtick normalized to `'`). An unparseable bound is silently treated as absent; when at least one bound is parsed, records with an unparseable date are dropped (`helpers.filter_date_range`). |
| Run Conversion button | `ConvertTab.run_conversion` | Synchronous on the Tk thread; no progress, no cancel, and the button is not disabled while running. |
| Quit button | `command=self.master.destroy` | Window concern; belongs to the shell, not the view. |
| Log pane | `log` (`tk.Text`, 12 rows), `ConvertTab.logln` | Appends lines and scrolls to the end. Lines emitted: `Parsing QFX/OFX…` or `Parsing QIF…` (by input suffix, case-insensitive); `Parsed N transactions (lines=L, skipped=S).`; `Parse warnings:` followed by `- <error>` lines when the parse reported errors; `Filtering by date range: from=<value or MIN> to=<value or MAX>`; `Applying payee filters: [...] (mode=..., case=yes|no, combine=...)`; `Transactions after filters: N`; one `Writing ...` line naming the writer (QIF, CSV Quicken Windows profile, CSV Quicken Mac/Mint profile, CSV exploded splits, CSV flattened) and the output path; `ERROR: <message>` on failure. The log is never cleared between runs. |
| Path validation | `validate_conversion_paths`, `_is_existing_file` | See `## Empty-Input Guard`. Failure: `messagebox.showerror("Error", message)` and return. |
| Overwrite confirmation | `run_conversion`, `mb.askyesno("Confirm Overwrite", ...)` | Runs only when the output path exists. Text: `The file already exists:\n\n<path>\n\nDo you want to overwrite it?`. Answer no returns silently with no message. |
| Input loading and encoding | `_load_qif_transactions_with_stats` | Reuses `DataSession` cached transactions when a session is injected and `session.qif_path` equals the input path. Otherwise `.qfx`/`.ofx` use `parse_qfx`; everything else is QIF through `qif_loader.load_transactions_with_stats` with encoding `utf-8`. The encoding is not a user control. |
| Parse statistics report | `_maybe_report_stats`, `ParseStats` | Logs the summary line. When `stats.errors` is non-empty, also logs each error and shows `showinfo("Parse warnings", summary + "\n" + errors)`. |
| Filter order | `run_conversion` | Date range first, then payee filters; each only when its options are non-empty. |
| Writer selection | `run_conversion` | Emit `data_model`: `io_service.write_qif`; success text `Filtered QIF written:\n<path>`. Emit `csv`: profile `quicken-windows` or `quicken-mac` through `io_service.write_csv(profile=...)`; otherwise `legacy.qif_writer.write_csv_exploded` when explode is on, else `write_csv_flat`; success text `CSV written:\n<path>` (title `Done`). |
| Error handling | `run_conversion` outer `try/except Exception` | `log.exception(...)`, `showerror("Error", str(e))`, and `logln("ERROR: ...")`. Every failure, including parse and write errors and an invalid regex, takes this one path. |
| Logging | module `log` | `log.info` at run start (`in=`, `out=`), `log.debug` for parser choice, `log.exception` on failure. Not user-visible. |
| Threading and progress | none | No thread, `after`, or progress widget. `logln` calls `update_idletasks` so the log redraws during the blocking run. |

## Conversion Pipeline Inputs and Outputs

Source: `quicken_helper/controllers/conversion_pipeline.py` (`ConversionRequest`, `ConversionContext`, `run_conversion_pipeline`, `load_conversion_transactions`, `write_conversion_output`) and `quicken_helper/controllers/pipeline.py` (`Pipeline.run`).

Inputs `convert.run` must carry to reproduce the Tk tab:

| `ConversionRequest` field | Tk source | Notes |
|---|---|---|
| `input_path` | `in_path`, stripped | Required, non-empty. |
| `output_path` | `out_path`, stripped | Required, non-empty. |
| `output_format` | `emit_var` (`csv`, `data_model` becomes `qif`) | Allowed set `csv`, `qif`; any other value raises `ValueError` at construction. |
| `csv_profile` | `csv_profile` | Allowed set `default`, `quicken-windows`, `quicken-mac`. |
| `explode_splits` | `explode_var` | Used only for `csv` with profile `default`. |
| `date_from`, `date_to` | `date_from`, `date_to`, stripped | Passed as text; the filter parses them. |
| `payee_queries` | `_parse_payee_filters` result | A tuple of strings (JSON array); empty keeps every record. |
| `payee_match_mode` | `match_var` | Allowed set of six values. |
| `payee_case_sensitive` | `case_var` | Boolean. |
| `payee_combine` | `combine_var` | `any` or `all`. |
| `encoding` | not exposed in Tk (hard-coded `utf-8`) | The view omits it; the sidecar uses the dataclass default `utf-8`. |

Sequence: `Pipeline.run` calls `progress.start(4, label="conversion")`, then for each of the steps `load`, `filter_date_range`, `filter_payees`, `write`: `check_cancelled`, run the step, `progress.advance(1)`; `finish` runs on every exit path. A step failure becomes `PipelineStepError` naming the step with the original exception as `__cause__`; cancellation propagates as `OperationCancelledError`. No cancellation check follows the sink.

Result data available from the final `ConversionContext`: `transactions` (after filters, which equals the number written) and `stats` (`ParseStats`: `lines_read`, `transactions_parsed`, `transactions_skipped`, `errors`). The view needs these result fields in `task.finished` `result`:

| Result field | Purpose in the view |
|---|---|
| `output_path` | Success text (`CSV written:` or `Filtered QIF written:` plus the path). |
| `output_format` | Selects the success text. |
| `transactions_written` | Replaces the `Transactions after filters: N` log line. |
| `stats.lines_read`, `stats.transactions_parsed`, `stats.transactions_skipped` | Replaces the `Parsed N transactions (lines=L, skipped=S).` line. |
| `stats.errors` (array of strings) | Replaces the `Parse warnings` dialog and log lines. |

Behavior differences the pipeline introduces relative to the Tk tab (each becomes a parity-table row in the spec):

- No `DataSession` cache reuse: the pipeline always parses the file. Output is identical; only time differs.
- No overwrite policy and no validation; the sidecar or the view must supply both (see gaps).
- A QIF parse failure is returned by `qif_loader.load_transactions_with_stats` as an empty list plus a `ParseStats` error, so the Tk tab and the pipeline both continue and write an empty output. The sidecar decides whether this surfaces as `-32004` or as a success with warnings (see `## Risks and Open Questions`).
- Progress is four coarse units labeled `conversion`; the reporter receives no step name, so the per-step log lines of the Tk tab cannot be reproduced from `task.progress` unless the sidecar adds a message.

## Empty-Input Guard

Verified from `validate_conversion_paths` in `convert_tab.py` and the issue #28 record (`issue.md`; that feature folder holds no `spec.md`, only the issue, plan, and review artifacts).

- Order: input is checked before output. The first failing check returns its message; the second is not evaluated.
- Input: `in_text.strip()` empty, or the stripped path is not an existing non-directory file, returns exactly `Please select a valid input QIF file.` Emptiness is rejected before any filesystem predicate, because `Path("")` is the current directory.
- Output: `out_text.strip()` empty returns exactly `Please choose an output file.` There is no check that the output is a directory or that its parent exists.
- Presentation: `showerror("Error", message)`, then the run returns without writing the log and without prompting for overwrite.
- Issue #28 acceptance outcomes the view must preserve: empty input shows the input message; empty output shows the output message; a directory input is rejected with the input message; the guard fires on every platform and not through the broad exception handler.
- View split: the empty and whitespace-only checks are pure and belong in the renderer helper with the exact messages above. Existence and directory checks need the filesystem and therefore run in the sidecar; the view maps that rejection back to the same input message (see gap G3).

## Progress and Cancellation Semantics

Source: the `0040` spec (`quicken_helper/utilities/progress.py`, `quicken_helper/controllers/task_runner.py`) and D3.

- `convert.run` returns `{ "task_id": ... }` at once. `task.progress` carries `task_id`, `fraction` (0..1 or `null`), and `message`; `task.finished` carries `task_id`, `outcome` (`succeeded`, `failed`, `cancelled`), plus `result` or `error`.
- The conversion pipeline reports a determinate total of 4 units, so `fraction` takes the values 0.25, 0.5, 0.75, and 1.0 after the four steps if the sidecar maps `advance` over `start(total)`. The view renders `fraction` as a determinate bar when non-null and an indeterminate bar when `null`, and shows `message` when non-empty.
- Reporter contract: `start` once, `advance(1)` after each step, `finish` exactly once on every exit path. The view must not rely on a final `fraction` of 1 to detect completion; only `task.finished` ends the task.
- Cancellation: `task.cancel` with the `task_id`. The token is checked before each step. Outcomes: cancelled before start gives `cancelled`; cancelled while a step runs takes effect at the next step boundary; cancelled during the `write` step (the last) is never observed, so the task reports `succeeded` and the output file exists. A step already completed is not undone, so a cancel after `write` began can leave nothing, or a complete file, but the 0040 spec records that mid-write cancellation is not supported (no partial-file design). The view therefore shows `Cancelling...` after the request and resolves to whichever `task.finished` outcome arrives.
- Thread model: notifications arrive on the sidecar's reporter thread and are serialized on the stdout stream; the view receives them in order through `onNotification`.
- One task at a time: a second long-running request while a task is active returns `-32007 busy`. The view disables Run while its own task is active and handles `-32007` for a task started elsewhere.
- Ordering hazard: a `task.progress` or `task.finished` notification can reach the renderer before the `convert.run` response promise resolves. The view controller subscribes before invoking and buffers notifications received in the `starting` state until the `task_id` is known, then replays those with the matching id.

## Upstream Contract Gaps

The sidecar potential states the D3 surface and the conversion pipeline as a handler dependency but lists no convert request or result fields. The shell potential names `window.quickenHelper` (`invoke`, `onNotification`, file dialogs) and a renderer API client that "surfaces the sidecar status" without exact signatures. The gaps below are fields or behaviors the view needs; each rides on an existing D3 method (no new method is proposed).

| # | Gap | Rides on | Recommended resolution for the sidecar spec |
|---|---|---|---|
| G1 | `convert.run` request fields. | `convert.run` params | Adopt the `ConversionRequest` field names verbatim as snake_case params (table in `## Conversion Pipeline Inputs and Outputs`); `encoding` optional; unknown params rejected with `-32602`. The JSON Schema enums for `output_format`, `csv_profile`, `payee_match_mode`, and `payee_combine` are the source of the view's option lists. |
| G2 | CSV profile list (and the other option lists with defaults). | `convert.run` params schema enums; optionally the `system.handshake` result | Default: no handshake change. The renderer keeps static constants in `desktop/shared/` pinned to the schema enums by a contract test, as D2 prescribes for hand-written types. If the sidecar later wants runtime-discoverable profiles, an additive `capabilities.convert` object in the `system.handshake` result is the carrier; the view treats its absence as "use static constants". |
| G3 | Input validation outcome with a field name. | `convert.run` error response | The sidecar validates `input_path` (non-empty after trimming, exists, is a file) and `output_path` (non-empty) before creating the task and answers `-32602` with `error.data.field` of `input_path` or `output_path`. The view maps `input_path` to `Please select a valid input QIF file.` and `output_path` to `Please choose an output file.` Without `data.field`, the view falls back to the generic message of the error. |
| G4 | Overwrite policy and confirmation. | `convert.run` param `overwrite` (boolean, default false) | When the output exists and `overwrite` is false, the sidecar answers `-32003 io_error` with `error.data.reason` of `output_exists` before creating a task. The view then asks `The file already exists: <path>. Do you want to overwrite it?` and re-sends the same request with `overwrite: true`. This reproduces `Confirm Overwrite` without the renderer touching the filesystem. The native save dialog also confirms overwrite for a path chosen by Browse; the second prompt for such a path is avoided by passing `overwrite: true` when the path came from the save dialog (the dialog adapter already confirmed). |
| G5 | Result payload. | `task.finished` `result` of the convert task | Fields listed in `## Conversion Pipeline Inputs and Outputs`: `output_path`, `output_format`, `transactions_written`, `stats` (`lines_read`, `transactions_parsed`, `transactions_skipped`, `errors`). |
| G6 | Failure payload for a pipeline step failure. | `task.finished` `error` (outcome `failed`) | `error` carries `code`, `message`, and `data.step` (the `PipelineStepError.step_name`: `load`, `filter_date_range`, `filter_payees`, or `write`). Without `data.step` the view shows the message only. |
| G7 | Progress messages per step. | `task.progress` `message` | The sidecar progress adapter derives `message` from the pipeline label and the step index (for example `conversion: step 2 of 4`) or, preferably, the step name; the current reporter protocol passes only `advance(1)`. Default: the view shows `fraction` and the message when given and does not depend on its text. |
| G8 | Browse dialog parameters. | Preload bridge file dialog functions (D7), not a D3 method | The dialogs must accept a title, a list of filters (`name`, `extensions`), and a `defaultPath` or default extension, and return a path or `null` on cancel. The input filters must include `qif`, `qfx`, `ofx` and all files; the output filters follow the emit format. |
| G9 | Cancel result handling. | `task.cancel` | The response when the task already finished (`-32005 task_not_found`) must be tolerated by the view (ignored; the final state arrives through `task.finished`). Confirm in the sidecar spec that `task.cancel` for an unknown id returns `-32005`. |
| G10 | Sidecar status for disabling the view. | Renderer API client (shell child) | The view needs a readable status (`starting`, `ready`, `fatal`) and a subscription, as the shell potential states. The view disables Run unless the status is `ready`. |

## Error Code Mapping

The view classifies by where an error arrives: a JSON-RPC error response to `convert.run` or `task.cancel`, an `error` object in `task.finished` with outcome `failed`, an outcome `cancelled`, or a transport and lifecycle failure surfaced by the API client.

| Code | Name | Arrives from | Expected user-facing behavior |
|---|---|---|---|
| -32602 | invalid params | `convert.run` response | If `data.field` is `input_path` show `Please select a valid input QIF file.`; if `output_path` show `Please choose an output file.`; otherwise show the server message in an error banner. Form values are preserved; no task starts. |
| -32007 | busy | `convert.run` response | Show `Another operation is running. Try again when it finishes.`; keep form values; Run stays available. |
| -32002 | invalid_state | `convert.run` response (conversion has no session precondition, so this is unexpected) | Show the server message in the error banner; treated as a generic failure. |
| -32003 | io_error | `convert.run` response (`data.reason` of `output_exists`) | Open the overwrite confirmation; on confirm resend with `overwrite: true`, on decline return to idle with no message (parity with the Tk silent decline). Any other `io_error`: show the message in the error banner. |
| -32003 | io_error | `task.finished` failed (read or write failure) | Error banner with the message and a log line `ERROR: <message>`; the form is re-enabled. |
| -32004 | input_parse_error | `task.finished` failed (input could not be parsed) | Error banner with the message and a log line; the form is re-enabled. If the sidecar instead reports parse problems as `stats.errors` on success, the view lists them as warnings. |
| -32006 | task_cancelled | `task.finished` with outcome `cancelled`, or an error response if the sidecar uses the code | Show `Conversion cancelled.`; no error styling; the form is re-enabled. |
| -32005 | task_not_found | `task.cancel` response | Ignore; the task already finished and its `task.finished` notification determines the state. |
| -32001 | protocol_version_mismatch | handshake, owned by the shell | Not received by the view; the shell reports a fatal state, and the view shows the disabled message below. |
| -32700, -32600, -32601, -32603 | parse, request, method, internal | any response | Generic failure: show `The conversion could not be started.` with the server message when present; log the code. |
| (none) | transport or fatal state (D8) | API client status and rejected `invoke` promise | When status is `starting` the view shows `Waiting for the conversion service...` with Run disabled; `fatal` shows `The conversion service is not available. Restart the application.` with all controls disabled. A rejected `invoke` while the status is `ready` is a generic failure. An active task whose sidecar dies is ended in the view as failed with the same fatal message (no `task.finished` can arrive). |

Unknown or unexpected codes fall back to the generic failure presentation and never crash the view.

## Recommended View Design

Approach selected: a presentational React view driven by a pure reducer, with all side effects behind one injected interface. Rejected alternatives: (a) state held in component hooks with inline `invoke` calls, because the reducer and helper logic would then need component rendering to reach 85% line and 75% branch coverage and would be harder to test deterministically; (b) a global store library, because the form is local to one view and the epic adds no state dependency (D6 lists none).

Layout under `desktop/renderer/convert/` (each file is a production file with its own coverage, each well under 500 lines):

| File | Responsibility | Pure |
|---|---|---|
| `convertTypes.ts` | Form model, option constants (`OUTPUT_FORMATS`, `CSV_PROFILES`, `MATCH_MODES`, `COMBINE_MODES`), defaults equal to the Tk defaults, and result and error shapes. Types shared with the sidecar contract (request and result) may live in `desktop/shared/` instead; the renderer file re-exports them. | yes |
| `convertParams.ts` | `parsePayeeFilters(text)` (comma and newline split, trim, drop empties), `deriveOutputPath(input, output, format)` implementing `_update_output_extension` with string logic only (no Node `path`; separators `/` and `\`; only the last path segment is examined), `validateForm(form)` returning the Tk message or `null`, and `buildConvertParams(form, overwrite)` producing the `convert.run` params. | yes |
| `convertErrors.ts` | `describeError(source, code, message, data)` returning the banner text and the action (`none`, `confirm_overwrite`, `show_input_field_error`, `show_output_field_error`) per `## Error Code Mapping`. | yes |
| `convertState.ts` | Reducer and action types. States: `idle`, `starting`, `running` (with `task_id`, `fraction`, `message`), `cancelling`, `succeeded` (result), `failed` (error), `cancelled`, `confirming_overwrite`. Transitions: `edit` (field changes, applying `deriveOutputPath` when the emit format changes), `submit`, `started`, `progress`, `finished`, `cancel_requested`, `overwrite_confirmed`, `overwrite_declined`, `request_failed`, `status_changed`, `log_cleared`. Stale `task_id` notifications are ignored. Buffers early notifications while `starting`. | yes |
| `convertApi.ts` | The narrow injected interface (below). No import from any other layer. | types only |
| `ConvertView.tsx` | Renders the form, progress bar, log, banner, and the overwrite confirmation; wires reducer to the API in `useEffect`; no business logic. | no |

Injected interface (declared in `convertApi.ts`, structurally satisfied by the shell's renderer API client through a thin adapter that the shell child or this child owns):

- `invoke(method: "convert.run" | "task.cancel", params): Promise<result>`; rejection carries the JSON-RPC `code`, `message`, and `data`.
- `onNotification(listener): unsubscribe` delivering `task.progress` and `task.finished`.
- `selectInputFile(options): Promise<string | null>` and `selectOutputFile(options): Promise<string | null>` (dialog parameters per G8).
- `getStatus()` and `onStatusChange(listener): unsubscribe` returning `starting`, `ready`, or `fatal`.

`ConvertView` takes the interface as a prop, never reads `window.quickenHelper` directly, and imports only from `desktop/renderer/` and `desktop/shared/` (D6 boundary), so `dependency-cruiser` passes and no `electron` or Node module is reachable.

Behavior details fixed by this design:

- Defaults equal the Tk defaults: emit `csv`, profile `default`, explode off, match `contains`, case off, combine `any`, empty dates and payees.
- Input Browse sets only the input; it does not derive the output (Tk parity). The emit change derives the output extension exactly as `_update_output_extension`.
- Intentional improvement recorded as a documented difference: with emit `qif`, the CSV profile and explode controls are disabled (the Tk tab leaves them enabled and ignores them). Default resolution: adopt the difference, because it removes a silently ignored option; it does not change the produced output.
- Run is disabled while the state is `starting`, `running`, `cancelling`, `confirming_overwrite`, or the sidecar status is not `ready`. A Cancel button is shown only in `running`.
- The log pane is built from reducer state: lines derived from the run start, `message` of progress, and the final result (summary, warnings, `Transactions after filters`, `Writing...`), plus `ERROR:` lines. It is cleared at each submit (documented difference: the Tk log accumulates across runs). The success message replaces the `Done` dialog with an inline status (no modal), also documented.
- The view does not trim stored form text; trimming happens in `validateForm` and `buildConvertParams` (parity with the Tk strip at use).

Tests under `tests/desktop/renderer/convert/` (mirror layout, `*.test.ts` and `*.test.tsx`, jsdom, React Testing Library, fake API client with a manual notification emitter; no timers, no temp files, no network):

- `convertParams.test.ts`: payee parsing cases (empty, commas, newlines, mixed, whitespace); `deriveOutputPath` for blank output with and without input, replace-extension for `.csv` and `.qif` (case-insensitive), append for no extension, no change for other extensions, both separators, dotted directory names; `validateForm` for empty, whitespace, and valid; `buildConvertParams` for each output format and profile, `qif` mapping, omitted `encoding`.
- `convertErrors.test.ts`: every row of the error table, including unknown codes.
- `convertState.test.ts`: every transition, the stale `task_id` rule, the early-notification buffer, cancel-after-final-step resolving to `succeeded`.
- `ConvertView.test.tsx`: selection through the fake dialogs (including cancelled dialog), option changes, the QIF-disables-CSV-options rule, start, progress, cancel, success, each handled error code, the overwrite confirm and decline paths, and the disabled and fatal states.
- A contract test (shared with the shell child's `ajv` tests, or local to this child) validating `buildConvertParams` output against the `convert.run` request schema in `contracts/sidecar-protocol/v1/methods/` once the sidecar publishes it.

The Tk files (`convert_tab.py`, `csv_profiles.py`, `helpers.py`) are not edited by this child (epic owner constraint); `csv_profiles.py` and `helpers.py` relocate in the retirement child (D13).

## Risks and Open Questions

Every item carries a default so no human decision is required.

1. Sidecar request and result field names are not yet fixed (the sidecar potential is a draft and the spec is concurrent). Default: this child's spec names the fields as in G1 to G6 and states them as consumed contract; the plan's first task re-reads the sidecar spec and schema files and reconciles names before coding. If a field is renamed, only `convertTypes.ts`, `convertParams.ts`, and `convertErrors.ts` change.
2. The shell's renderer API client signature is not fixed. Default: the view depends only on the narrow `convertApi.ts` interface; a small adapter file maps the shell client to it, and the adapter is the only file edited if the shell differs.
3. Overwrite flow depends on G4 (`overwrite` param and `data.reason`). Default: implement G4 as stated; if the sidecar spec chooses to overwrite silently or to fail with a plain `io_error`, the view treats any `io_error` on a response (not a notification) mentioning `output_exists` as the confirm flow, and otherwise shows a banner. The confirmation is documented as intentionally delegated to the dialog when the path came from the save dialog.
4. QIF parse failure writes an empty output in the Tk tab and the pipeline (the loader converts exceptions to `ParseStats` errors). Default: the view faithfully reports whatever the sidecar returns: warnings from `stats.errors` on success, or `-32004` on failure; the parity table records that the file may be empty and flags it as an existing behavior, with a follow-up potential item suggested for the sidecar owner. This child does not change the loader.
5. Unparseable date bounds are silently ignored and records without a parseable date are dropped when a bound is set. Default: keep parity (the pipeline does this), show the existing format hint under the date fields, and record the quirk in the parity table. No new client-side date validation is added.
6. An invalid regex in `regex` mode fails at the `filter_payees` step as `PipelineStepError`. Default: shown through the `task.finished` failed path with `data.step` when available; the parity table records that Tk showed the same text through its generic error dialog.
7. Cancellation during the final `write` step yields `succeeded`. Default: the view shows success whenever `task.finished` says `succeeded`, even after a cancel request, and the cancel button label is `Cancel` with no guarantee wording.
8. Output path derivation in the renderer cannot use Node `path` (D6 and D7). Default: pure string logic over the last separator, covered by table-driven tests, matching `Path.with_suffix` for the cases listed above. A path ending in a separator or a leading-dot filename without another dot (for example `.qif`) appends the extension, as `with_suffix` does for an empty suffix.
9. Ordering of notifications versus the `convert.run` response. Default: subscribe before invoking and buffer in the `starting` state (see `## Progress and Cancellation Semantics`).
10. Option lists drifting from the sidecar enums. Default: a contract test compares the renderer constants with the schema enums, so drift fails CI.
11. `DataSession` cache reuse in the Tk tab is lost. Default: documented as an intentional difference; output is identical and only parse time changes.
12. The Tk `Quit` button is not reproduced in the view. Default: documented as a shell concern (window close), not a view control.
13. Coverage per file: React view files with many branches can fall below 75% branch coverage. Default: keep branching logic in the pure modules and keep `ConvertView.tsx` declarative, with tests that exercise each rendered state.

## Automation Feasibility

No step requires human interaction. Research, specification, planning, implementation, component and contract tests (jsdom, fake API client, no display), the TypeScript toolchain, and CI execute autonomously. Real file dialogs and the live sidecar are exercised only through fakes (D10). The upstream dependencies (sidecar spec and schemas, shell API client) are read from the repository when the child is prepared; the defaults in `## Risks and Open Questions` resolve each ambiguity without a decision from the owner.

## Pre-Mortem

- Review checklists: a reviewer could find an untested Tk behavior (for example the extension derivation rule or the silent decline of the overwrite prompt) or a missing parity-table row. Mitigation: the plan builds the parity table from `## Tk Convert Tab Inventory` row by row and requires a test or a documented difference for each row; the preflight compares the table against `convert_tab.py` symbols.
- Coverage: new `.ts` and `.tsx` files under `desktop/renderer/convert/` must reach 85% line and 75% branch each, and the view file's JSX branches are the likely shortfall. Mitigation: pure modules hold the branching, `ConvertView.tsx` stays declarative, and the plan reads the per-file Jest coverage output for each touched file before the final gate; no file is excluded from measurement.
- Mirror parity: no `.claude`, `.agents`, `.codex`, or bundled customization file is changed by this child. If the plan edits `CLAUDE.md` or the contract folder, the plan names the matching mirror tests. Otherwise not applicable beyond confirming no mirrored file is touched.
- File size: each proposed file is far below 500 logical lines; `ConvertView.tsx` is the largest and is split into subcomponents (form, progress, log) if it approaches 500. Test files are split per module as listed.
- Test isolation: the reducer and helper tests are pure; the view tests use a fake API with a manual emitter and no timers, no temporary files, no network, and no shared module state; each test builds its own fake. The no-restricted-syntax determinism ban of `typescript.md` forbids `setTimeout` and `Date.now` in the tests and in the view; progress and status come only from the injected interface.
- CI-only behavior: the TypeScript job runs on `windows-latest` and the Python jobs are unchanged; path-derivation tests must cover both separators without depending on the host OS and must not read the filesystem. Jest per-file thresholds and `dependency-cruiser` boundaries run only in CI if the local toolchain lacks them, so the plan runs the toolchain scripts of the toolchain child locally in the stated order and records the results.
- Evidence: the plan must record fail-before and pass-after runs only for behavior changes; this child adds new files only, so the evidence is the per-file Jest coverage report, the boundary check, and the contract test run, written to the canonical feature evidence folders with `Timestamp`, `Command`, `EXIT_CODE`, and `Output Summary`. The research filename stamp was supplied by the orchestrator because the researcher cannot read the clock.
