# Pytest Coverage Baseline ([P0-T2], Phase 0 baseline)

Timestamp: 2026-12-04T23-20
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov=quicken_helper --cov-branch --cov-report=term-missing; then poetry run python SCRATCH/issue-64-pytest-coverage.py . --save phase0
EXIT_CODE: 0
Output Summary:
- 1918 passed, 0 failed (pytest -n auto through the launcher; integration and golden lanes excluded); 16.65 s.
- Repository totals (artifacts/python/coverage.json): line 99.42%, branch 97.90% (terminal combined column 99%).
- quicken_helper.sidecar (`quicken_helper/sidecar/__init__.py`): line 100.00%, branch 100.00%.
- quicken_helper.sidecar.context: line 100.00%, branch 100.00%.
- quicken_helper.sidecar.dispatcher: line 100.00%, branch 100.00%.
- quicken_helper.storage.catalog: line 100.00%, branch 100.00%.
- Saved as label `phase0` in SCRATCH for the [P6-T3] comparison. Branch figures read from the JSON report.
