# final-qc-jest

Timestamp: 2026-12-04T22-11
Command: sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest --coverage (through SCRATCH/issue-63-suite.sh); python SCRATCH/issue-63-coverage.py --save final-jest / --totals / --table / --compare-all phase0-jest
EXIT_CODE: 0
Output Summary:
- Pass type: full
- Tier: CURRENT
- Restart reason: none for Jest; the Python loop restarted once at [P8-T1] for the sources.py coverage drop, and this Jest run follows that restart
- Trigger files: none
- Duration seconds: 4
- Result: launcher Jest EXIT_CODE 0; Test Suites 57 passed of 57; Tests 590 passed, 0 failed; queue retries 0; jest.config.cjs per-file thresholds (85% line, 75% branch) met
- Repo-wide totals: line 100.00%, branch 100.00% (--totals PASS); Phase 0 baseline line 100.00%, branch 100.00%
- Per-file: desktop/shared/protocol/v1-methods.ts line 100.00%, branch 100.00% (Phase 0 100.00%/100.00%)
- Comparison with phase0-jest: 48 entries compared, drops=0
