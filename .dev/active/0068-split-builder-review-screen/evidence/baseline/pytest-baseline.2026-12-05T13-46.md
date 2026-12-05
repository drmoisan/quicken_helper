# Phase 0 baseline — pytest gate (P0-T4)

Timestamp: 2026-12-05T13-43
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov --cov-branch --cov-report=term-missing
EXIT_CODE: 0
Pass type: full
Tier: CURRENT
Duration seconds: 99 (pytest session time 98.95 s; launcher start 2026-12-05T13-43, end 2026-12-05T13-45)
Tree: integration tip of `epic/all-in-one-helper-integration` (HEAD of `feature/split-builder-review-screen-68` before any Phase 1 change)
Output Summary:
- 2990 passed, 0 failed, 0 errors, 123 warnings (one `pytest -n auto` run through the launcher; integration and golden lanes excluded by the launcher).
- Repo-wide (from `artifacts/python/coverage.json` totals): line 99.65% (9182/9214), branch 98.65% (2259/2290). Terminal `TOTAL` row (combined column): 99%.
- `quicken_helper/sidecar/dispatcher.py`: line 100.00% (97/97), branch 100.00% (24/24).
- `quicken_helper/sidecar/context.py`: line 100.00% (126/126), branch 100.00% (10/10).
- Per-file figures read from `artifacts/python/coverage.json` with a helper script under `SCRATCH`.
