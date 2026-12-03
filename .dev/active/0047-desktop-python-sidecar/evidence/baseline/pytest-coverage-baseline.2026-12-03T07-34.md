Timestamp: 2026-12-03T07-34
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/ --cov=quicken_helper --cov-branch --cov-report=term-missing -rA; python SCRATCH/issue-47-coverage.py --save phase0; --totals; --table
EXIT_CODE: 0
Output Summary:
- Phase 0 baseline (Tier: CURRENT, Pass type: full): 1177 passed, 0 failed (pytest -n auto through the launcher; integration and golden lanes excluded); duration 20 seconds.
- Repository line coverage: 4422/4637 = 95.36% (PASS at 85%).
- Repository branch coverage: 1285/1384 = 92.85% (PASS at 75%).
- quicken_helper/data_model/excel/excel_transaction.py: line 90/90 = 100.00%, branch 38/38 = 100.00%.
- The nine quicken_helper/sidecar/ modules do not exist yet and have no pre-change run; they are judged against the thresholds at the final gate.
- Saved report: SCRATCH/issue-47-cov-phase0.json.
