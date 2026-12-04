# pytest-coverage-baseline

Timestamp: 2026-12-04T12-28
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov=quicken_helper --cov=scripts --cov-branch --cov-report=term-missing --cov-report=json:artifacts/python/coverage.json; python SCRATCH/issue-63-coverage.py --save phase0 / --totals / --table
EXIT_CODE: 0
Output Summary:
- Phase 0 baseline: one launcher pytest -n auto run (integration and golden lanes excluded); 1598 passed, 0 failed; duration 32 s; queue retries 0.
- Repo-wide totals: line 99.38%, branch 97.76% (--totals PASS against 85% line and 75% branch).
- scripts/privacy/sources.py: line 100.00%, branch 100.00%.
- quicken_helper/sidecar/context.py: line 100.00%, branch 100.00%.
- quicken_helper/sidecar/dispatcher.py: line 100.00%, branch 100.00%.
- quicken_helper/sidecar/__init__.py: line 100.00%, branch 100.00%.
- Every new file of this feature has no pre-change run and is judged against the thresholds (85% line, 75% branch).
- Per-file figures saved as SCRATCH/coverage-phase0.json for --compare-all phase0.
