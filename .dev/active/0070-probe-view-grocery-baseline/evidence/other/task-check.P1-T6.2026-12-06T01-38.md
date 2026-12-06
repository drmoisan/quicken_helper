# Task Check: P1-T6 (remediation cycle 2, #70)

Timestamp: 2026-12-06T01-38
Head: cfd0462426c46aec1659632aa84ffccf659f8ec2 (pre-merge head; merge in progress)

## Files resolved

- `tests/sidecar/test_sidecar_context.py`: one conflict hunk. `test_services_default_to_the_module_functions` keeps the assertions of both sides (`review_repository`, `run_probe`, `grocery_service`). The integration tip's `test_default_review_repository_builds_over_orders_database` and this branch's `test_grocery_service_factory_not_called_on_construction` are both kept, the integration tip's first.
- `tests/sidecar/test_sidecar_contract.py`: six conflict hunks. Imports of both sides are kept. `LONG_RUNNING` is the sorted union and holds `grocery.analysis.run`, `orders.amazon.import`, `probe.run`, and `review.splits.build`. `Session` keeps `reviewer` and `grocery` and passes `import_amazon_export`, `review_repository`, `run_probe`, and `grocery_service` to `SidecarServices`. `drive_all_methods` merged without a conflict and sends the methods of both sides. The pins 6, 5, and 8 of `test_added_methods_are_in_handshake` and `test_grocery_money_fields_reference_decimal` are unchanged. The schema-file pin of `test_contract_completeness` was conflicted (48 on this branch, 51 on the integration tip); the hunk is resolved to the value derived on the merged tree, 57, and P1-T9 records the derivation.
- `tests/storage/test_storage_catalog.py`: two conflict hunks. The expected tuple of `test_migration_providers_is_explicit_tuple` is the tuple of P1-T3 (core, orders, categorization, splits, grocery) and its docstring names the five providers. The package set of `test_build_registry_registers_core_v1` merged without a conflict and holds both `quicken_helper.grocery` and `quicken_helper.splits`.

## Test function counts (`^def test_`)

| File | This branch | Integration tip | Merged |
|---|---|---|---|
| `tests/sidecar/test_sidecar_context.py` | 9 | 9 | 10 |
| `tests/sidecar/test_sidecar_contract.py` | 6 | 4 | 6 |
| `tests/storage/test_storage_catalog.py` | 3 | 3 | 3 |

Each merged count is at least the count of each side. No two tests share one name, so no `_grocery` suffix was needed.

## Commands

| Command | EXIT_CODE | Result |
|---|---|---|
| `grep -c -E '^(<<<<<<<\|=======\|>>>>>>>)'` over the three files | 1 | 0 marker lines in each file |
| `env -u VIRTUAL_ENV poetry run black --check` over the three files | 0 | 3 files would be left unchanged |
| `env -u VIRTUAL_ENV poetry run ruff check --no-fix` over the three files | 0 | All checks passed! |
| `sh SCRATCH/issue-70-r2-counts.sh "^def test_"` over the three files | 0 | the table above |
| `git add` of the three files | 0 | no unmerged index entry remains for them |

## File size

- `tests/sidecar/test_sidecar_contract.py`: 604 lines; `tests/sidecar/test_sidecar_context.py`: 430 lines. Neither exceeds 800, so no test was moved.

## Deferred to P1-T9

- Pyright and the test selection (`tests/sidecar/`, `tests/storage/`): unmerged paths remained when this task ended.

Output Summary: the three files are resolved keeping every test of both sides, hold no marker, and are staged; format and lint clean; type check and tests deferred to P1-T9.
