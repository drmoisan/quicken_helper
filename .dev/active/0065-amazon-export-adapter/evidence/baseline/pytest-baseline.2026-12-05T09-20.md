# Pytest Phase 0 Baseline (P0-T2)

Timestamp: 2026-12-05T09-19
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov=quicken_helper --cov-branch --cov-report=term-missing --cov-report=json:artifacts/python/coverage.json
EXIT_CODE: 0
Output Summary:
- Launcher pytest suite (`poetry run pytest -n auto`, integration and golden lanes excluded); full output kept in SCRATCH.
- Result: 2649 passed, 0 failed, 70 warnings in 29.17s. No test fails at baseline.
- Repo-wide (artifacts/python/coverage.json totals): line 99.57% (7232/7263), branch 98.37% (1806/1836). Terminal TOTAL column: 99%.
- quicken_helper/sidecar/dispatcher.py: line 100.00% (96/96), branch 100.00% (24/24).
- quicken_helper/sidecar/context.py: line 100.00% (116/116), branch 100.00% (10/10).
- Per-file figures read from the JSON report with a SCRATCH helper script.
