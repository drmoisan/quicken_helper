# Phase 0 baseline: pytest gate (P0-T4)

Timestamp: 2026-12-05T13-53
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov=quicken_helper --cov=scripts --cov-branch --cov-report=term-missing --cov-report=json:artifacts/python/coverage.json
EXIT_CODE: 0
Output Summary:
- One full `pytest -n auto` run through the launcher on the synced tree (integration tip; `BASE` equals `HEAD`), integration and golden lanes excluded by the launcher. Tier: CURRENT. Duration: 99.89 seconds as reported by pytest.
- Tests: 2990 passed, 0 failed, 0 errors (138 warnings).
- Repo-wide totals from `artifacts/python/coverage.json` (the values P6-T5 compares): line coverage 99.65% (9182 of 9214 statements); branch coverage 98.65% (2259 of 2290 branches); combined terminal column 99%.
- `quicken_helper/sidecar/context.py`: line 100.00% (126 of 126), branch 100.00% (10 of 10).
- `quicken_helper/sidecar/dispatcher.py`: line 100.00% (97 of 97), branch 100.00% (24 of 24).
- `tests/legacy/test_qdx_probe.py` (20 tests) and `tests/legacy/test_qdx_probe_cli.py` (10 tests) passed: both files carry no integration or golden marker, were part of this run, and the run had zero failures.
- Additional per-file figures recorded because `upstream-reconciliation.<timestamp>.md` (R-01, R-03) identifies these files as likely additions to the modified-file set: `quicken_helper/storage/catalog.py` line 100.00% (21 of 21), branch 100.00% (2 of 2); `quicken_helper/settings/model.py` line 100.00% (57 of 57), branch 100.00% (2 of 2); `quicken_helper/settings/validation.py` line 100.00% (75 of 75), branch 100.00% (14 of 14).
- Per-file figures were read from the JSON report with a helper script under SCRATCH (`issue-70-coverage-read.py`).
