Timestamp: 2026-12-03T08-24
Command: sh SCRATCH/issue-47-full.sh final phase0 (env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov=quicken_helper --cov-branch --cov-report=term-missing; then SCRATCH/issue-47-coverage.py --save final, --totals, --table, --files, --compare-all phase0, --totals-compare phase0)
EXIT_CODE: 0
Pass type: full
Tier: CURRENT
Restart reason: [P4-T3] found two new test files above 500 logical lines; shared fakes moved into tests/sidecar/sidecar_harness.py, loop restarted at [P4-T1]
Trigger files: tests/sidecar/sidecar_harness.py, tests/sidecar/test_sidecar_dispatcher.py, tests/sidecar/test_sidecar_handlers_session.py, tests/sidecar/test_sidecar_contract.py
Duration seconds: 32
Output Summary:
- Full suite (pytest -n auto through the launcher; integration and golden lanes excluded): 1465 passed, 0 failed (Phase 0 baseline: 1177 passed). Includes tests/test_import_side_effects.py and every test under tests/gui_viewers/.
- Repository totals: line 5211/5426 = 96.04% (threshold 85%): PASS; branch 1423/1522 = 93.50% (threshold 75%): PASS.
- `--files`: PASS for all ten changed production files (each 100% line and 100% branch); FILES_EXIT=0.
- `--compare-all phase0`: 83 files compared, 1 changed (excel_transaction.py 90/90 -> 93/93 lines, 38/38 branches), FAIL count 0; 9 new files.
- `--totals-compare phase0`: OK total line 95.36% -> 96.04%; OK total branch 92.85% -> 93.50%; no FAIL line.
- No new failing test compared with the Phase 0 baseline; no per-file or repository-wide coverage drop.
- Detail: FEATURE/evidence/qa-gates/coverage-per-file.2026-12-03T08-24.md.
