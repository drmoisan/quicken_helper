# Jest Phase 0 Baseline (P0-T4)

Timestamp: 2026-12-05T09-31
Command: sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest --coverage
EXIT_CODE: 0
Output Summary:
- Launcher jest suite (`node run-jest.cjs`, normal parallel workers); full output kept in SCRATCH.
- Queue timeouts before the run: six launcher attempts between 09-22 and 09-30 exited 75 (TEST_EXECUTION_QUEUE_TIMEOUT, lock held by a Pester suite of another repository). These are queue timeouts, not failures; the run recorded here is the first attempt that acquired the lock.
- Result: Test Suites 70 passed, 70 total; Tests 720 passed, 0 failed, 720 total. No test fails at baseline.
- Repo-wide (artifacts/typescript/coverage/coverage-summary.json total): lines 100% (1835/1835), statements 100% (1863/1863), functions 100% (564/564), branches 100% (1043/1043).
- desktop/shared/protocol/v1-methods.ts: lines 100% (7/7), statements 100% (7/7), functions 100% (1/1), branches 100% (0/0).
- desktop/renderer/merge/useSidecarTask.ts: lines 100% (88/88), statements 100% (89/89), functions 100% (19/19), branches 100% (30/30).
- desktop/renderer/orders/sources.ts: lines 100% (16/16), statements 100% (17/17), functions 100% (3/3), branches 100% (8/8).
- Per-file figures read from coverage-summary.json with a SCRATCH helper script.
