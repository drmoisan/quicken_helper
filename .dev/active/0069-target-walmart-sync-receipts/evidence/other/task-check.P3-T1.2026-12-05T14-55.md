# Task Check [P3-T1]

Timestamp: 2026-12-05T14-55
Command: sh SCRATCH/issue-69-pycheck.sh <changed files> -- tests/sidecar (Black --check, Ruff check --no-fix, Pyright on the changed files; launcher `pytest` suite over the selection)
EXIT_CODE: 0
Output Summary: Black 5 files would be left unchanged (a preceding `black` run reformatted two new files); Ruff All checks passed!; Pyright 0 errors; pytest 520 passed, 0 failed.

## Changed Files

- `quicken_helper/sidecar/order_sync_payloads.py` (new: `read_sync_submit_params`, `read_retailer_param`, `read_set_login_params`, `read_receipt_import_params`, `decode_base64`; the fixed limits of spec `### Fixed limits`)
- `quicken_helper/sidecar/context.py` (modified: `SidecarServices` gains `credential_store` and `sync_history`, zero-argument factories with the production defaults `default_credential_store` and `default_sync_history`; nothing is built at import time)
- `tests/sidecar/test_sidecar_order_sync_payloads.py` (new)
- `tests/sidecar/test_sidecar_context.py` (added `test_order_sync_services_have_production_defaults`)
- `tests/sidecar/test_sidecar_main.py` (updated: `test_sidecar_modules_import_no_network_or_schema_module` module count 15 to 16)

`payloads.py` is unchanged. Every other test that constructs `SidecarServices` is unchanged (the new fields have defaults).

## Selection

Rule (`### Test Selections`): the mirrored tests of both production files and every test file under `tests/` that a Grep finds for `quicken_helper.sidecar.context`, `order_sync_payloads`, or the helpers that import the context (`sidecar_harness`, `orders_harness`). The Grep matches 20 test files, all under `tests/sidecar/`, so the selection is the directory `tests/sidecar`.

## Commands and Exit Codes

| Step | Command | Exit code |
|---|---|---|
| Format fix | `poetry run black <changed files>` | 0 (2 files reformatted) |
| Format | `poetry run black --check <changed files>` | 0 |
| Lint | `poetry run ruff check --no-fix <changed files>` | 0 |
| Type check | `poetry run pyright <changed files>` | 0 |
| Tests | `run-test-suite.sh pytest tests/sidecar` | 0 (520 passed) |

Named tests passing: `test_submit_params_accept_valid_and_reject_each_violation`, `test_capture_count_and_body_caps`, `test_text_cap_reason_too_large`, `test_pdf_encoded_cap_checked_before_decoding`, `test_pdf_decoded_cap_and_non_strict_base64`, `test_set_login_length_bounds`, `test_purchase_date_format`, `test_receipt_import_params_reject_bad_source_and_kind`, `test_receipt_import_merchant_length_bounds`, `test_retailer_param_accepts_known_and_rejects_unknown`, `test_order_sync_services_have_production_defaults`, updated `test_sidecar_modules_import_no_network_or_schema_module`.
