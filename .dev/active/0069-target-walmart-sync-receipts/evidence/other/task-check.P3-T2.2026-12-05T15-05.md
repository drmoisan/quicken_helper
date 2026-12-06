# Task check [P3-T2]

- Task: [P3-T2] order-sync login module, order-sync handlers, receipt handler, and their tests.
- Timestamp (UTC): 2026-12-05T15-05
- Branch: feature/target-walmart-sync-receipts-69-r1

## Files

- Created: `quicken_helper/sidecar/order_sync_login.py`, `quicken_helper/sidecar/order_sync_handlers.py`, `quicken_helper/sidecar/receipt_handlers.py`.
- Created: `tests/sidecar/test_sidecar_handlers_order_sync.py`, `tests/sidecar/test_sidecar_handlers_receipts.py` (basenames unique under `tests/`, checked with Glob before creation).
- Modified: `tests/sidecar/test_sidecar_main.py` (`test_sidecar_modules_import_no_network_or_schema_module` module count 16 to 19, three new modules).

## Static checks (changed files)

| Step | Command | Exit | Findings |
|---|---|---|---|
| Format | `poetry run black --check <6 files>` | 0 | 0 |
| Lint | `poetry run ruff check --no-fix <6 files>` | 0 | 0 |
| Type check | `poetry run pyright <6 files>` | 0 | 0 errors |

## Test selection

- Command: `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/sidecar tests/orders/adapters/test_adapters_source_scan.py`
- Result: 564 passed, 0 failed. Exit 0.

Informational coverage of the selection (`--cov=quicken_helper.sidecar --cov-branch`): `order_sync_handlers.py` 100%, `order_sync_login.py` 100%, `receipt_handlers.py` 100%, `order_sync_payloads.py` 100%, `context.py` 100% (line and branch).

## Plan-named tests present

`test_sidecar_handlers_order_sync.py`: all 16 plan-named tests, plus `test_submit_undecodable_page_stores_empty_shape_report`; `test_submit_unknown_shape_fails_task_and_stores_nothing` runs with the bad capture first and last; `test_each_method_returns_invalid_state_when_dependency_unavailable` covers storage and credential-store outages for all five methods.
`test_sidecar_handlers_receipts.py`: all 11 plan-named tests; `test_pdf_failures_fail_task_with_reason_and_store_nothing` covers `encrypted_pdf`, `no_text_layer`, and `invalid_pdf`.

## Notes

- Every capture, identifier (`SYN-ORDER-*`), user name, and password literal is synthetic. No retailer credential or real order data is written.
- No suppression was added. The S105 finding on a test constant was resolved by renaming the constant, not by `# noqa`.
- PDF fixtures are built inside the test, because an encrypted PDF differs on each build and pytest-xdist requires identical parametrize identifiers across workers.
- No #64 file was edited.

Result: PASS
