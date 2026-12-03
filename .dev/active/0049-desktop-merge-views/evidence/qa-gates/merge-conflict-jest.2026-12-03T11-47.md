# Merge-Conflict Gate — Jest with Coverage (remediation cycle 1, [L-T4])

Timestamp: 2026-12-03T11-47
Command: sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest --coverage
EXIT_CODE: 0
Output Summary: 55 suites and 572 tests passed, 0 failed (pre-merge final QC of issue 49: 47 suites, 363 tests; the increase is the issue 48 Convert tests brought in by the merge). Repository totals are 100% line and 100% branch. All 46 per-file entries of `artifacts/typescript/coverage/coverage-summary.json` report 100% lines, statements, functions, and branches, so every file meets the 85% line and 75% branch thresholds and the `coverageThreshold` check of `jest.config.cjs` passed.
Pass type: full
Tier: CURRENT
Restart reason: none
Trigger files: none
Duration seconds: 4

## Per-file coverage of the in-scope production files

| File | Line % | Branch % | Result |
|---|---|---|---|
| desktop/renderer/app.tsx | 100 | 100 | PASS |
| desktop/renderer/convert/ConvertForm.tsx | 100 | 100 | PASS |
| desktop/renderer/convert/ConvertView.tsx | 100 | 100 | PASS |
| desktop/renderer/convert/ConvertViewHost.tsx | 100 | 100 | PASS |
| desktop/renderer/convert/LogPane.tsx | 100 | 100 | PASS |
| desktop/renderer/convert/ProgressPanel.tsx | 100 | 100 | PASS |
| desktop/renderer/convert/convertApiAdapter.ts | 100 | 100 | PASS |
| desktop/renderer/convert/convertErrors.ts | 100 | 100 | PASS |
| desktop/renderer/convert/convertParams.ts | 100 | 100 | PASS |
| desktop/renderer/convert/convertState.ts | 100 | 100 | PASS |
| desktop/renderer/convert/convertTypes.ts | 100 | 100 | PASS |
| desktop/renderer/merge/categoryMatchReducer.ts | 100 | 100 | PASS |
| desktop/renderer/merge/CategoryMatchView.tsx | 100 | 100 | PASS |
| desktop/renderer/merge/errorMessages.ts | 100 | 100 | PASS |
| desktop/renderer/merge/IndexedRowTable.tsx | 100 | 100 | PASS |
| desktop/renderer/merge/mergeApi.ts | 100 | 100 | PASS |
| desktop/renderer/merge/MergeView.tsx | 100 | 100 | PASS |
| desktop/renderer/merge/rowFormat.ts | 100 | 100 | PASS |
| desktop/renderer/merge/TaskStatusBar.tsx | 100 | 100 | PASS |
| desktop/renderer/merge/transactionMatchReducer.ts | 100 | 100 | PASS |
| desktop/renderer/merge/TransactionMatchView.tsx | 100 | 100 | PASS |
| desktop/renderer/merge/useSidecarTask.ts | 100 | 100 | PASS |

`desktop/renderer/convert/convertApi.ts` is type-only and has no coverage entry, as the `jest.config.cjs` comment states.

## Test adjustment in this cycle

`tests/desktop/renderer/app.test.tsx` (`App › renders the Merge view with a fake client`) now expects two bridge status listeners: the store shared by the banner and the Merge port, and the Convert adapter. See `evidence/other/task-check.L-T3.2026-12-03T11-45.md`.
