# Coverage per File — Python (confirmation pass after the second restart)

Timestamp: 2026-12-05T05-57
Command: poetry run python SCRATCH/issue-64-pytest-coverage.py . --files; poetry run python SCRATCH/issue-64-pytest-coverage.py . --compare phase0
EXIT_CODE: 0
Output Summary: all twenty-two Python production files PASS at line >= 85% and branch >= 75% (each 100.00 / 100.00); the four modified files show no drop against the Phase 0 baseline. Figures read from `artifacts/python/coverage.json` of the single final `--cov=quicken_helper --cov-branch` run.

| File | Phase 0 line | Phase 0 branch | Final line | Final branch | Result |
|---|---|---|---|---|---|
| `quicken_helper/orders/__init__.py` | N/A - no pre-change run | N/A - no pre-change run | 100.00 | 100.00 | PASS |
| `quicken_helper/orders/model.py` | N/A - no pre-change run | N/A - no pre-change run | 100.00 | 100.00 | PASS |
| `quicken_helper/orders/invariants.py` | N/A - no pre-change run | N/A - no pre-change run | 100.00 | 100.00 | PASS |
| `quicken_helper/orders/adapter.py` | N/A - no pre-change run | N/A - no pre-change run | 100.00 | 100.00 | PASS |
| `quicken_helper/orders/transactions.py` | N/A - no pre-change run | N/A - no pre-change run | 100.00 | 100.00 | PASS |
| `quicken_helper/orders/qif_source.py` | N/A - no pre-change run | N/A - no pre-change run | 100.00 | 100.00 | PASS |
| `quicken_helper/orders/schema.py` | N/A - no pre-change run | N/A - no pre-change run | 100.00 | 100.00 | PASS |
| `quicken_helper/orders/migrations.py` | N/A - no pre-change run | N/A - no pre-change run | 100.00 | 100.00 | PASS |
| `quicken_helper/orders/repository.py` | N/A - no pre-change run | N/A - no pre-change run | 100.00 | 100.00 | PASS |
| `quicken_helper/orders/match_repository.py` | N/A - no pre-change run | N/A - no pre-change run | 100.00 | 100.00 | PASS |
| `quicken_helper/orders/import_service.py` | N/A - no pre-change run | N/A - no pre-change run | 100.00 | 100.00 | PASS |
| `quicken_helper/orders/matching/__init__.py` | N/A - no pre-change run | N/A - no pre-change run | 100.00 | 100.00 | PASS |
| `quicken_helper/orders/matching/targets.py` | N/A - no pre-change run | N/A - no pre-change run | 100.00 | 100.00 | PASS |
| `quicken_helper/orders/matching/candidates.py` | N/A - no pre-change run | N/A - no pre-change run | 100.00 | 100.00 | PASS |
| `quicken_helper/orders/matching/assign.py` | N/A - no pre-change run | N/A - no pre-change run | 100.00 | 100.00 | PASS |
| `quicken_helper/orders/matching/service.py` | N/A - no pre-change run | N/A - no pre-change run | 100.00 | 100.00 | PASS |
| `quicken_helper/sidecar/handlers_orders.py` | N/A - no pre-change run | N/A - no pre-change run | 100.00 | 100.00 | PASS |
| `quicken_helper/sidecar/payloads_orders.py` | N/A - no pre-change run | N/A - no pre-change run | 100.00 | 100.00 | PASS |
| `quicken_helper/sidecar/context.py` | 100.00 | 100.00 | 100.00 | 100.00 | PASS |
| `quicken_helper/sidecar/dispatcher.py` | 100.00 | 100.00 | 100.00 | 100.00 | PASS |
| `quicken_helper/sidecar/__init__.py` | 100.00 | 100.00 | 100.00 | 100.00 | PASS |
| `quicken_helper/storage/catalog.py` | 100.00 | 100.00 | 100.00 | 100.00 | PASS |
| Repository total | 99.42 | 97.90 | 99.51 | 98.15 | no drop |

No production file is excluded from measurement.
