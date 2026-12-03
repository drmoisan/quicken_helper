# Research: desktop-merge-views (Issue #49)

- Epic: gui-modernization, wave 2, complexity C3
- Scope: React Merge views (transaction matching, category matching) under `desktop/renderer/` that replace the Tk Merge tab and its category pop-out.
- Sources read: `.dev/epics/gui-modernization/epic.md` (D1-D13); `.dev/active/0049-desktop-merge-views/issue.md`; `.dev/potential/2026-12-03-desktop-python-sidecar.md`, `-desktop-electron-shell.md`, `-desktop-frontend-toolchain.md` (all still under `.dev/potential/`, not promoted); `quicken_helper/gui_viewers/merge_tab.py`, `category_popout.py`, `helpers.py`; `quicken_helper/controllers/match_session.py`, `category_match_session.py`, `match_excel.py`; `quicken_helper/data_model/q_wrapper/q_transaction.py`, `data_model/excel/excel_transaction.py`; `.dev/active/0038-phase-12-cross-reference-registry/evidence/other/follow-ups.2026-12-03T02-34.md`; `.dev/potential/2026-12-03-merge-tab-value-based-transaction-lookup.md` (read only); `docs/README.md`; `.claude/rules/typescript.md`.
- Tree state: no `desktop/`, `package.json`, or Jest configuration exists on this branch; every renderer file proposed here lands on top of the toolchain (wave 0) and shell (wave 1) children.

## Tk Merge Inventory

No menus, keyboard shortcuts, or double-click bindings exist in either module. The only event bindings are `<<ListboxSelect>>` on the three listboxes (`MergeTab._bind_preview_events`). `docs/README.md` describes the Merge tab only as "Load QIF + Excel sources, auto-match and refine, then apply/save".

### Controls (`quicken_helper/gui_viewers/merge_tab.py`, class `MergeTab`)

| Control | Source symbol | Behavior |
|---|---|---|
| "Files" frame: "Input QIF:" entry + "Browse…" | `_build_files_section`, `_m_browse_qif` | Open dialog, filter `*.qif`; when "Output QIF" is blank it is set to `<stem>_updated.qif` beside the input. |
| "Excel (.xlsx):" entry + "Browse…" | `_build_files_section`, `_m_browse_xlsx` | Open dialog, filter `*.xlsx`. |
| "Output QIF:" entry + "Browse…" | `_build_files_section`, `_m_browse_out` | Save dialog, default extension `.qif`. |
| Paths are free-text entries | `m_qif_in`, `m_xlsx`, `m_qif_out` (`_init_state_vars`) | The user may type a path instead of browsing. |
| "Output Only Matched Items" checkbox | `_build_controls_section`, `m_only_matched` | Selects matched-only output at save. |
| "Preview Window" checkbox | `_build_controls_section`, `_m_toggle_previews`, `m_preview_var` | Shows or hides the three preview text panes. |
| "Load" button | `_build_actions_section`, `_m_load` | See behaviors. |
| "Auto-Match" button | `_m_auto_match` | See behaviors. |
| "Normalize Categories" button | `open_normalize_modal` | Opens the category flow. |
| "Apply Updates & Save" button | `_m_apply_and_save` | See behaviors. |
| "Unmatched QIF items" listbox + "Export…" | `_build_lists_section`, `_build_list_column`, `lbx_unqif` | Single selection; label `<ISO date> <amount> — <payee>`. |
| "Matched pairs" listbox + "Export…" | `lbx_pairs` | Label `<bank ISO date> <amount> — <payee>  ↔  Excel[<id>] <ISO date> <amount> \| <n> split(s)`. |
| "Unmatched Excel rows" listbox + "Export…" | `lbx_unx` | Label `Excel[<id>] <ISO date> <amount> \| <n> split(s)`. |
| Preview panes (hidden by default) | `prev_unqif`, `prev_pairs`, `prev_unx`, `_m_update_preview` | QIF preview via `helpers.fmt_txn` (date, amount, payee, category, memo); Excel preview via `helpers.fmt_excel_row` (TxnID, Date, Total Amount, Split Count, First Item, First Category, First Rationale); pair preview shows `[Excel]` then `[QIF]`. |
| "Match Selected →" button | `_build_footer_section`, `_m_manual_match` | See behaviors. |
| "Unmatch Selected" button | `_m_manual_unmatch` | See behaviors. |
| "Why not matched?" button | `_m_why_not` | See behaviors. |
| "Info" text area | `_build_info_section`, `txt_info`, `_m_info` | Status messages replace the whole text. |
| Unbound handler | `_m_normalize_payees` | No button calls it; it duplicates the category flow. Not carried over. |

