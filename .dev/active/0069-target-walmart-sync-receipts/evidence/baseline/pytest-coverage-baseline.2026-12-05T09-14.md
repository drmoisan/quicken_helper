# Pytest Coverage Baseline (Phase 0 baseline, [P0-T2])

Timestamp: 2026-12-05T09-13
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov=quicken_helper --cov=scripts --cov-branch --cov-report=term-missing --cov-report=json:artifacts/python/coverage.json (launcher runs poetry run pytest -n auto); then python SCRATCH/issue-69-coverage.py --save phase0 and --table
EXIT_CODE: 0
Pass type: full
Tier: CURRENT
Restart reason: none
Duration seconds: 63
Output Summary:
- 2649 passed, 0 failed (60 warnings) in 29.46s of test time.
- Repo-wide (coverage.json totals, quicken_helper + scripts): line 99.59%, branch 98.44% (terminal TOTAL 7818 statements, 32 missed, 1986 branches, 29 partial).
- quicken_helper/sidecar/dispatcher.py: line 100.00%, branch 100.00%.
- quicken_helper/sidecar/context.py: line 100.00%, branch 100.00%.
- Every other in-scope Python file of this feature (quicken_helper/orders/adapters/** and the new quicken_helper/sidecar/order_sync_*.py and receipt_handlers.py) is new, has no pre-change run, and is judged against the thresholds (85% line, 75% branch).
- Queue: the first launcher attempt exited 75 (TEST_EXECUTION_QUEUE_TIMEOUT, machine lock held by another suite); recorded as a queue timeout, not a failure. The second attempt ran the suite.
- Coverage helper created at SCRATCH/issue-69-coverage.py; saved label `phase0` (148 entries).
