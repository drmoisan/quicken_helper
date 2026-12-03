# Final QC — Jest

Timestamp: 2026-12-03T07-57
Command: sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest --coverage ; node SCRATCH/issue-45-ts-coverage.cjs
EXIT_CODE: 0
Output Summary: Full launcher Jest run with coverage: 4 suites, 8 tests passed, 0 failed (exit 0). Per-file coverage from `artifacts/typescript/coverage/coverage-summary.json`: all four production TypeScript files at 100% line and 100% branch, each PASS against the `CLAUDE.md` thresholds (line 85%, branch 75%); totals lines 20/20 (100%), branches 4/4 (100%). Every production file found by a walk of `desktop/**/*.{ts,tsx}` (excluding `*.d.ts`) is present in the summary (4 of 4). The coverage script prints RESULT PASS.

- Task: [P3-T1]
- Pass type: full
- Tier: CURRENT
- Restart reason: none
- Trigger files: none
- Duration seconds: 2
- Baseline: no TypeScript pre-change run exists (`FEATURE/evidence/baseline/typescript-baseline.2026-12-03T07-31.md` lists zero tracked TypeScript files); each new file is judged against the thresholds.
- `coverageThreshold` glob `./desktop/**/*.{ts,tsx}` was enforced by Jest in the same run; Jest reported no threshold failure.

## Per-file coverage

| File | Lines covered/total | Line % | Branches covered/total | Branch % | Result |
|---|---|---|---|---|---|
| desktop/renderer/app.tsx | 2/2 | 100 | 0/0 | 100 | PASS |
| desktop/renderer/main.tsx | 2/2 | 100 | 0/0 | 100 | PASS |
| desktop/renderer/mount.tsx | 10/10 | 100 | 2/2 | 100 | PASS |
| desktop/shared/clock.ts | 6/6 | 100 | 2/2 | 100 | PASS |

Istanbul reports a file with no branches as 100% branch coverage.

## Jest text reporter

```text
File        | % Stmts | % Branch | % Funcs | % Lines | Uncovered Line #s
All files   |     100 |      100 |     100 |     100 |
 renderer   |     100 |      100 |     100 |     100 |
  app.tsx   |     100 |      100 |     100 |     100 |
  main.tsx  |     100 |      100 |     100 |     100 |
  mount.tsx |     100 |      100 |     100 |     100 |
 shared     |     100 |      100 |     100 |     100 |
  clock.ts  |     100 |      100 |     100 |     100 |
Test Suites: 4 passed, 4 total
Tests:       8 passed, 8 total
```