### Behaviors

| Behavior | Source symbol | Detail |
|---|---|---|
| Load | `_m_load`, `_load_qif_transactions`, `_load_excel_transactions` | Validates that both paths exist ("Please choose a valid input QIF." / "Please choose a valid Excel (.xlsx)."); loads QIF (with `ParseStats`) and Excel groups (`map_group_to_excel_txn`); builds a new `MatchSession` without matching; info text: "Loaded N QIF transactions and M Excel groups (as transactions) (R split rows). Ready to auto-match…" plus QIF parse stats (parsed, lines, skipped) and warning lines from `ParseStats.errors`. Any exception clears the session and shows an error dialog. |
| Auto-match | `_m_auto_match`, `MatchSession.auto_match` | Requires a session ("No session loaded. Click 'Load' first."); runs greedy matching (discards manual pairs on success); info: "Matched pairs: P \| Unmatched QIF: U \| Unmatched Excel: V". |
| List refresh and ordering | `_m_refresh_lists` | Pairs sorted by (bank ISO date, Excel ISO date, bank amount string); unmatched QIF by (date, amount, payee); unmatched Excel by (date, amount, payee). Position recovery uses `list.index` (defect, next section). |
| Manual pair | `_m_manual_match`, `MatchSession.manual_match` | Requires one unmatched QIF and one unmatched Excel selection ("Select one QIF item and one Excel item to match."); the registry evicts any existing pair on either side; info "Matched.". |
| Manual unpair | `_m_manual_unmatch`, `MatchSession.manual_unmatch` | Precedence: selected pair (by bank index) → selected unmatched QIF → selected unmatched Excel → info dialog "Nothing selected to unmatch."; info "Unmatched selected pair." / "Unmatched QIF item." / "Unmatched Excel item.". The two unmatched-list branches unpair rows that are already unpaired, so they are no-ops on the registry. |
| Match reason | `_m_why_not`, `MatchSession.nonmatch_reason` | Requires an unmatched QIF selection ("Pick one unmatched QIF item to explain."); writes the reason text (best candidate index, score, date delta, payee similarity, reasons, or "No equal-amount candidates for $X.") to the info area. |
| Save | `_m_apply_and_save`, `match_excel.apply_excel_splits`, `match_excel.build_matched_only_txns`, `io_service.write_qif` | Requires a session; confirms overwrite of an existing file ("Confirm Overwrite"); copies Excel splits onto matched bank transactions (`clear_top_category=True`); writes all bank transactions or matched only; info "Updates applied. Wrote updated QIF:" and a "Done" dialog. |
| Export list | `_export_listbox` | Writes the visible label strings of one list to a `.txt`/`.csv` file; "No items to export from '<slug>'." when empty. |
| Error reporting | every handler | `mb.showerror("Error", str(e))` modal; `_m_refresh_lists` swallows and logs exceptions per list. |

### Category pop-out (`quicken_helper/gui_viewers/category_popout.py`)

| Behavior | Source symbol | Detail |
|---|---|---|
| Entry | `MergeTab.open_normalize_modal` → `open_normalize_modal(..., show_ui=False)` | Requires a session ("Load data first."). |
| Category sets | `compute_category_sets` | QIF categories of matched transactions only (`build_matched_only_txns` → `extract_qif_categories`); Excel categories from the workbook column "Canonical MECE Category" (`extract_excel_categories`, re-reads the file). |
| Output | `open_normalize_modal` | One info dialog: "Found categories: • QIF (matched): N • Excel: M". No window, list, pairing, or save is shown. |

