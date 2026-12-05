# Final QC — pytest (restart pass)

Timestamp: 2026-12-05T05-31
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest -n auto --cov=quicken_helper --cov-branch --cov-report=term-missing; poetry run python SCRATCH/issue-64-pytest-coverage.py . --files; poetry run python SCRATCH/issue-64-pytest-coverage.py . --compare phase0 (run by SCRATCH/issue-64-finalpytest-r1.sh)
EXIT_CODE: 0
Pass type: full
Tier: CURRENT
Restart reason: [P6-T4] scope check found two new test files at or above 500 logical lines; both were split (`evidence/other/final-qa-restart.2026-12-05T05-18.md`)
Trigger files: tests/sidecar/orders_harness.py, tests/sidecar/test_sidecar_handlers_orders.py, tests/sidecar/test_sidecar_handlers_orders_match.py, tests/desktop/renderer/orders/OrdersView.test.tsx, tests/desktop/renderer/orders/OrdersView.pairing.test.tsx, tests/desktop/renderer/orders/ordersViewFixtures.ts
Duration seconds: 623 (includes six launcher queue timeouts of 90 seconds each while other repositories held the machine test-suite lock; the pytest session itself took 17.27 s)
Output Summary: 2316 passed, 0 failed (integration and golden lanes excluded by the launcher). Repository totals from `artifacts/python/coverage.json`: line 99.51%, branch 98.15% (Phase 0: line 99.42%, branch 97.90%). `--files` prints PASS for all twenty-two Python production files; `--compare phase0` prints no FAIL.

## Baseline Comparison

Phase 0 baseline (`pytest-coverage-baseline`): 1918 passed, 0 failed. Final: 2316 passed, 0 failed. No new failing test; no per-file or repository-wide coverage drop; `quicken_helper.storage.catalog` line 100.00 -> 100.00, branch 100.00 -> 100.00.

Per-file figures are recorded in the `coverage-per-file` artifact written beside this file.
