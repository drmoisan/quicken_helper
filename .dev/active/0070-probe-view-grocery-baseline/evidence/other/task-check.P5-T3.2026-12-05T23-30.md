# Task Check P5-T3

Timestamp: 2026-12-05T23-30
Task: [P5-T3] the grocery report host, view, transaction rows, and override status panel under `desktop/renderer/grocery/`

## Changed files

- New production files: `desktop/renderer/grocery/GroceryReportHost.tsx` (24 lines), `GroceryReportView.tsx` (236), `GroceryTransactionRows.tsx` (136), `OverrideStatusPanel.tsx` (52).
- New test files under `tests/desktop/renderer/grocery/`: `GroceryReportHost.test.tsx` (68), `GroceryReportView.test.tsx` (440), `GroceryTransactionRows.test.tsx` (133), `OverrideStatusPanel.test.tsx` (70), and the fake port `fakeGroceryApi.ts` (81).

## Selection and rule

Rule: the mirrored tests of each changed production file, plus the test files that import a changed module.

- Jest: `tests/desktop/renderer/grocery`.

## Commands

Command: `npm run format:check`
EXIT_CODE: 0

Command: `npm run lint`
EXIT_CODE: 0 (0 findings)

Command: `npm run typecheck`
EXIT_CODE: 0 (0 errors)

Command: `npm run lint:arch`
EXIT_CODE: 0 (no dependency violations; 88 modules, 255 dependencies)

Command: `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest tests/desktop/renderer/grocery`
EXIT_CODE: 0
Output Summary: 7 suites, 115 tests passed, 0 failed.

## Acceptance

All titles are in `GroceryReportView.test.tsx` unless a file is named.

- `grocery.analysis.run` once on open when the sidecar is ready: `invokes grocery.analysis.run once on open across a re-render` (two re-renders and a repeated `ready` status leave one call with params `{}`); `waits for a ready sidecar before it starts the analysis`.
- `grocery.report.get` immediately and after the task finishes: `requests grocery.report.get immediately and again after the task finishes` (one call on open, sent before the analysis request; two calls after the task end); `requests the report again after a busy answer when the task finishes`.
- Totals: `renders the four totals as the decimal strings received` (`21.82`, `15.28`, `2.45`, `4.09`, compared as text).
- Expandable rows: `expands a transaction row to its items with classification, source tag, baseline source, and flags`; `expands and collapses each row independently` (`GroceryTransactionRows.test.tsx`).
- Mismatch rows as errors: `renders a mismatch row as an error` (one element with role `alert` inside the mismatch row only).
- Correction control: `submits grocery.lists.correct from the item correction control` (params `description` and `classification`); `shows the error of a rejected correction and disables the control while analyzing`; `calls onCorrect with the other classification of the item` and `disables the correction controls when corrections are disabled` (`GroceryTransactionRows.test.tsx`).
- Override status panel: `shows override status from grocery.overrides.status`; `requests the override status again after a busy answer`; the four cases of `OverrideStatusPanel.test.tsx`.
- Analysis-off state: `shows that analysis is turned off when the finished status is disabled`.
- No export control: `offers no export control` (the button names are exactly the row toggle and the two correction controls; the region text has no match for `export`; no link, no role `status`, no role `tab`).
- Host: `renders nothing outside the desktop shell` and `renders the grocery report over the bridge with one status listener` (`GroceryReportHost.test.tsx`).

## Notes

- A lint finding of the first check run, `@typescript-eslint/no-invalid-void-type` in `GroceryTransactionRows.test.tsx`, was corrected before this run: the recording handler is now typed from the component property (`jest.MockedFunction` of `GroceryTransactionRowsProps["onCorrect"]`), with no suppression. The check was restarted from the format step after the edit.
- The view sends one request per counter value of the P5-T2 reducer, so a re-render sends nothing.
- The view renders no element with role `status` and no element with role `tab`, as P5-T4 requires for the unchanged App tests.
