# pytest Coverage Baseline (Phase 0 baseline, Issue #49)

Timestamp: 2026-12-03T10-42
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov=quicken_helper --cov-branch --cov-report=term-missing --junitxml=artifacts/python/issue49-junit.xml; env -u VIRTUAL_ENV poetry run python SCRATCH/issue-49-pytest-coverage.py <worktree root> --save phase0; same with --totals
EXIT_CODE: 0
Pass type: full
Tier: CURRENT
Output Summary:
- 1465 passed, 0 failed (pytest -n auto through the launcher, integration and golden lanes excluded).
- tests/gui_viewers/ pass count: 172 (JUnit testcases with classname under tests.gui_viewers; 0 failures or errors in the report).
- Repository totals from artifacts/python/coverage.json: line 96.04%, branch 93.5% (terminal combined TOTAL 95%).
- `--save phase0` saved 93 entries (92 files and the total) to SCRATCH/issue-49-pytest-phase0.json; `--totals` printed PASS and exited 0.
