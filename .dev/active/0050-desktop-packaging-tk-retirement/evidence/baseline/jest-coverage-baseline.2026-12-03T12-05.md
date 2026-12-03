# Jest Coverage Baseline (Phase 0 baseline)

Timestamp: 2026-12-03T12-05
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest --coverage; then poetry run python SCRATCH/issue-50-coverage.py --save phase0-jest --totals --jest --files desktop/main/index.ts desktop/main/python-command.ts desktop/main/sidecar-lifecycle.ts
EXIT_CODE: 0
Output Summary:
- Test Suites: 55 passed, 55 total. Tests: 572 passed, 0 failed, 572 total.
- Totals (All files): statements 100%, branches 100%, functions 100%, lines 100%.
- Electron main entry `desktop/main/index.ts` (the module that imports `spawn` from `node:child_process`): line 100.00%, branch 100.00%.
- Upstream development resolver `desktop/main/python-command.ts`: line 100.00%, branch 100.00%; `desktop/main/sidecar-lifecycle.ts`: line 100.00%, branch 100.00%.
- Per-file `coverageThreshold` map: YES. Root `jest.config.cjs` holds a glob key `./desktop/**/*.{ts,tsx}` plus one explicit `./desktop/...` entry per production file (lists `shellProductionFiles`, `convertViewProductionFiles`, `mergeProductionFiles`), with the figures read from `CLAUDE.md` `## Coverage Thresholds`.
- Coverage command: the launcher `jest` suite runs `node run-jest.cjs` (the root `test:unit` script); `--coverage` makes it the `test:unit:coverage` configuration of D6. Snapshot saved as SCRATCH/issue-50-saved-phase0-jest.json (46 files).
