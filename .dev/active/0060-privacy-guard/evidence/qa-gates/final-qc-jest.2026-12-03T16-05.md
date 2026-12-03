# final-qc-jest

Timestamp: 2026-12-03T16-05
Command: sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest --coverage; issue-60-coverage.py --save final-jest
EXIT_CODE: 0
Output Summary: Pass type: full
Tier: CURRENT
Restart reason: none (first pass)
Trigger files: none
Duration seconds: 4
Result: 57 suites, 590 tests passed, 0 failed (Phase 0: 57 suites, 590 tests). Coverage 100% statements, branches, functions, lines for All files and for rowFormat.ts; every configured per-file threshold met (exit 0).

## Output (fts-jest, last 40 lines, sanitized)

```text
  sidecar-status-store.ts    |     100 |      100 |     100 |     100 |                   
 renderer/components         |     100 |      100 |     100 |     100 |                   
  sidecar-status-banner.tsx  |     100 |      100 |     100 |     100 |                   
 renderer/convert            |     100 |      100 |     100 |     100 |                   
  ConvertForm.tsx            |     100 |      100 |     100 |     100 |                   
  ConvertView.tsx            |     100 |      100 |     100 |     100 |                   
  ConvertViewHost.tsx        |     100 |      100 |     100 |     100 |                   
  LogPane.tsx                |     100 |      100 |     100 |     100 |                   
  ProgressPanel.tsx          |     100 |      100 |     100 |     100 |                   
  convertApiAdapter.ts       |     100 |      100 |     100 |     100 |                   
  convertErrors.ts           |     100 |      100 |     100 |     100 |                   
  convertParams.ts           |     100 |      100 |     100 |     100 |                   
  convertState.ts            |     100 |      100 |     100 |     100 |                   
  convertTypes.ts            |     100 |      100 |     100 |     100 |                   
 renderer/merge              |     100 |      100 |     100 |     100 |                   
  CategoryMatchView.tsx      |     100 |      100 |     100 |     100 |                   
  IndexedRowTable.tsx        |     100 |      100 |     100 |     100 |                   
  MergeView.tsx              |     100 |      100 |     100 |     100 |                   
  TaskStatusBar.tsx          |     100 |      100 |     100 |     100 |                   
  TransactionMatchView.tsx   |     100 |      100 |     100 |     100 |                   
  categoryMatchReducer.ts    |     100 |      100 |     100 |     100 |                   
  errorMessages.ts           |     100 |      100 |     100 |     100 |                   
  mergeApi.ts                |     100 |      100 |     100 |     100 |                   
  rowFormat.ts               |     100 |      100 |     100 |     100 |                   
  transactionMatchReducer.ts |     100 |      100 |     100 |     100 |                   
  useSidecarTask.ts          |     100 |      100 |     100 |     100 |                   
 shared                      |     100 |      100 |     100 |     100 |                   
  clock.ts                   |     100 |      100 |     100 |     100 |                   
 shared/ipc                  |     100 |      100 |     100 |     100 |                   
  channels.ts                |     100 |      100 |     100 |     100 |                   
 shared/protocol             |     100 |      100 |     100 |     100 |                   
  json-rpc.ts                |     100 |      100 |     100 |     100 |                   
  v1-methods.ts              |     100 |      100 |     100 |     100 |                   
-----------------------------|---------|----------|---------|---------|-------------------

Test Suites: 57 passed, 57 total
Tests:       590 passed, 590 total
Snapshots:   0 total
Time:        2.835 s
Ran all test suites.
```

saved 47 files as final-jest (ts)
PASS total line 100.00% (min 85%)
PASS total branch 100.00% (min 75%)
