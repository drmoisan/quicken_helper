# Coverage Per File (Remediation Cycle 1)

Timestamp: 2026-12-05T07-20
Command: env -u VIRTUAL_ENV poetry run python SCRATCH/issue-64-cov-rc1.py . (reads artifacts/python/coverage.json of the [P2-T2] full run)
EXIT_CODE: 0
Output Summary: Both changed production files at 100% line and 100% branch; every changed line covered; repository totals at or above the `Phase 0 baseline`.

| File | Statements | Missed | Branches | Partial | Line | Branch | Changed-line coverage |
|---|---|---|---|---|---|---|---|
| quicken_helper/sidecar/context.py | 113 | 0 | 10 | 0 | 100.00% | 100.00% | 100% (no missed line in the file) |
| quicken_helper/sidecar/handlers_settings.py | 46 | 0 | 4 | 0 | 100.00% | 100.00% | 100% (no missed line in the file) |

Comparison with the `Phase 0 baseline` (evidence/baseline/pytest-coverage-baseline.2026-12-04T23-21.md):

| Measure | Phase 0 baseline | Final | Result |
|---|---|---|---|
| Repository line | 99.42% | 99.51% | no drop |
| Repository branch | 97.90% | 98.15% | no drop |
| quicken_helper.sidecar.context line | 100.00% | 100.00% | no drop |
| quicken_helper.sidecar.context branch | 100.00% | 100.00% | no drop |
| quicken_helper.sidecar.handlers_settings | not recorded in the baseline artifact | 100.00% line, 100.00% branch | meets the 85% / 75% thresholds |

The failure path of `handle_settings_update` (backend kept) is covered by `test_failed_settings_update_keeps_orders_backend`; the success path that calls `drop_orders_backend` is covered by the three refresh tests and `test_dispatcher_messages_validate`.
