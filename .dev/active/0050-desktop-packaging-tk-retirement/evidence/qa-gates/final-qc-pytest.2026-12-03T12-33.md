# Final QC: Pytest

Timestamp: 2026-12-03T12-33
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/ --cov=quicken_helper --cov-branch --cov-report=term-missing; poetry run python SCRATCH/issue-50-coverage.py --save final; --totals; --table
EXIT_CODE: 0
Output Summary: 1323 passed, 0 failed (every test under `tests/controllers/` included). Coverage totals: line 99.33% PASS, branch 97.60% PASS (thresholds from `CLAUDE.md`: 85 line, 75 branch). Snapshot `final` saved (83 files). Phase 0: 1465 passed, 96.04% line, 93.50% branch.

Pass type: full
Tier: CURRENT
Restart reason: none (first pass)
Trigger files: none
Duration seconds: 10

## Test Count Change

1465 (Phase 0) to 1323 (final): net 142 fewer. [P1-T5] deleted `tests/gui_viewers/` (80 test functions at BASE, 21 of them parametrized, so more than 80 collected cases); [P1-T2] added the six `tests/controllers/test_transaction_filters.py` tests (copied from the deleted `tests/gui_viewers/test_helpers.py`) and [P1-T6] added one sidecar test. The exact collected count of the deleted folder cannot be re-collected after its production modules were removed, so the net figure is consistent with the deletion but not reconciled to an exact count. No test outside the deleted folder was removed.

## Consumed Artifacts

`artifacts/python/coverage.json` (written by this run), saved as `SCRATCH/issue-50-saved-final.json`.
