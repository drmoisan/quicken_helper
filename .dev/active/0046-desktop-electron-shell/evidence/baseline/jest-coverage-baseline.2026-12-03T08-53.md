# Jest Coverage Baseline (P0-T3, Phase 0 baseline)

Timestamp: 2026-12-03T08-53
Command: sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest --coverage --coverageReporters=json-summary --coverageReporters=text; node SCRATCH/issue-46-coverage.mjs --save phase0
EXIT_CODE: 0
Output Summary:
- Pass type: full; Tier: CURRENT.
- Test Suites: 4 passed, 4 total. Tests: 8 passed, 0 failed.
- Repository totals: lines 100%, branches 100%.
- `desktop/shared/clock.ts`: lines 100%, branches 100%.
- `desktop/renderer/app.tsx` (renderer root component): lines 100%, branches 100%.
- `desktop/renderer/main.tsx`: lines 100%, branches 100%; `desktop/renderer/mount.tsx`: lines 100%, branches 100%.
- Every file this feature creates has no pre-change run and is judged against the 85% line and 75% branch thresholds.
- Helper `SCRATCH/issue-46-coverage.mjs` reads `artifacts/typescript/coverage/coverage-summary.json` and offers `--save <label>`, `--files <list>`, and `--compare <label>`; the figures were saved under the label `phase0`.
