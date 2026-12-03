# desktop-convert-view — Spec

- **Issue:** #48
- **Parent (optional):** epic gui-modernization (issue #44, wave 2)
- **Owner:** repository owner
- **Last Updated:** 2026-12-03T06-30
- **Status:** Draft
- **Version:** 0.2

## Overview

The Tk Convert tab (`quicken_helper/gui_viewers/convert_tab.py`, class `ConvertTab`) is the only interface to the QIF and QFX conversion flow. This feature adds an equivalent React view under `desktop/renderer/convert/` for the desktop interface of epic gui-modernization (`.dev/epics/gui-modernization/epic.md`). The view reproduces the Tk form, validation, overwrite confirmation, and result reporting, and adds progress display and cancellation, which the synchronous Tk tab lacks.

Scope is the renderer view and its pure helper modules. The view reaches the sidecar only through a narrow injected interface (`convertApi.ts`) that an adapter maps onto the renderer API client of the shell child. The view never imports `electron`, Node modules, or `window.quickenHelper` directly. No Python file changes, and the Tk interface files stay untouched.

Execution order: this child executes after both upstream children (`desktop-python-sidecar`, `desktop-electron-shell`) have merged into `epic/gui-modernization-integration`. It assumes their files exist at execution time: the schema files under `contracts/sidecar-protocol/v1/`, the shared protocol types in `desktop/shared/`, the preload bridge, the renderer API client, and the renderer application entry. The first plan task re-reads those files and reconciles every field name in `## Required Upstream Payload Fields` before any code is written.

## Behavior

- The view renders the Tk form with the Tk defaults: input and output path fields with Browse buttons, output format (`CSV` or `QIF`), CSV profile, explode-splits flag, payee filter text, match mode, case-sensitive flag, combine mode, date from and date to with the Tk format hint, a Run button, and a log pane.
- Browse buttons call the bridge file dialogs through the injected interface. A cancelled dialog (`null`) leaves the field unchanged. Input Browse never derives the output path. Changing the output format derives the output extension by the rules of `ConvertTab._update_output_extension` (see `## Design Decisions`).
- Run validates the form with the exact Tk messages for an empty input or output path, builds the `convert.run` params, and invokes `convert.run`. The view subscribes to notifications before invoking, buffers early notifications, and shows a progress bar driven by `task.progress` (determinate when `fraction` is non-null, indeterminate otherwise) with the progress `message`.
- A Cancel button is shown while a task runs and sends `task.cancel`. The view then shows `Cancelling...` and resolves to the outcome reported by `task.finished`; a cancel that arrives during the final write step resolves to success.
- On success the view shows an inline status line (`CSV written:` or `Filtered QIF written:` followed by the output path) and fills the log from the result. On failure it shows an error banner and an `ERROR:` log line. On cancel it shows `Conversion cancelled.`.
- When the sidecar reports that the output exists, the view asks for overwrite confirmation and re-sends the request with `overwrite: true` on confirm. A decline returns to idle with no message.
- Run is disabled unless the sidecar status is `ready` and no task is active. The `starting` and `fatal` statuses show the messages in `## Error Code Mapping`.
- With output format `QIF`, the CSV profile and explode-splits controls are disabled.

## Upstream Contracts

The view consumes the contracts below as published. It owns none of them.

| Decision | Contract consumed | Source |
|---|---|---|
| D3 | `convert.run` (returns `{ "task_id": ... }` at once), `task.progress` (`task_id`, `fraction` 0..1 or null, `message`), `task.finished` (`task_id`, `outcome` of `succeeded`, `failed`, or `cancelled`, plus `result` or `error`), `task.cancel` | `desktop-python-sidecar` spec; `.dev/epics/gui-modernization/epic.md` |
| D4 | Error codes -32700, -32600, -32601, -32602, -32603 and -32001 through -32007 (`## Error Code Mapping`) | same |
| D2 | JSON Schema files under `contracts/sidecar-protocol/v1/` (`methods/`, `notifications/`, `errors.schema.json`, `examples/`) for the `convert.run` request and the notifications; protocol types hand-written in `desktop/shared/` | `desktop-python-sidecar` child |
| D6 | Layout: view under `desktop/renderer/`, tests under `tests/desktop/renderer/convert/`; `dependency-cruiser` rule that `renderer` imports only `renderer` and `shared` | `desktop-frontend-toolchain` and shell children |
| D7 | `window.quickenHelper` with `invoke(method, params)`, `onNotification(listener)`, and file dialog functions; renderer-side typed API client under `desktop/renderer/` that wraps the bridge and surfaces the sidecar status | `desktop-electron-shell` child |
| D10 | No display-bound end-to-end test; jsdom component tests with a fake API client and contract tests over shared schemas | epic |
| D8 | Sidecar status (`starting`, `ready`, `fatal`) as reported by the shell | shell child |

## Required Upstream Payload Fields

Each gap rides on an existing D3 method or D7 bridge function. No new method name is introduced. When the upstream children chose differently, the view uses the stated fallback, and only `convertTypes.ts`, `convertParams.ts`, `convertErrors.ts`, or `convertApiAdapter.ts` change.

| # | Required field or behavior | Rides on | Fallback when upstream differs |
|---|---|---|---|
| G1 | `convert.run` params use the `ConversionRequest` names in snake_case: `input_path`, `output_path`, `output_format` (`csv` or `qif`), `csv_profile`, `explode_splits`, `date_from`, `date_to`, `payee_queries` (array of strings), `payee_match_mode`, `payee_case_sensitive`, `payee_combine`; `encoding` is optional and omitted by the view | `convert.run` params | Rename in `convertParams.ts` and `convertTypes.ts` only. The contract test fails until the names match the schema. |
| G2 | Option lists come from the schema enums for `output_format`, `csv_profile`, `payee_match_mode`, `payee_combine` | `convert.run` params schema | Static constants in `convertTypes.ts`. If the handshake result later carries an additive `capabilities.convert` object, the view may read it; its absence means the constants apply. |
| G3 | Input validation answers `-32602` with `error.data.field` of `input_path` or `output_path` before a task is created | `convert.run` error response | Without `data.field`, the view shows the server message in the error banner. |
| G4 | `overwrite` boolean param (default false); an existing output without `overwrite` answers `-32003` with `error.data.reason` of `output_exists` | `convert.run` params and error response | An `io_error` response whose `data.reason` or `message` contains `output_exists` is treated as the confirm flow; any other `io_error` response shows the banner. If the sidecar overwrites silently, no confirmation appears. |
| G5 | Result fields `output_path`, `output_format`, `transactions_written`, `stats` (`lines_read`, `transactions_parsed`, `transactions_skipped`, `errors`) | `task.finished` `result` | A missing result field is omitted from the log; success still shows when `output_path` is absent, using the submitted output path. |
| G6 | Failure payload `error` with `code`, `message`, and optional `data.step` (`load`, `filter_date_range`, `filter_payees`, `write`) | `task.finished` `error` | Without `data.step`, the banner shows the message only. |
| G7 | Per-step `message` text in progress | `task.progress` `message` | The view shows `fraction` and any non-empty message and never depends on its text. |
| G8 | File dialogs accept a title, filters (`name`, `extensions`), and a default path or extension, and return a path or `null` | D7 bridge file dialog functions | `convertApiAdapter.ts` maps the shell signature; options the shell cannot honor are dropped and the filter order is kept. |
| G9 | `task.cancel` for a finished task answers `-32005` | `task.cancel` | The view ignores a `-32005` response and any rejected cancel when the task already finished. |
| G10 | Readable sidecar status with a subscription | D7 renderer API client | If the client exposes no status, `convertApiAdapter.ts` reports `ready`. |

## Inputs / Outputs

- Inputs: user form state; paths returned by the bridge dialogs; `task.progress`, `task.finished`, and status notifications from the injected interface.
- Outputs: `convert.run` and `task.cancel` requests through the injected interface; rendered form, progress, log, status line, and banner.
- Config keys and defaults: none. Form defaults equal the Tk defaults: format `csv`, profile `default`, explode off, match `contains`, case off, combine `any`, empty paths, dates, and payees.
- Versioning: protocol version `1.0` (D3). A protocol mismatch is a shell-reported fatal state, not a view error.

## API / CLI Surface

The injected interface declared in `convertApi.ts`:

- `invoke(method: "convert.run" | "task.cancel", params): Promise<result>`; a rejection carries `code`, `message`, and `data`.
- `onNotification(listener): unsubscribe`, delivering `task.progress` and `task.finished`.
- `selectInputFile(options): Promise<string | null>` and `selectOutputFile(options): Promise<string | null>`.
- `getStatus()` and `onStatusChange(listener): unsubscribe`, with values `starting`, `ready`, `fatal`.

`ConvertView` takes the interface as a prop. The adapter `convertApiAdapter.ts` maps the shell's renderer API client to this interface and is the only file that knows the shell client signature.

Example: with input `C:\data\in.qif`, empty output, format changed to `QIF`, the output becomes `C:\data\in.qif`. With format `CSV`, it becomes `C:\data\in.csv`.

## Data & State

State is local to the view and held by the reducer in `convertState.ts`; no store library and no persistence. Nothing is cached between runs; the log is rebuilt per run. Invariants: at most one active `task_id`; notifications for another `task_id` are ignored; the form text is stored untrimmed and trimmed only by `validateForm` and `buildConvertParams`. No migration applies.

## Parity Table

Parity is `same` when the view reproduces the Tk behavior, and `intentional difference` otherwise. Rows follow the Tk Convert tab inventory in the research record.

| Tk control or behavior | View behavior | Parity | Reason for difference |
|---|---|---|---|
| Input path field (`in_path`) | Text field, default empty, stripped at validation and use | same | |
| Input Browse (`_browse_in`) | `selectInputFile` with title `Select input file`; filters `QIF / QFX files` (`*.qif`, `*.qfx`, `*.ofx`), `QIF files`, `QFX/OFX files`, `All files`; field set only on a returned path; output not derived | same | |
| Output path field (`out_path`) | Text field, default empty, stripped at validation and use | same | |
| Output Browse (`_browse_out`) | `selectOutputFile` with title `Select output file`; QIF: default extension `.qif`, filters `QIF files`, `All files`; otherwise `.csv`, `CSV files`, `All files`; field set only on a returned path | same | |
| Output extension derivation (`_update_output_extension`) | `deriveOutputPath` runs on output format change only, with the Tk rules | same | |
| Emit radio (`emit_var`; `csv`, `data_model`) | `CSV` and `QIF` radio; `QIF` sends `output_format: "qif"` | same | |
| CSV Profile combobox | Options `default`, `quicken-windows`, `quicken-mac`; default `default` | intentional difference | Disabled when format is `QIF`, because the Tk tab leaves it enabled and ignores it; the produced output is unchanged. |
| Explode splits checkbox | Default off; label `Explode splits (CSV only)` | intentional difference | Disabled when format is `QIF`, for the same reason. Still effective only for CSV with profile `default`, as in Tk. |
| Payee filters text (`_parse_payee_filters`) | `parsePayeeFilters`: strip, empty gives none, commas to newlines, split, strip, drop empties | same | |
| Match mode combobox | `contains`, `exact`, `startswith`, `endswith`, `glob`, `regex`; default `contains` | same | |
| Case sensitive checkbox | Default off | same | |
| Combine combobox | `any`, `all`; default `any` | same | |
| Date from and Date to fields | Free text, stripped, passed as text; the format hint `(Formats: mm/dd'yy, mm/dd/yyyy, yyyy-mm-dd)` is shown; an unparseable bound is silently ignored and records without a parseable date are dropped when a bound is parsed (existing pipeline behavior) | same | |
| Run Conversion button | Starts the task; disabled while a task is active or the sidecar is not `ready` | intentional difference | The Tk run is synchronous and never disables the button; the view runs asynchronously and must prevent a second start. |
| Progress and cancel (none in Tk) | Progress bar from `task.progress`; Cancel button while running | intentional difference | Added because the sidecar reports progress and supports cancellation (D3); the Tk tab blocks the UI thread. |
| Quit button | Not in the view | intentional difference | Quit is a window concern owned by the shell. |
| Log pane (`logln`) | Rebuilt from state: progress messages, parse summary, warnings, filter count, writer line, `ERROR:` lines | intentional difference | The log is cleared at each submit, while the Tk log accumulates across runs. Lines come from the `task.finished` result, not from the pipeline steps. |
| Path validation (`validate_conversion_paths`) | Empty and whitespace checks in `validateForm` with the exact Tk messages; existence and directory checks by the sidecar (G3), mapped back to the identical Tk message | intentional difference | The renderer has no filesystem access (D6, D7); the user-facing text is identical. |
| Overwrite confirmation (`Confirm Overwrite`) | Sidecar answers `output_exists`; the view asks `The file already exists:` plus the path plus `Do you want to overwrite it?` and re-sends with `overwrite: true`; decline returns silently; a path chosen through the native save dialog is sent with `overwrite: true` because the dialog already confirmed | intentional difference | The renderer cannot test file existence; the save dialog confirmation replaces the second prompt for Browse-selected paths. |
| Input loading and encoding | `encoding` omitted; sidecar default `utf-8`; `.qfx` and `.ofx` use the QFX parser by suffix in the pipeline | same | |
| `DataSession` cache reuse | Not reproduced; the pipeline always parses the file | intentional difference | Output is identical; only parse time differs. |
| Parse statistics report | Summary line and warning lines in the log; warnings shown in the banner area as a list | intentional difference | The Tk warning modal (`Parse warnings`) becomes inline text, consistent with the no-modal success rule. |
| Filter order | Date range, then payees, in the pipeline | same | |
| Writer selection | By `output_format`, `csv_profile`, `explode_splits` in the sidecar; success text `CSV written:` or `Filtered QIF written:` plus path | intentional difference | Success appears as an inline status line instead of the modal `Done` dialog. |
| Error handling (single `try/except`) | `describeError` per `## Error Code Mapping`; an invalid regex surfaces as a failed task with `data.step` of `filter_payees` | same | Tk showed the same text through its generic error dialog; the view shows it in the banner. |
| Logging (module `log`) | Not user-visible; none added in the renderer | same | |
| Threading and progress | Asynchronous through the sidecar | intentional difference | See progress and cancel row. |
| QIF parse failure | Whatever the sidecar returns is shown (warnings on success or `-32004`); an empty output file remains possible | same | Existing loader behavior; not changed by this child. |

## Error Code Mapping

The view classifies by arrival point: a response to `convert.run` or `task.cancel`, the `error` of a failed `task.finished`, a cancelled outcome, or a transport or status failure.

| Code | Name | Arrives from | User-facing behavior |
|---|---|---|---|
| -32602 | invalid params | `convert.run` response | `data.field` of `input_path`: banner `Please select a valid input QIF file.`; `output_path`: banner `Please choose an output file.`; otherwise the server message. Form values preserved; no task starts. |
| -32007 | busy | `convert.run` response | `Another operation is running. Try again when it finishes.` Form preserved; Run stays available. |
| -32002 | invalid_state | `convert.run` response | Server message in the banner; generic failure. |
| -32003 | io_error | `convert.run` response, `data.reason` of `output_exists` | Overwrite confirmation `The file already exists: <path>. Do you want to overwrite it?`; confirm re-sends with `overwrite: true`; decline returns to idle with no message. Other `io_error`: server message in the banner. |
| -32003 | io_error | `task.finished` failed | Banner with the message and log line `ERROR: <message>`; form re-enabled. |
| -32004 | input_parse_error | `task.finished` failed | Banner with the message and a log line; form re-enabled. If parse problems arrive as `stats.errors` on success, they are listed as warnings. |
| -32006 | task_cancelled | `task.finished` outcome `cancelled`, or an error response | `Conversion cancelled.` with no error styling; form re-enabled. |
| -32005 | task_not_found | `task.cancel` response | Ignored; `task.finished` determines the state. |
| -32001 | protocol_version_mismatch | handshake (shell) | Not received by the view; the shell reports `fatal` and the view shows the fatal message. |
| -32700, -32600, -32601, -32603 | parse, request, method, internal | any response | `The conversion could not be started.` followed by the server message when present; the code is logged. |
| (none) | status `starting` | API client status | `Waiting for the conversion service...`; Run disabled. |
| (none) | status `fatal` | API client status | `The conversion service is not available. Restart the application.`; all controls disabled. |
| (none) | rejected `invoke` while `ready` | transport | Generic failure as for -32603. An active task whose sidecar ends is shown as failed with the fatal message. |

Unknown or unexpected codes use the generic failure presentation and never throw.

## Design Decisions

- **Module split.** Under `desktop/renderer/convert/`: `convertTypes.ts` (form model, option constants `OUTPUT_FORMATS`, `CSV_PROFILES`, `MATCH_MODES`, `COMBINE_MODES`, defaults, result and error shapes), `convertParams.ts` (`parsePayeeFilters`, `deriveOutputPath`, `validateForm`, `buildConvertParams`), `convertErrors.ts` (`describeError` returning banner text and an action of `none`, `confirm_overwrite`, `show_input_field_error`, or `show_output_field_error`), `convertState.ts` (reducer and actions), `convertApi.ts` (the narrow interface, types only), `convertApiAdapter.ts` (maps the shell's renderer API client to the interface), and `ConvertView.tsx` (declarative rendering and effect wiring). Reason: pure modules hold the branching so each file reaches the coverage thresholds without heavy component tests.
- **Reducer state machine.** States: `idle`, `starting`, `running` (`task_id`, `fraction`, `message`), `cancelling`, `confirming_overwrite`, `succeeded` (result), `failed` (error), `cancelled`. Transitions: `edit` (field change; applies `deriveOutputPath` when the format changes), `submit` (idle, succeeded, failed, or cancelled to `starting`; clears the log), `started` (`starting` to `running`, replaying buffered notifications), `progress`, `finished`, `cancel_requested` (`running` to `cancelling`), `overwrite_requested` (`starting` to `confirming_overwrite`), `overwrite_confirmed` (to `starting` with `overwrite: true`), `overwrite_declined` (to `idle`), `request_failed` (`starting` to `failed` or `idle` with a field error), `status_changed`. Reason: explicit states make each disabled control and message testable as a pure function.
- **Early-notification buffering.** The view subscribes before invoking `convert.run`. In `starting`, notifications are buffered; on `started` the reducer replays those whose `task_id` matches and drops the rest. Reason: a notification can reach the renderer before the response promise resolves.
- **Stale `task_id` rule.** A `task.progress` or `task.finished` whose `task_id` differs from the active one is ignored in `running` and `cancelling`. Reason: a late notification from an earlier task must not change the current run.
- **Cancel during write.** `succeeded` after `cancel_requested` resolves to `succeeded`, because the pipeline checks the token only before each step and not after the sink. The Cancel label stays `Cancel` with no guarantee wording.
- **Option constants pinned to schema enums.** Constants live in `convertTypes.ts`. A contract test compares them with the enums of the `convert.run` request schema, so drift fails CI. Reason: D2 pins hand-written types to schemas by tests.
- **Params contract test.** A test validates `buildConvertParams` output with `ajv` (already added by the shell child) against the `convert.run` request schema for every format and profile.
- **Output path derivation.** Pure string logic with no Node `path`. The last segment follows the last `/` or `\`. Desired extension is `.csv` for `csv`, otherwise `.qif`. Blank output with non-blank input: the input path with its extension replaced by the desired extension; an input without an extension gets the extension appended. Non-blank output: the extension is replaced when it is empty, `.csv`, or `.qif` (compared lowercase), and left alone otherwise. A last segment without another dot (for example `.qif`) or a trailing separator appends the extension, matching `Path.with_suffix` on an empty suffix. Dotted directory names are not treated as extensions.
- **Overwrite flag from dialog.** Form state records `outputFromDialog`, set when Browse returns a path and cleared when the output text is edited or derived. When set, `buildConvertParams` sends `overwrite: true`. Reason: the native save dialog already confirmed the overwrite.
- **Log construction.** The log is rebuilt from reducer state: non-empty progress messages, then on success `Parsed N transactions (lines=L, skipped=S).`, `Parse warnings:` with `- <error>` lines when present, `Transactions after filters: N`, and a writer line selected from the submitted format, profile, and explode flag. Failures add `ERROR: <message>`. The log is cleared at submit.
- **Mounting.** The view is mounted in the renderer application entry created by the upstream children by a single import and render that passes the adapter built from the shell's renderer API client. The first plan task identifies that file; the edit is limited to mounting and keeps the file thin. A mounting test renders the entry with a fake client.
- **No timers.** The view and its modules use no `setTimeout`, `Date.now`, or wall-clock reads; progress and status come only from the injected interface.

## Acceptance Criteria

- [ ] jsdom component tests with a fake API client cover file selection (including a cancelled dialog), option changes, start, progress, cancel, success, and each error code the view handles, including the overwrite confirm and decline paths and the `starting` and `fatal` statuses.
- [ ] The parity table in this spec is present and complete: every Tk Convert tab control and behavior in the research inventory has a row marked `same` or `intentional difference`, and every intentional difference states its reason.
- [ ] The empty-input guard reproduces the exact messages `Please select a valid input QIF file.` for an empty or whitespace-only input path and `Please choose an output file.` for an empty or whitespace-only output path, with the input checked before the output.
- [ ] A sidecar `-32602` rejection with `data.field` of `input_path` or `output_path` shows the same exact messages, and a missing or directory input path reported by the sidecar maps to `Please select a valid input QIF file.`.
- [ ] `deriveOutputPath` matches the Tk `_update_output_extension` rules in table-driven tests: blank output with and without input, replace for `.csv` and `.qif` in any letter case, append for no extension, no change for any other extension, `/` and `\` separators, and dotted directory names.
- [ ] `parsePayeeFilters` matches `ConvertTab._parse_payee_filters` for empty text, commas, newlines, mixed separators, and whitespace-only entries.
- [ ] With output format `QIF`, the CSV profile and explode-splits controls are disabled and the params still validate against the schema.
- [ ] The reducer tests cover every transition, including early-notification buffering, the stale `task_id` rule, and a cancel request followed by `succeeded` resolving to `succeeded`.
- [ ] `describeError` returns the user-facing strings in `## Error Code Mapping` as exact literals for every row of that table, and unknown codes use the generic failure presentation without throwing.
- [ ] The overwrite flow re-sends `convert.run` with `overwrite: true` after confirmation, returns to idle with no message on decline, and sends `overwrite: true` directly when the output path came from the save dialog.
- [ ] `convert.run` params built by the view validate against the sidecar `convert.run` request schema under `contracts/sidecar-protocol/v1/`, and the option constants equal the schema enums.
- [ ] The view and its modules import nothing from `electron` or Node, and the `dependency-cruiser` boundary check passes.
- [ ] `ConvertView` is mounted in the renderer application entry, and a test renders the entry with a fake client.
- [ ] Each new or modified TypeScript production file meets 85% line and 75% branch coverage, with no file excluded from measurement.
- [ ] Tests are deterministic: Jest fake timers wherever time is involved, no temporary files, no real waits, and no network.
- [ ] The Tk interface files `quicken_helper/gui_viewers/merge_tab.py`, `convert_tab.py`, `app.py`, and `scaling.py` are not edited, and the existing Python tests pass.

## Constraints & Risks

- Limits: the view renders a determinate or indeterminate bar; no latency target beyond that of the sidecar. Each production file stays under 500 logical lines; `ConvertView.tsx` is split into subcomponents (form, progress, log) if it approaches that size.
- Security and privacy: the renderer holds no Node or Electron object and no filesystem access; paths are strings passed through the bridge. The view logs no file contents.
- Risk 1, upstream field names unfixed: stated here as consumed contract; the first plan task reconciles them; only `convertTypes.ts`, `convertParams.ts`, and `convertErrors.ts` change on a rename.
- Risk 2, shell client signature unfixed: only `convertApiAdapter.ts` is edited if the shell differs.
- Risk 3, overwrite flow depends on G4: fallback in `## Required Upstream Payload Fields`.
- Risk 4, QIF parse failure yields an empty output in both Tk and the pipeline: reported as the sidecar returns it; a follow-up potential item for the sidecar owner is suggested, and the loader is not changed here.
- Risk 5, silent handling of unparseable dates: parity kept; the format hint is shown; no client-side date validation is added.
- Risk 6, branch coverage of JSX: branching stays in pure modules and `ConvertView.tsx` stays declarative, with tests that render each state.
- Risk 7, a Cancel during write ends as success: documented; no guarantee wording in the label.
- Operational: this child cannot start before both upstream children merge; if a referenced file is absent, execution stops and reports the gap instead of inventing it.

## Implementation Strategy

- Scope: new files only, plus a minimal edit to the renderer application entry to mount the view.
- Files to add under `desktop/renderer/convert/`: `convertTypes.ts`, `convertParams.ts`, `convertErrors.ts`, `convertState.ts`, `convertApi.ts`, `convertApiAdapter.ts`, `ConvertView.tsx` (plus subcomponent files if size requires).
- Tests under `tests/desktop/renderer/convert/` mirroring the modules: `convertParams.test.ts`, `convertErrors.test.ts`, `convertState.test.ts`, `convertApiAdapter.test.ts`, `convertContract.test.ts`, `ConvertView.test.tsx`.
- Dependency changes: none beyond those the toolchain and shell children add (`react`, React Testing Library, `jest`, `ajv`). A new dependency, if one proves necessary, is stated in the pull request body with its reason.
- Logging and telemetry: none added; failures are surfaced through the banner and the log pane.
- Rollout: the view ships with the integration branch; the Tk interface remains available until the packaging and retirement child. No feature flag.

## Definition of Done

- [ ] Acceptance criteria documented and mapped to tests or demos
- [ ] Behavior matches acceptance criteria in all documented environments
- [ ] Tests updated/added (unit/integration as applicable)
- [ ] Edge cases and error handling covered by tests
- [ ] Docs updated (README, .dev/active/... links)
- [ ] Telemetry/logging added or updated (if applicable)
- [ ] Toolchain pass completed (format → lint → type-check → test)
- [ ] Per-file coverage report, `dependency-cruiser` result, and contract test run recorded under the feature evidence folder
