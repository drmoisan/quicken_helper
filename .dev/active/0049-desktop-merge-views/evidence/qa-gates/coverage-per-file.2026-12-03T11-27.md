# Coverage Per File (Issue #49)

Timestamp: 2026-12-03T11-27
Command: node SCRATCH/issue-49-jest-coverage.cjs . --files; node SCRATCH/issue-49-jest-coverage.cjs . --compare phase0
EXIT_CODE: 0
Output Summary: All twelve files PASS against 85% line and 75% branch (S-10, U-8). The compare against the Phase 0 run printed no FAIL line. These results come from restart pass 2.

| File | Line % | Branch % | Result | Phase 0 line % | Phase 0 branch % |
|---|---|---|---|---|---|
| desktop/renderer/merge/mergeApi.ts | 100 | 100 | PASS | no pre-change run | no pre-change run |
| desktop/renderer/merge/useSidecarTask.ts | 100 | 100 | PASS | no pre-change run | no pre-change run |
| desktop/renderer/merge/errorMessages.ts | 100 | 100 | PASS | no pre-change run | no pre-change run |
| desktop/renderer/merge/rowFormat.ts | 100 | 100 | PASS | no pre-change run | no pre-change run |
| desktop/renderer/merge/transactionMatchReducer.ts | 100 | 100 | PASS | no pre-change run | no pre-change run |
| desktop/renderer/merge/categoryMatchReducer.ts | 100 | 100 | PASS | no pre-change run | no pre-change run |
| desktop/renderer/merge/IndexedRowTable.tsx | 100 | 100 | PASS | no pre-change run | no pre-change run |
| desktop/renderer/merge/TaskStatusBar.tsx | 100 | 100 | PASS | no pre-change run | no pre-change run |
| desktop/renderer/merge/TransactionMatchView.tsx | 100 | 100 | PASS | no pre-change run | no pre-change run |
| desktop/renderer/merge/CategoryMatchView.tsx | 100 | 100 | PASS | no pre-change run | no pre-change run |
| desktop/renderer/merge/MergeView.tsx | 100 | 100 | PASS | no pre-change run | no pre-change run |
| desktop/renderer/app.tsx (ROOT) | 100 | 100 | PASS | 100 | 100 |
| Repository total | 100 | 100 | PASS | 100 | 100 |
