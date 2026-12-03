# desktop-merge-views — Spec

- **Issue:** #49
- **Parent (optional):** epic gui-modernization (issue #44), wave 2, complexity C3
- **Owner:** repository owner
- **Last Updated:** 2026-12-03T06-30
- **Status:** Draft
- **Version:** 1.0
- **Research:** `.dev/active/0049-desktop-merge-views/research/research.2026-12-03T06-10.md`
- **Epic:** `.dev/epics/gui-modernization/epic.md` (decisions D1-D13)

## Overview

The Tk Merge tab (`quicken_helper/gui_viewers/merge_tab.py`) recovers a selected transaction's position with a value comparison (`list.index` over transactions whose `__eq__` compares field values). Selecting the second of two value-equal transactions therefore acts on the first, and an unmatched row can carry the position of a paired transaction. `MatchSession` itself stores only indices, so the defect is confined to the view.

This feature delivers React Merge views under `desktop/renderer/merge/` for transaction matching and category matching. The views reach parity with the Tk Merge tab and its category pop-out, and every row is selected and addressed by the protocol `index` of epic decision D3. No view code locates a row by value. The feature supersedes `.dev/potential/2026-12-03-merge-tab-value-based-transaction-lookup.md`, which this feature does not edit or move.

## Upstream Dependencies and Execution Order

This feature consumes two upstream children of the epic that are being prepared concurrently and are not merged at the time of writing:

- desktop-python-sidecar: protocol transport and layout (D1, D5), contract location (D2: JSON Schema files under `contracts/sidecar-protocol/v1/`), protocol v1 surface (D3), error codes (D4), and pairing persistence (D9).
- desktop-electron-shell: TypeScript layout and dependency boundaries (D6), the preload object `window.quickenHelper` with `invoke(method, params)`, `onNotification(listener)`, and file dialog functions (D7), sidecar lifecycle and status (D8), and the renderer-side typed API client under `desktop/renderer/`.

The feature executes after both upstreams merge into `epic/gui-modernization-integration`. Every task assumes that the upstream files (`contracts/sidecar-protocol/v1/`, `desktop/shared/`, `desktop/preload/`, the renderer API client under `desktop/renderer/`, `package.json`, Jest and dependency-cruiser configuration) exist at that point. Phase 0 of the plan records the merged schema files and the shell bridge and client types under `evidence/baseline/` and reconciles `## Required Upstream Payload Fields` against them before the first view task.

## Behavior

### Transaction matching view

- Files: three read-only path fields (Input QIF, Excel workbook, Output QIF), each set by a Browse button that calls the bridge file dialog through the `MergeApi` port. Selecting an input QIF sets an empty Output QIF to `<stem>_updated.qif` beside the input (Tk parity).
- Options: an "Output only matched items" checkbox and a "Preview" checkbox.
- Load: runs `session.load_qif` then `session.load_excel` as sequential tasks. A failure of the first skips the second. The status line reports transaction counts, split-row count, and QIF parse statistics, and lists parse warnings.
- Auto-match: runs `match.transactions.run` with the sidecar default score, then requests `match.transactions.list`. The status line reports pair, unmatched QIF, and unmatched Excel counts.
- Lists: three accessible tables (Unmatched QIF, Matched pairs, Unmatched Excel) rendered from one `match.transactions.list` result. Unmatched rows are rows whose `index` is absent from `pairs[]`. Rows are sorted by the Tk order (date, amount, payee) with `index` as the final key. React keys are the `index`.
- Selection: single selection per table, held as indices (`selectedBankIndex`, `selectedExcelIndex`, `selectedPair: { bankIndex, excelIndex }`), never as row objects or labels.
- Pair: enabled when one unmatched QIF row and one unmatched Excel row are selected; sends `match.transactions.pair` with the stored indices, then refreshes the list.
- Unpair: enabled when a pair is selected; sends `match.transactions.unpair` with the stored bank index, then refreshes the list.
- Why not matched?: enabled when one unmatched QIF row is selected; requests the reason for the stored bank index and shows it in the status region.
- Details panel: when "Preview" is on, shows the fields of the selected row (QIF: date, amount, payee, category, memo; Excel: ID, date, amount, split count, first item, first category, rationale; pair: Excel then QIF).
- Save: opens the save dialog with the Output QIF path as default, then sends `session.save` with `target: "qif"`, the chosen path, `only_matched`, and `overwrite: true`. The status line reports the written path and transaction count.

### Category matching view

- Reached through a "Categories" tab of the `MergeView` container; the tab is enabled once the transaction list contains at least one pair.
- Run: sends `match.categories.run` with the sidecar default threshold, then `match.categories.list`. A summary line reports QIF category count, Excel category count, and pair count (the Tk count dialog parity).
- Lists: unmatched QIF categories, unmatched Excel categories, and category pairs, addressed by `index`.
- Pair and unpair: send `match.categories.pair` (`excel_index`, `qif_index`) and `match.categories.unpair` (`excel_index`) with stored indices, then refresh.
- Save: opens the save dialog with default `<stem>_normalized.xlsx`, then sends `session.save` with `target: "excel_categories"`.

### Task lifecycle, progress, and cancel

- `useSidecarTask` subscribes through `onNotification` before calling `invoke`, buffers notifications whose `task_id` is not yet known, and replays them once `invoke` returns `{ task_id }`.
- `task.progress` drives a progress bar (determinate when `fraction` is a number, indeterminate when null) and status text.
- `task.finished` resolves the task with `outcome` and `result` or `error`.
- A Cancel button sends `task.cancel` with the current `task_id`. Outcome `cancelled` or error -32006 shows the neutral status "Cancelled.".
- Every action control is disabled while a task runs and while the sidecar status is not `ready`.

### Error handling (D4)

A pure function `describeError(code, message)` returns `{ severity, text }`, shown in a `role="alert"` region:

| Code | Handling |
|---|---|
| -32700, -32600, -32601, -32603 | Error "Internal error (code N): message"; state unchanged. |
| -32602 invalid params | Error with the sidecar message; selection cleared and list re-requested. |
| -32001 protocol_version_mismatch | Fatal; all actions disabled with a message. |
| -32002 invalid_state | Error "No session loaded. Click 'Load' first." for transaction actions and save; "Run transaction matching first." for category actions. |
| -32003 io_error | Error with the sidecar message. |
| -32004 input_parse_error | Error with the sidecar message; load state reset. |
| -32005 task_not_found | Ignored on cancel; otherwise error. |
| -32006 task_cancelled | Neutral status "Cancelled.". |
| -32007 busy | Warning "Another operation is running."; state unchanged; no automatic retry. |
| Unknown code | Error with code and message. |

## Design Decisions

Each decision adopts the research recommendation unless stated otherwise; no defect was found in the recommendations.

| ID | Decision | Reason |
|---|---|---|
| MD1 | State is managed with `useReducer` and a pure reducer module per view (`transactionMatchReducer.ts`, `categoryMatchReducer.ts`). No state library. | State is local to each view; the reducers are testable without React; the epic requires every new dependency to be justified and none is. |
| MD2 | The views consume a narrow `MergeApi` port type supplied through a React context (`MergeApiProvider`, `useMergeApi`). The shell's renderer API client satisfies the port structurally and is wired once at the application root. | Keeps views free of `window` access, satisfies the D6 renderer boundary, and lets tests inject a recording fake. |
| MD3 | Views and hooks import nothing from `electron` or Node built-ins and do not read `window.quickenHelper`. | D6 and D7 boundary; dependency-cruiser enforces the imports and a source check enforces the `window` rule. |
| MD4 | Row identity is the protocol `index` only. Selection state stores indices; list keys are indices; requests send stored indices unchanged. View code contains no `indexOf`, `findIndex` by value, or deep-equality row lookup. | Removes the Tk value-lookup defect (D3). |
| MD5 | Sorting is a pure helper in `rowFormat.ts` that sorts copies in Tk order (date, amount, payee) with `index` as the final key. | Tk parity and a deterministic order for value-equal rows. |
| MD6 | Unmatched lists are derived from one `match.transactions.list` result as rows whose index is absent from `pairs[]`. | Avoids parallel lists that can disagree. |
| MD7 | Load runs `session.load_qif` then `session.load_excel` as sequential tasks; a failure of the first skips the second. | D4 -32007 allows one long-running task at a time. |
| MD8 | `useSidecarTask` buffers notifications received before the `{ task_id }` response and replays them. | D3 does not order the response before the first notification; buffering removes the race. |
| MD9 | Path fields are read-only and set only through bridge dialogs. File existence is checked by the sidecar (-32003). `session.save` is sent with `overwrite: true` after a save-dialog selection, because the native save dialog confirms overwrite. | The sandboxed renderer cannot test file existence (D7). |
| MD10 | Errors and information appear in an inline status region and a `role="alert"` region, not modal dialogs. | Testable in `jsdom`; no blocking dialog. |
| MD11 | Navigation is a `MergeView` container with a two-tab control held in local state. No router. | No dependency needed for two tabs. |
| MD12 | The Categories tab is enabled when the transaction list has at least one pair. | The category source is the QIF categories of matched transactions (Tk `compute_category_sets`). |
| MD13 | Lists are accessible tables with `aria-selected` rows. | Columns replace concatenated labels and are queryable in tests. |
| MD14 | List export is omitted; a follow-up is recorded in `evidence/other/` at final QA. | The sandboxed renderer has no file write path and D3 has no export method. |
| MD15 | `min_score` and the category `threshold` are not exposed; sidecar defaults apply (50 and 0.84). | Tk does not expose them. |
| MD16 | "Unmatch" acts on the selected pair only. | The Tk unmatched-list branches unpair rows that are already unpaired and are no-ops on the registry. |
| MD17 | The merge feature owns `useSidecarTask`; a shell task helper, if one exists, is not used. | Avoids a cross-feature dependency inside wave 2. |
| MD18 | If the shell's `onNotification` returns no unsubscribe function, `useSidecarTask` keeps one subscription for the view lifetime and filters by `task_id`. | Removes the dependency on that field. |
| MD19 | The application-root wiring is one edit to the shell's renderer root component under `desktop/renderer/`, identified from the merged shell in Phase 0. | The file name is fixed by the upstream shell. |
| MD20 | If the merged Jest configuration uses a per-file `coverageThreshold` map with no `global` key, each new production file receives its own entry in the same change. | D11 per-file thresholds; no production file is excluded. |

## Required Upstream Payload Fields

Each field below is a field on an existing D3 method or notification, or on the D7 bridge or shell API client; no new method name is proposed.

Reconciliation rule: Phase 0 compares this table with the merged schema files under `contracts/sidecar-protocol/v1/` and the merged bridge and client types. Where the merged sidecar or shell spec names a field differently, the upstream name wins and the views use it. Where it omits a field, the dependent control ships disabled or omitted with a documented follow-up recorded in `evidence/other/`. The explicit fallbacks are:

- `match.transactions.list` `explain_bank_index` / `result.reason` absent: the "Why not matched?" button ships disabled with a tooltip, and a follow-up is recorded against the sidecar.
- `session.save` `target: "excel_categories"` absent: the category workbook save control is omitted, and the omission is recorded as an intentional difference with a follow-up.
- `onNotification` unsubscribe return absent: MD18 applies.
- Any other omitted display field: the dependent column or details line is omitted and listed in the follow-up record.

| Method / notification | Field (direction) | Used for |
|---|---|---|
| `session.load_qif` | `path` (param) | Load |
| `session.load_qif` | `result.transaction_count`; `result.parse_stats.transactions_parsed`, `.lines_read`, `.transactions_skipped`, `.errors[]` | Load status text |
| `session.load_excel` | `path` (param) | Load |
| `session.load_excel` | `result.transaction_count` (groups), `result.row_count` (split rows) | Load status text |
| `match.transactions.run` | `min_score` (optional param, default 50) | Auto-match |
| `match.transactions.run` | `result.pair_count`, `result.unmatched_bank_count`, `result.unmatched_excel_count` | Status text |
| `match.transactions.list` | `bank[]`: `date` (ISO), `amount` (decimal string), `payee`, `memo`, `category` | Columns, details |
| `match.transactions.list` | `excel[]`: `id` (TxnID), `date`, `amount`, `memo`, `split_count`, `first_split.memo`, `first_split.category` | Columns, details |
| `match.transactions.list` | `pairs[]`: `bank_index`, `excel_index` | Pair list, unmatched derivation |
| `match.transactions.list` | `explain_bank_index` (optional param) and `result.reason` | "Why not matched?" |
| `match.transactions.pair` | `bank_index`, `excel_index` (params) | Manual pair |
| `match.transactions.unpair` | `bank_index` and/or `excel_index` (params; at least one) | Manual unpair |
| `match.categories.run` | `threshold` (optional param, default 0.84); sources are QIF categories of matched transactions and Excel categories of the loaded workbook | Category auto-match |
| `match.categories.run` | `result.pair_count`, `result.qif_count`, `result.excel_count` | Summary line |
| `match.categories.list` | `qif[]` and `excel[]`: `index`, `name`; `pairs[]`: `excel_index`, `qif_index` | Lists, pairing |
| `match.categories.pair` | `excel_index`, `qif_index` (params) | Manual pair |
| `match.categories.unpair` | `excel_index` (param) | Manual unpair |
| `session.save` | `target` (`"qif"` default, `"excel_categories"`), `path`, `only_matched`, `overwrite` (params) | Save QIF; save normalized workbook |
| `session.save` | `result.path`, `result.transaction_count` | Status text |
| `task.cancel` | `task_id` (param) | Cancel |
| `task.finished` | `error.code`, `error.message`, `error.data` (optional) | D4 handling |
| Bridge (D7) | `onNotification(listener)` returns an unsubscribe function | Effect cleanup |
| Bridge (D7) | `openFile({ title, filters })` returning `string` or `null`; `saveFile({ title, defaultPath, filters })` returning `string` or `null` | File pickers |
| Shell API client | sidecar status values `starting`, `ready`, `restarting`, `fatal` | Disable actions when not ready |

Fields already stated in D3 (`task_id` responses, `task.progress` `task_id`/`fraction`/`message`, `task.finished` `task_id`/`outcome`/`result`/`error`, `index` on every transaction and category) are consumed as stated and are not repeated above.

## Parity Table

Source inventory: research `## Tk Merge Inventory`. "Difference" records an intentional difference; an empty cell means equivalent behavior.

| Tk control or behavior | Source symbol | React view element | Difference |
|---|---|---|---|
| Input QIF entry + Browse | `_build_files_section`, `_m_browse_qif` | Transaction view: read-only Input QIF field + Browse (`openFile`, `*.qif` filter) | Read-only path set by dialog (MD9). |
| Default output `<stem>_updated.qif` | `_m_browse_qif` | `rowFormat.ts` default output path helper | |
| Excel entry + Browse | `_m_browse_xlsx` | Read-only Excel field + Browse (`*.xlsx` filter) | Read-only path set by dialog. |
| Output QIF entry + Browse | `_m_browse_out` | Read-only Output QIF field + Browse (`saveFile`, `.qif`) | Read-only path set by dialog. |
| Free-text path entry | `m_qif_in`, `m_xlsx`, `m_qif_out` | None | Removed; dialogs plus sidecar -32003 replace it (MD9). |
| "Output Only Matched Items" checkbox | `m_only_matched` | "Output only matched items" checkbox → `session.save` `only_matched` | |
| "Preview Window" checkbox and preview panes | `_m_toggle_previews`, `_m_update_preview` | "Preview" checkbox and one details panel for the selected row | One panel instead of three panes. |
| Load button | `_m_load` | Load button → `session.load_qif` then `session.load_excel` | Progress and Cancel shown; status inline. |
| Load path validation messages | `_m_load` | Load disabled until both paths are chosen; sidecar -32003 for missing files | Validation moves to sidecar. |
| Load info text with parse stats and warnings | `_m_load` | Status line with counts, parse statistics, and warnings | |
| Load failure clears session | `_m_load` | -32004 resets load state | Alert region instead of dialog. |
| Auto-Match button | `_m_auto_match` | Auto-match button → `match.transactions.run` | Progress and Cancel shown. |
| "No session loaded" message | `_m_auto_match` | -32002 text; button disabled before load | |
| Matched / unmatched counts | `_m_auto_match` | Status line from `match.transactions.run` result | |
| Unmatched QIF listbox | `lbx_unqif` | Unmatched QIF table (Date, Amount, Payee) | Table with columns instead of listbox (MD13). |
| Matched pairs listbox | `lbx_pairs` | Matched pairs table (QIF Date, Amount, Payee, Excel ID, Excel Date, Amount, Splits) | Table with columns. |
| Unmatched Excel listbox | `lbx_unx` | Unmatched Excel table (ID, Date, Amount, Splits) | Table with columns. |
| List ordering | `_m_refresh_lists` | `rowFormat.ts` sort with `index` as final key | `index` tiebreak added (MD5). |
| Position recovery by `list.index` | `_m_refresh_lists`, `_m_selected_unqif_index`, `_m_selected_unx_index` | Selection stores protocol `index` | Defect removed (MD4). |
| Per-list "Export…" | `_export_listbox` | None | Omitted; follow-up recorded (MD14). |
| "Match Selected →" | `_m_manual_match` | Pair button → `match.transactions.pair` | Disabled until both selections exist. |
| "Unmatch Selected" | `_m_manual_unmatch` | Unpair button → `match.transactions.unpair` | Selected pair only (MD16). |
| "Why not matched?" | `_m_why_not` | "Why not matched?" button → reason request | Disabled until an unmatched QIF row is selected; disabled with follow-up if the upstream field is absent. |
| "Apply Updates & Save" | `_m_apply_and_save` | Save button → `saveFile` then `session.save` (`target: "qif"`) | Native dialog confirms overwrite; no "Done" dialog. |
| "Confirm Overwrite" dialog | `_m_apply_and_save` | Native save dialog overwrite prompt; `overwrite: true` | Replaced (MD9). |
| Info text area | `txt_info`, `_m_info` | Status region | |
| Error dialogs | every handler | `role="alert"` region via `describeError` | Inline instead of modal (MD10). |
| Unbound `_m_normalize_payees` | `_m_normalize_payees` | None | Not carried over (no caller in Tk). |
| "Normalize Categories" button | `open_normalize_modal` | "Categories" tab of `MergeView` | Tab enabled once a pair exists (MD12). |
| Category pop-out session check ("Load data first.") | `open_normalize_modal` | Categories tab disabled; -32002 text | |
| Category sets from matched QIF and workbook | `compute_category_sets` | `match.categories.run` sources | |
| Category count dialog | `open_normalize_modal` | Category summary line | Inline instead of dialog. |
| None (no Tk consumer of `CategoryMatchSession`) | `CategoryMatchSession` | Category run, lists, pair, unpair, save normalized workbook | Category view additions required by the issue. |
| None (no progress in Tk) | none | `TaskStatusBar` progress bar and Cancel | Addition: progress and cancel. |

## Inputs / Outputs

- Inputs: user-selected QIF and Excel paths (through bridge dialogs); sidecar responses and notifications through the `MergeApi` port.
- Outputs: protocol requests through the port; the written QIF and normalized workbook are produced by the sidecar.
- Config keys and defaults: none added. Sidecar defaults apply for `min_score` and `threshold`.
- Versioning: protocol v1 (`1.0`) only.

## API / CLI Surface

`MergeApi` port (subset of the shell's renderer client):

```ts
interface MergeApi {
  invoke(method: string, params?: Record<string, unknown>): Promise<unknown>;
  onNotification(listener: (notification: SidecarNotification) => void): (() => void) | void;
  openFile(options: { title: string; filters: FileFilter[] }): Promise<string | null>;
  saveFile(options: { title: string; defaultPath?: string; filters: FileFilter[] }): Promise<string | null>;
  readonly status: SidecarStatus;
}
```

`SidecarNotification`, `FileFilter`, and `SidecarStatus` are imported from the merged `desktop/shared/` or shell types; names are reconciled in Phase 0.

## Data & State

- Transaction reducer state: paths, options, rows (`bank`, `excel`, `pairs`), selection indices, active task, status message, alert.
- Category reducer state: rows (`qif`, `excel`, `pairs`), selection indices, summary counts, active task, status, alert.
- Invariants: selection fields hold indices present in the current rows or `null`; a list refresh clears selections whose index no longer qualifies (for example a paired row in an unmatched selection).
- Persistence: none in the renderer. Pairings live in the sidecar session for the loaded files; persistence across reload is a non-goal (D9).

## Proposed File Inventory

Production (`desktop/renderer/merge/`):

| File | Content |
|---|---|
| `mergeApi.ts` | `MergeApi` port type, React context and provider, `useMergeApi` hook. |
| `useSidecarTask.ts` | Task lifecycle hook with notification buffering and cancel. |
| `errorMessages.ts` | `describeError` for D4 codes. |
| `rowFormat.ts` | Sorting with index tiebreak, column formatting, details text, default output paths. |
| `transactionMatchReducer.ts` | State, actions, and transitions for the transaction view. |
| `categoryMatchReducer.ts` | State, actions, and transitions for the category view. |
| `IndexedRowTable.tsx` | Selectable table keyed by `index`, single selection, accessible roles. |
| `TaskStatusBar.tsx` | Status text, progress bar, Cancel button, alert region. |
| `TransactionMatchView.tsx` | Files, actions, tables, details panel. |
| `CategoryMatchView.tsx` | Category run, lists, pairs, pair and unpair, save. |
| `MergeView.tsx` | Tab control between the views. |

Tests (`tests/desktop/renderer/merge/`): one `*.test.ts` or `*.test.tsx` per production file with the same base name, plus the shared fake `fakeMergeApi.ts` and the regression test `valueEqualRows.test.tsx`.

Modified upstream files: the shell's renderer root component (MD19) and, when MD20 applies, the Jest configuration's per-file threshold map.

## Non-Goals

- Persistence of pairings across a reload of the same files (D9).
- Export of list contents to files.
- Controls for the transaction score threshold or the category similarity threshold.
- Any Python change, any sidecar change, and any change to `contracts/sidecar-protocol/v1/`.
- Any edit to `quicken_helper/gui_viewers/merge_tab.py`, `convert_tab.py`, `app.py`, or `scaling.py`; the Tk interface and its tests stay unchanged and passing.
- Edits to `.dev/potential/2026-12-03-merge-tab-value-based-transaction-lookup.md`.
- Display-bound end-to-end tests (D10).
- New runtime or development dependencies.

## Constraints & Risks

- Upstream payload names may differ from this spec; the reconciliation rule in `## Required Upstream Payload Fields` governs, and Phase 0 records the merged schemas before view work.
- Notification ordering race between the `{ task_id }` response and the first notification; MD8 and a dedicated test cover it.
- Branch coverage of the hook and reducers; table-driven tests over every D4 code and both notification orderings.
- File size: the transaction view is split across `IndexedRowTable`, `TaskStatusBar`, the reducer, and `rowFormat` from the first task to stay under the 500-line guidance.
- CI runs on `windows-latest`; tests use opaque path strings and line-ending-neutral assertions.
- Security: views receive no Node or Electron object and do not read `window` (D7).

## Implementation Strategy

- Scope: the production files of `## Proposed File Inventory`, their tests, the shared fake, the regression test, the root wiring edit, and threshold entries when MD20 applies.
- Testing: Jest with `ts-jest`, `jsdom`, React Testing Library, and Jest fake timers. A per-test `FakeMergeApi` records every `invoke` call, returns scripted `{ task_id }` responses, and exposes `emit(notification)`, including emission before the `invoke` promise resolves. No temporary files, no real waits, no network.
- Dependencies: none added.
- Logging: none added in the renderer.
- Rollout: the views are reachable from the shell root once wired; the Tk interface remains the shipped interface until the packaging and Tk retirement child (D13).

## Acceptance Criteria

- [ ] A regression component test renders `TransactionMatchView` with a fake API client returning two unmatched bank rows with identical display fields at indices 0 and 1 and one Excel row; selecting the second bank row sends `bank_index: 1` in the `match.transactions.pair` request, in the `match.transactions.unpair` request after the pair is reported, and in the reason request.
- [ ] View and hook sources under `desktop/renderer/merge/` contain no `window.` reference, no `indexOf` or `findIndex` call over row objects, and no import from `electron` or a Node built-in, verified by a source-scan test and by dependency-cruiser.
- [ ] Component tests with the fake API client cover load (both tasks in order, status text with parse statistics, skip of Excel load after a QIF load failure) and auto-match (request sent, list refreshed, count text shown).
- [ ] Component tests cover list rendering (unmatched rows derived from `pairs[]`, Tk sort order with `index` tiebreak), manual pair, manual unpair of the selected pair, and the reason display.
- [ ] Component tests cover the category view: tab enablement after a pair exists, run with summary line, list rendering, pair, and unpair by index.
- [ ] Component tests cover save of the QIF (all items and matched only, with `overwrite: true` and the dialog-chosen path) and save of the normalized workbook, and cover a cancelled save dialog sending no request.
- [ ] Component and hook tests cover progress (determinate and indeterminate), cancel (`task.cancel` with the active `task_id` and the "Cancelled." status), notification buffering before the `{ task_id }` response, and disabled actions while a task runs or the sidecar status is not `ready`.
- [ ] Unit tests of `describeError` cover every D4 code and the unknown-code branch, and component tests exercise each handled D4 code path through a view at least once, including -32007 busy.
- [ ] `## Parity Table` of this spec maps every Tk Merge tab and category pop-out control and behavior of the research inventory to a view element, with each intentional difference recorded.
- [ ] Every new or modified TypeScript production file meets 85% line and 75% branch coverage per file as stated in `CLAUDE.md`, with no production file excluded from measurement.
- [ ] dependency-cruiser reports no boundary violation, and the TypeScript toolchain (format, lint, type check, dependency-cruiser, Jest) passes in one clean pass.
- [ ] `quicken_helper/gui_viewers/merge_tab.py`, `convert_tab.py`, `app.py`, `scaling.py`, and the tests under `tests/gui_viewers/` are unchanged on the branch, and the Python suite passes.
- [ ] `MergeView` is wired into the shell's renderer root component through `MergeApiProvider`, and a component test renders the root with a fake client and shows the Merge view.

## Definition of Done

- [ ] Acceptance criteria documented and mapped to tests
- [ ] Behavior matches acceptance criteria under `jsdom` and in CI on `windows-latest`
- [ ] Tests added for every new production file
- [ ] Edge cases and error handling covered by tests
- [ ] Follow-ups (list export, and any upstream-field fallback) recorded in `evidence/other/`
- [ ] Toolchain pass completed (format → lint → type check → dependency-cruiser → test)