`CategoryMatchSession` (fuzzy `auto_match` threshold 0.84, `manual_match` returning `(bool, message)`, `manual_unmatch`, `unmatched`, `apply_to_excel` writing `<stem>_normalized.xlsx`) has no production consumer (issue #38 follow-up 4). The React category view therefore goes beyond Tk parity: the parity table maps the count dialog to the view's summary line and records list, pair, unpair, run, and save as intentional additions required by the issue's Proposed Behavior.

## Value-Based Lookup Defect

Mechanism (verified by reading):

- `QTransaction.__eq__` compares account, type, date, payee, amount, memo, category, tag, and sorted splits; `ExcelTransaction` inherits it (and defines a matching `__hash__`). Two transactions with those fields equal compare equal.
- `MergeTab._m_refresh_lists` maps each displayed row back to a position with `s.bank_txns.index(b)` and `s.excel_txns.index(e)`. `list.index` returns the first equal element, so both value-equal rows store position 0 in `_unqif_sorted`, `_unx_sorted`, and `_pairs_sorted`.
- `_m_selected_unqif_index` and `_m_selected_unx_index` return that stored position, so `_m_manual_match`, `_m_manual_unmatch`, and `_m_why_not` act on the first transaction when the second row is selected. When position 0 is paired and position 1 is unmatched, the unmatched row carries position 0, so the action targets the paired transaction.
- The fallback branch in `_m_manual_unmatch` (`s.bank_txns.index(b)`) repeats the same lookup.
- `MatchSession` itself stores only indices (`CrossReferenceRegistry[int, int]`) and exposes `pair_indices` and `pairing_snapshot` (issue #38), so the defect is confined to the view.

Required behavior of the React views:

- Every row object carries the protocol `index` from the sidecar payload (D3). Selection state holds indices (`selectedBankIndex`, `selectedExcelIndex`, `selectedPair: {bankIndex, excelIndex}`), never row objects or labels.
- React list keys are the `index`, so value-equal rows are distinct elements.
- Pair, unpair, and reason requests send the stored index unchanged; no lookup, `indexOf`, `findIndex` by value, or deep-equality comparison exists in view code.
- Client-side sorting (pure helper) sorts copies of row objects and appends `index` as the final sort key, so value-equal rows have a deterministic order and each keeps its own index.
- Regression test: a fake client returns two unmatched bank rows with identical display fields at indices 0 and 1 and one Excel row; selecting the second bank row and the Excel row and pressing Pair sends `{bank_index: 1, excel_index: 0}`; after the fake reports the pair, selecting it and pressing Unpair sends `bank_index: 1`. The same shape is applied to the reason request.

## Required Sidecar Payload Fields

The sidecar potential lists no payload field beyond the D3 narrative it references (`task_id`, `task.progress` `task_id`/`fraction`/`message`, `task.finished` `task_id`/`outcome`/`result`/`error`, zero-based `index` on every transaction and category, index-only selection requests) and states that `TxnID` is carried on mapped Excel transactions. "Listed" below means stated in D3 or the sidecar potential; every other field is NOT listed and becomes a "required upstream payload field on an existing D3 method" in the spec. No new method name is proposed.

| Method / notification | Field (direction) | Needed for | Listed |
|---|---|---|---|
| `session.load_qif` | `path` (param) | Load | not listed |
| `session.load_qif` | `{task_id}` (response) | Task lifecycle | listed |
| `session.load_qif` | `result.transaction_count`, `result.parse_stats.{transactions_parsed, lines_read, transactions_skipped, errors[]}` | Load info text | not listed |
| `session.load_excel` | `path` (param) | Load | not listed |
| `session.load_excel` | `result.transaction_count` (groups), `result.row_count` (split rows) | Load info text | not listed |
| `match.transactions.run` | `min_score` (optional param; default 50) | Auto-match | not listed |
| `match.transactions.run` | `result.pair_count`, `result.unmatched_bank_count`, `result.unmatched_excel_count` | Info text | not listed |
| `match.transactions.list` | `bank[]`: `index` | Selection | listed |
| `match.transactions.list` | `bank[]`: `date` (ISO), `amount` (decimal string), `payee`, `memo`, `category` | Columns, preview | not listed |
| `match.transactions.list` | `excel[]`: `index` | Selection | listed |
| `match.transactions.list` | `excel[]`: `id` (TxnID), `date`, `amount`, `memo` (rationale), `split_count`, `first_split.{memo, category}` | Columns, preview | `id` concept listed; field names not listed |
| `match.transactions.list` | `pairs[]`: `bank_index`, `excel_index` (shape of `MatchSession.pairing_snapshot`) | Pair list, unmatched derivation | not listed |
| `match.transactions.list` | `explain_bank_index` (optional param) → `result.reason` (string from `nonmatch_reason`) | "Why not matched?" | not listed |
| `match.transactions.pair` | `bank_index`, `excel_index` (params) | Manual pair | index rule listed; names not listed |
| `match.transactions.unpair` | `bank_index` and/or `excel_index` (params; at least one) | Manual unpair | index rule listed; names not listed |
| `match.categories.run` | `threshold` (optional param; default 0.84); category sources: QIF names of matched transactions and Excel names of the loaded workbook (Tk `compute_category_sets` parity) | Category auto-match | not listed |
| `match.categories.run` | `result.pair_count`, `result.qif_count`, `result.excel_count` | Summary line (Tk count dialog parity) | not listed |
| `match.categories.list` | `qif[]`/`excel[]`: `index`, `name`; `pairs[]`: `excel_index`, `qif_index` | Lists, pairing | `index` listed; others not listed |
| `match.categories.pair` | `excel_index`, `qif_index` (params) | Manual pair | index rule listed; names not listed |
| `match.categories.unpair` | `excel_index` (param) | Manual unpair | index rule listed; name not listed |
| `session.save` | `target` (`"qif"` default, `"excel_categories"`), `path`, `only_matched` (bool), `overwrite` (bool) | Save QIF; save normalized workbook | not listed |
| `session.save` | `result.path`, `result.transaction_count` | Info text | not listed |
| `task.cancel` | `task_id` (param) | Cancel | listed by implication (D3 lists `task.cancel`; param name not stated) |
| `task.progress` | `task_id`, `fraction` (0..1 or null), `message` | Progress bar | listed |
| `task.finished` | `task_id`, `outcome`, `result`, `error` | Completion | listed |
| `task.finished` | `error.{code, message, data?}` (JSON-RPC error object shape) | D4 handling | not listed |
| Bridge (shell potential) | `invoke(method, params)`, `onNotification(listener)` | All calls | listed (D7) |
| Bridge | `onNotification` returns an unsubscribe function | Effect cleanup | not listed |
| Bridge | file dialog functions: `openFile({title, filters})` → `string \| null`, `saveFile({title, defaultPath, filters})` → `string \| null` | File pickers | "file dialog functions" listed; names and shapes not listed |
| Renderer API client (shell potential) | sidecar status (`starting \| ready \| restarting \| fatal`) | Disable actions when not ready | concept listed; values not listed |

Notes:

- `MatchSession.pairing_snapshot` already emits `{bank_index, excel_index}`; reusing those names keeps the sidecar a thin mapping.
- `CategoryMatchSession` is keyed by name; the sidecar maps names to positions in its `qif_cats`/`excel_cats` lists. `extract_excel_categories` returns unique names, so the mapping is one-to-one.
- `match.transactions.list` returns the whole session; the renderer derives the unmatched lists as rows whose index is absent from `pairs[]`. This avoids three parallel lists that can disagree.

## Renderer Design Options

### State management

- Option A: `useReducer` with a pure reducer module per view. No dependency; the reducer is tested without React.
- Option B: a state library (Redux Toolkit, Zustand). Adds a dependency for two views with local state.
- Recommendation: A. The state is per view (paths, rows, selection, busy task, message), and the epic requires stating every new dependency; none is justified.

### API client injection seam

- Option A: views import the shell's API client module directly and tests mock the module with `jest.mock`.
- Option B: a narrow `MergeApi` port type (the subset of the shell client the views use) supplied through a React context provider; tests render with a hand-written fake.
- Recommendation: B. It keeps views free of `window` access, satisfies the dependency-cruiser rule (renderer imports renderer and shared only), and lets the regression test record exact request parameters. The shell's client satisfies the port structurally; one adapter line in the application root wires it.

### Task lifecycle

- A hook `useSidecarTask(api)` exposes `start(method, params)`, `cancel()`, and state `{taskId, fraction, message, status}`.
- Ordering: the hook subscribes through `onNotification` before calling `invoke`, buffers notifications whose `task_id` is not yet known, and replays the buffer once `invoke` returns `{task_id}`. D3 does not state that the `{task_id}` response line precedes the first `task.progress` line, so buffering removes the race.
- `task.finished` resolves the `start` promise with `{outcome, result | error}`; the subscription is removed on finish and on unmount.
- Cancel sends `task.cancel` with the current `task_id`; outcome `cancelled` (or error -32006) sets a neutral "Cancelled." status, not an error.
- Load runs `session.load_qif` then `session.load_excel` as two sequential tasks (one task at a time per D4 -32007); a failure of the first skips the second.
- Every action button is disabled while a task runs, which prevents most -32007 responses from this window.

### D4 error handling

A pure function `describeError(code, message)` returns `{severity, text}`; the view shows it in an `role="alert"` region instead of a modal dialog (intentional difference).

| Code | Handling |
|---|---|
| -32700, -32600, -32601, -32603 | Error: "Internal error (code N): message"; state unchanged. |
| -32602 invalid params | Error with sidecar message (for example an index out of range); selection cleared and list re-requested. |
| -32001 protocol_version_mismatch | Fatal: all actions disabled with a message; normally surfaced by the shell before the view loads. |
| -32002 invalid_state | Error mapped to Tk text: "No session loaded. Click 'Load' first." for match/save; "Run transaction matching first." for categories. |
| -32003 io_error | Error with sidecar message (path not found, write failure). |
| -32004 input_parse_error | Error with sidecar message; load state reset (Tk clears the session on load failure). |
| -32005 task_not_found | Ignored on cancel (task already finished); otherwise error. |
| -32006 task_cancelled | Neutral status "Cancelled.". |
| -32007 busy | Warning "Another operation is running."; state unchanged, no automatic retry. |
| Unknown code | Error with code and message. |

### File selection

- Option A: free-text inputs plus Browse buttons calling the bridge dialogs.
- Option B: Browse-only, read-only path fields.
- Recommendation: B, with the selected path shown read-only. The renderer cannot test file existence; Tk's existence check moves to the sidecar (-32003). Default output path `<stem>_updated.qif` is computed by a pure helper (Tk `_m_browse_qif` parity) and passed as `defaultPath` to the save dialog. The native save dialog confirms overwrite, so `session.save` is sent with `overwrite: true` after a dialog selection (replaces Tk "Confirm Overwrite"; intentional difference).

### Navigation between views

- Option A: a router dependency.
- Option B: a `MergeView` container with a two-item tab control ("Transactions", "Categories") held in local state.
- Recommendation: B; no dependency. The category tab is enabled once a transaction match has produced at least one pair, mirroring Tk's requirement that a session exists and the category source being matched transactions.

### Intentional differences (for the spec parity table)

- Error and info dialogs become an inline status region and an `role="alert"` region.
- Free-text path entries become read-only paths set by dialogs.
- "Export…" per list is omitted: the sandboxed renderer has no file write path and D3 has no export method. Recorded as a follow-up.
- "Unmatch Selected" acts on the selected pair only; the Tk unmatched-list branches are no-ops on the registry.
- Listboxes become tables with columns (Unmatched QIF: Date, Amount, Payee; Pairs: QIF Date, Amount, Payee, Excel ID, Excel Date, Amount, Splits; Unmatched Excel: ID, Date, Amount, Splits). The preview panes become one details panel for the selected row, shown when "Preview" is on.
- Category view adds list, run, pair, unpair, and save of a normalized workbook.
- Long operations show progress and a Cancel button (Tk had none).

## Test Strategy

- Environment: Jest with `ts-jest`, `testEnvironment: jsdom` for `*.test.tsx`, React Testing Library, `@testing-library/user-event` only if the toolchain child adds it (otherwise `fireEvent`). Jest fake timers (`jest.useFakeTimers()`) per `.claude/rules/typescript.md`; no real waits.
- Fake API client: a hand-written `FakeMergeApi` in `tests/desktop/renderer/merge/` that records every `invoke` call, returns scripted `{task_id}` responses, and exposes `emit(notification)` so tests drive `task.progress` and `task.finished` explicitly, including a notification emitted before the `invoke` promise resolves.
- Pure modules (reducers, `describeError`, row sorting and formatting, default output path) get table-driven unit tests covering every branch, including every D4 code and the unknown-code branch.
- Component tests cover: load (both tasks, parse-stat text, load failure), auto-match, list rendering, pair, unpair, reason, category run/list/pair/unpair, save QIF (all and matched-only), save normalized workbook, progress, cancel, busy, and each handled error code path at least once through the view.
- Regression test: the two value-equal rows case of `## Value-Based Lookup Defect` for pair, unpair, and reason.
- No view or hook imports `electron`, Node built-ins, or `window.quickenHelper`; the dependency-cruiser rule of D6 enforces the first two and code review confirms the third.
- Coverage: 85% line and 75% branch per new production file (`CLAUDE.md`). If the toolchain child's Jest configuration uses a per-file `coverageThreshold` map with no `global` key, each new file needs its own entry in the same change.
- Tk tests under `tests/gui_viewers/` are not touched; the Python suite runs unchanged in the final QA loop.

## Proposed File Inventory

Production (`desktop/renderer/merge/`):

| File | Content |
|---|---|
| `mergeApi.ts` | `MergeApi` port type, React context and provider, `useMergeApi` hook. |
| `useSidecarTask.ts` | Task lifecycle hook with notification buffering and cancel. |
| `errorMessages.ts` | `describeError` for D4 codes. |
| `rowFormat.ts` | Sorting with index tiebreak, column formatting, preview text, default output path. |
| `transactionMatchReducer.ts` | State, actions, and transitions for the transaction view. |
| `categoryMatchReducer.ts` | State, actions, and transitions for the category view. |
| `IndexedRowTable.tsx` | Selectable table keyed by `index`, single selection, accessible roles. |
| `TaskStatusBar.tsx` | Status text, progress bar, Cancel button, alert region. |
| `TransactionMatchView.tsx` | Files, actions, three tables, details panel. |
| `CategoryMatchView.tsx` | Category run, two lists, pairs, pair/unpair, save. |
| `MergeView.tsx` | Tab control between the two views. |

Tests mirror each file under `tests/desktop/renderer/merge/` as `*.test.ts` or `*.test.tsx`, plus the shared fake `tests/desktop/renderer/merge/fakeMergeApi.ts`. Wiring `MergeView` into the application root is one edit to the shell's renderer entry component; the spec names that file once the shell child merges.

Sizing: one task per production file with its test, plus tasks for the regression test, the coverage-threshold entries, the application-root wiring, and final QA, fits within roughly 16-18 tasks.

## Automation Feasibility

No step needs human interaction. Dialogs are reached through the bridge port and replaced by the fake in tests; no test needs a display (D10), a real sidecar, or Electron. All toolchain stages (Prettier, ESLint, `tsc`, dependency-cruiser, Jest with coverage) run headless in the TypeScript CI job on `windows-latest`.

## Open Questions and Recommended Defaults

| Question | Recommended default | Reason |
|---|---|---|
| Sidecar spec names payload fields differently from this research. | Adopt the sidecar spec's names; this research's names apply only where it is silent. | The sidecar is upstream (D3 lets it refine fields). |
| Sidecar spec omits `explain_bank_index`/`reason`. | Ship "Why not matched?" disabled and record a follow-up against the sidecar. | No new method may be invented; parity gap is documented. |
| Sidecar spec omits `session.save` `target: "excel_categories"`. | Omit the category save control; record an intentional difference and a follow-up. | Tk never wrote the normalized workbook. |
| Shell does not return an unsubscribe function from `onNotification`. | The hook keeps one subscription for the view lifetime and filters by `task_id`. | Removes the dependency on the field. |
| Shell exposes its own task helper. | Use the merge feature's `useSidecarTask`; the convert view may adopt it later. | Avoids a cross-feature dependency within wave 2. |
| Sort order: sidecar order or Tk order. | Tk order (date, amount, payee) with `index` as last key, applied in `rowFormat.ts`. | Parity and determinism. |
| Category tab enable condition. | Enabled when the transaction list has at least one pair. | Category source is matched transactions. |
| Tables or plain lists. | Accessible tables with `aria-selected` rows. | Columns replace concatenated labels and are queryable in tests. |
| Export of lists. | Omitted; follow-up recorded. | No file write path in the sandboxed renderer. |
| `min_score` and category `threshold` controls. | Not exposed; defaults 50 and 0.84. | Tk does not expose them. |

## Pre-Mortem

- Review checklists: a reviewer may flag a view that reads `window.quickenHelper` directly or compares rows by value; mitigation: the plan states the port-only rule and the regression test, and the self-review greps view sources for `window.`, `indexOf`, and `findIndex`.
- Coverage: hooks with notification races and the reducers' error branches can fall below 75% branch; mitigation: table-driven tests over every D4 code and buffered-notification ordering, and a per-file coverage read from the Jest JSON summary before final QA.
- Mirror parity: not applicable to harness mirrors, because no `.claude`, `.agents`, `.codex`, or bundle file changes; source-to-test mirroring is kept by placing each test at `tests/desktop/renderer/merge/<same name>.test.ts(x)`.
- File size: the transaction view can exceed 500 lines if tables, details, and actions are inline; mitigation: `IndexedRowTable`, `TaskStatusBar`, the reducer, and `rowFormat` are separate modules from the first task.
- Test isolation: a shared fake with module-level state can leak between tests under parallel Jest workers; mitigation: the fake is constructed per test, fake timers are restored in `afterEach`, and no test writes files.
- CI-only behavior: the TypeScript job runs on `windows-latest` while local runs may be Linux; mitigation: no path literals with drive letters or separators in tests (paths are opaque strings passed to the fake), and line-ending-neutral assertions on multi-line preview text.
- Evidence: the plan depends on upstream payload names that do not exist yet; mitigation: Phase 0 records the merged sidecar schema files under `contracts/sidecar-protocol/v1/` and the shell's bridge type in `evidence/baseline/`, and the spec's field table is reconciled against them before the first view task.

## Numeric Derivation Evidence

No numeric count, enumeration size, or population is proposed for a `spec.md` acceptance criterion. Error-code coverage is stated as "each D4 code" with the codes enumerated by name from epic decision D4.

## Rejected Alternatives (summary)

- State library (Redux Toolkit, Zustand): new dependency without need.
- Direct module import of the shell client with `jest.mock`: weaker seam, harder to assert exact parameters.
- Router dependency for two tabs: unnecessary.
- Free-text path entry: the renderer cannot validate paths; dialogs plus sidecar -32003 cover it.
