# Final QC: pytest Full Gate with Coverage (cycle 2)

Timestamp: 2026-12-05T08-37
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov --cov-branch --cov-report=term-missing
EXIT_CODE: 0
Pass type: full
Tier: CURRENT
Restart reason: none
Trigger files: none
Duration seconds: 22
Output Summary: head 69299aded91718a469797554f92b6be3213244ff. 2649 passed, 0 failed (72 warnings), against 1918 passed, 0 failed in the `Phase 0 baseline` (`evidence/baseline/pytest-coverage-baseline.2026-12-04T23-21.md`). Repository totals from the `totals` object of `artifacts/python/coverage.json`: 99.59% line, 98.44% branch (baseline 99.42% line, 97.90% branch; the merged denominator adds the #67 files). `quicken_helper/sidecar/context.py` 100.00% line, 100.00% branch; `quicken_helper/sidecar/dispatcher.py` 100.00% line, 100.00% branch (baseline 100.00% and 100.00% for both; no drop). 147 files in the `files` object; 0 production files below 85% line or 75% branch.

## Notes

- Launcher run-scope record: scope `full`, started 08:36:21Z, completed 08:36:43Z (22 seconds). The first attempt exited 75 (queue timeout: the machine lock was held by a suite of another repository) and was re-run through a bounded retry script under SCRATCH; it is recorded as a queue timeout, not a failure.
- Terminal TOTAL row: 7818 statements, 32 missed, 1986 branches, 29 partial, 99%.
- Integration and golden lanes are excluded by the launcher.
