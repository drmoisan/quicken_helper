# Task Check: [P1-T4] Python test files (cycle 3)

Timestamp: 2026-12-06T02-42
Command: env -u VIRTUAL_ENV poetry run black --check <the five files> ; env -u VIRTUAL_ENV poetry run ruff check --no-fix <the five files>
EXIT_CODE: 0
Head: 687716065fe7bcbc45aa7020b5471b7c8e9c544d (pre-merge head; merge in progress)
Output Summary:

## Files resolved and test-function counts

Count rule: lines that match `def test_` at any indentation, on each parent (`git show`) and in the merged file.

| File | Branch | Tip | Merged | Markers | Lines |
|---|---|---|---|---|---|
| `tests/sidecar/sidecar_harness.py` | 0 | 0 | 0 | 0 | 535 |
| `tests/sidecar/test_sidecar_context.py` | 10 | 10 | 11 | 0 | 469 |
| `tests/sidecar/test_sidecar_contract.py` | 6 | 5 | 7 | 0 | 725 |
| `tests/sidecar/test_sidecar_main.py` | 13 | 13 | 13 | 0 | 391 |
| `tests/storage/test_storage_catalog.py` | 3 | 3 | 3 | 0 | 78 |

- `sidecar_harness.py`: `D3_METHODS` is the union of both sides (the six `orders.receipts.import` and `orders.sync.*` names and `probe.run`), sorted by the existing `D3_METHODS.sort()` call; the comment states 57 methods. `ADDED_METHODS` and every helper of both sides are present.
- `test_sidecar_context.py`: the imports of both sides are merged in sorted order; `test_grocery_service_factory_not_called_on_construction` (branch), `test_order_sync_services_have_production_defaults` (tip), and `test_default_review_repository_builds_over_orders_database` are present.
- `test_sidecar_contract.py`: `LONG_RUNNING` is the sorted union (`orders.receipts.import`, `orders.sync.submit`, `probe.run`); `MONEY_FIELDS` (branch) and `ORDER_SYNC_PREFIXES`, `HOST_LIKE`, `RECEIPT_TEXT`, `LOGIN`, and `target_capture_order` (tip) are kept. `drive_all_methods` and `Session` were auto-merged and send the order sync, receipt, probe, and grocery methods; the two docstrings that named 51 methods now name 57. The pins 6, 5, and 8 of `test_added_methods_are_in_handshake` and `test_grocery_money_fields_reference_decimal` are unchanged.
- `test_sidecar_main.py`: the file-count pin of `test_sidecar_modules_import_no_network_or_schema_module` sat inside the conflict hunk (23 on the branch, 24 on the tip, 20 at `OLD_BASE`). It is set to 27, the number of `*.py` files in `quicken_helper/sidecar/` on the merged tree; P1-T7 records the derivation again with the other pins.
- `test_storage_catalog.py`: `test_migration_providers_is_explicit_tuple` expects core, orders, categorization, splits, `sync_history_migrations.register`, `grocery_migrations.register`; `test_build_registry_registers_core_v1` expects the package set of both sides (auto-merged).
- No two tests share one name, so no `_grocery` suffix was needed. No test was deleted, skipped, or weakened.
- File size: `test_sidecar_contract.py` holds 725 lines (above the 700-line advisory tier, below the 800-line limit); no split is required by the file-size rule.

## Checks

- The five files hold no conflict marker and are staged.
- Black (check): exit 0, 5 files would be left unchanged. Ruff (`--no-fix`): exit 0, all checks passed.

## Deferred to P1-T7

- Pyright and the pytest selection (`tests/sidecar/`, `tests/storage/`), because other files still held conflict markers; the schema-file pin of `test_contract_completeness` (auto-merged at 57).
