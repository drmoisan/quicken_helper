# final-qc-jest

Timestamp: 2026-12-03T11-02
Command: sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest --coverage
EXIT_CODE: 0
Duration seconds: 5
Output Summary:
```text
 renderer/api               |     100 |      100 |     100 |     100 |                   
  quicken-helper-client.ts  |     100 |      100 |     100 |     100 |                   
  sidecar-status-store.ts   |     100 |      100 |     100 |     100 |                   
 renderer/components        |     100 |      100 |     100 |     100 |                   
  sidecar-status-banner.tsx |     100 |      100 |     100 |     100 |                   
 renderer/convert           |     100 |      100 |     100 |     100 |                   
  ConvertForm.tsx           |     100 |      100 |     100 |     100 |                   
  ConvertView.tsx           |     100 |      100 |     100 |     100 |                   
  ConvertViewHost.tsx       |     100 |      100 |     100 |     100 |                   
  LogPane.tsx               |     100 |      100 |     100 |     100 |                   
  ProgressPanel.tsx         |     100 |      100 |     100 |     100 |                   
  convertApiAdapter.ts      |     100 |      100 |     100 |     100 |                   
  convertErrors.ts          |     100 |      100 |     100 |     100 |                   
  convertParams.ts          |     100 |      100 |     100 |     100 |                   
  convertState.ts           |     100 |      100 |     100 |     100 |                   
  convertTypes.ts           |     100 |      100 |     100 |     100 |                   
 shared                     |     100 |      100 |     100 |     100 |                   
  clock.ts                  |     100 |      100 |     100 |     100 |                   
 shared/ipc                 |     100 |      100 |     100 |     100 |                   
  channels.ts               |     100 |      100 |     100 |     100 |                   
 shared/protocol            |     100 |      100 |     100 |     100 |                   
  json-rpc.ts               |     100 |      100 |     100 |     100 |                   
  v1-methods.ts             |     100 |      100 |     100 |     100 |                   
----------------------------|---------|----------|---------|---------|-------------------

Test Suites: 41 passed, 41 total
Tests:       413 passed, 413 total
Snapshots:   0 total
Time:        3.598 s
Ran all test suites.
```

Pass type: full
Tier: CURRENT
Restart reason: label text of the payee field aligned with the Tk text after the first full pass
Trigger files: desktop/renderer/convert/ConvertForm.tsx, tests/desktop/renderer/convert/ConvertView.test.tsx
Jest: 41 suites, 413 tests passed, 0 failed (baseline 33 suites, 204 tests). Repository totals 100% lines, 100% branches (baseline 100/100). Per-file figures in coverage-per-file.
