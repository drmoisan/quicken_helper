# AC Verification (Issue #49)

Timestamp: 2026-12-03T11-29
Command: evaluation of spec.md `## Acceptance Criteria` (S-1 to S-13, in source order) and user-story.md acceptance criteria (U-1 to U-9, in source order) against the FEATURE evidence
EXIT_CODE: 0
Output Summary: All 22 S and U items are PASS on local evidence and are checked off in their source files. Pending CI: the CI run on the reviewed head (`CI Required Gate` on `windows-latest`), which spec `## Definition of Done` names. That item is not an S-n or U-n item and stays unchecked.

| ID | Criterion (abbreviated) | Status | Evidence |
|---|---|---|---|
| S-1 | Regression test: the second value-equal row sends index 1 | PASS | tests/desktop/renderer/merge/valueEqualRows.test.tsx; evidence/regression-testing/value-equal-rows.2026-12-03T11-09.md |
| S-2 | No `window.`, value lookup, or Electron/Node import under desktop/renderer/merge | PASS | mergeSourceScan.test.ts (4 tests); dependency-cruiser 0 violations (final-qc-typescript-static.2026-12-03T11-27.md) |
| S-3 | Load and auto-match component tests | PASS | TransactionMatchView.test.tsx: the load, load-skip, and auto-match tests (task-check.P2-T2.2026-12-03T11-08.md) |
| S-4 | List rendering, pair, unpair, reason | PASS | TransactionMatchView.test.tsx: the lists, pair, unpair, and why tests; rowFormat.test.ts sort tests |
| S-5 | Category view: tab enablement, run, lists, pair, unpair | PASS | CategoryMatchView.test.tsx, MergeView.test.tsx (task-check.P2-T4.2026-12-03T11-13.md) |
| S-6 | Save of the QIF and the normalized workbook; cancelled dialog sends nothing | PASS | `save sends the dialog path`, `save normalized workbook sends the dialog path with the default name`, both `cancelled save dialog sends no request` |
| S-7 | Progress, cancel, buffering, disabled actions | PASS | useSidecarTask.test.tsx, TaskStatusBar.test.tsx, the progress, cancel, and disabled tests of both views |
| S-8 | `describeError` covers every D4 code; each code exercised through a view | PASS | errorMessages.test.ts; TransactionMatchView.errors.test.tsx; CategoryMatchView.test.tsx |
| S-9 | Parity table maps every Tk control and behavior | PASS | evidence/qa-gates/self-review.2026-12-03T11-29.md, row FA-4 and the parity walk |
| S-10 | Every new or modified TS production file at or above 85% line and 75% branch, none excluded | PASS | coverage-per-file.2026-12-03T11-27.md (12 of 12 PASS at 100% and 100%) |
| S-11 | dependency-cruiser clean; TS toolchain passes in one clean pass | PASS | final-qc-typescript-static.2026-12-03T11-27.md; final-qc-jest.2026-12-03T11-27.md |
| S-12 | Tk files and tests/gui_viewers unchanged; Python suite passes | PASS | scope-check.2026-12-03T11-28.md (empty protected diffs); final-qc-pytest.2026-12-03T11-27.md (1465 passed; gui_viewers 172 = Phase 0) |
| S-13 | MergeView wired into ROOT through MergeApiProvider; root test with a fake client | PASS | desktop/renderer/app.tsx; `renders the Merge view with a fake client` (task-check.P2-T5.2026-12-03T11-15.md) |
| U-1 | Second value-equal row pairs by index | PASS | same as S-1 |
| U-2 | Load, auto-match, list, pair, unpair, reason through the transaction view | PASS | same as S-3 and S-4 |
| U-3 | Category run, list, pair, unpair, save; enabled once a pair exists | PASS | same as S-5 and S-6 |
| U-4 | QIF save writes all or matched only to the dialog path | PASS | `save sends the dialog path (only matched false/true)` |
| U-5 | Progress, cancel, disabled while running | PASS | same as S-7 |
| U-6 | Each D4 code produces an inline message | PASS | same as S-8 |
| U-7 | Parity table maps every Tk control | PASS | same as S-9 |
| U-8 | Coverage thresholds met per file | PASS | same as S-10 |
| U-9 | Tk interface and its tests unchanged and pass | PASS | same as S-12 |

## Pending CI

- The CI run of workflow `CI` on the committed head: `Workflow lint`, `quality-checks7 / Python 3.13 static`, `quality-checks7 / Code Quality & Tests (3.13)`, `CI full run`, and `CI Required Gate`. The spec `## Definition of Done` item "Behavior matches acceptance criteria under `jsdom` and in CI on `windows-latest`" depends on that run and stays unchecked.
- The other spec `## Definition of Done` items are not S-n or U-n items and are left unchanged for the orchestrator.
