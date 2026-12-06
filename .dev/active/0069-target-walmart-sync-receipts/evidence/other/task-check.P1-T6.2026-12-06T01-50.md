# Task Check [P1-T6] (remediation cycle 2)

Timestamp: 2026-12-06T01-50
Command: env -u VIRTUAL_ENV poetry run black --check tests/sidecar; env -u VIRTUAL_ENV poetry run ruff check --no-fix tests/sidecar; env -u VIRTUAL_ENV poetry run pyright tests/sidecar; env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/sidecar
EXIT_CODE: 0
Output Summary:
- Changed files: `tests/sidecar/test_sidecar_contract.py` (`LONG_RUNNING` holds `orders.receipts.import`, `orders.sync.submit`, `review.splits.build` in sorted order; schema-file pin in `test_contract_completeness` is 57; prose count 51 in the module docstring, the `drive_all_methods` docstring, and the `test_dispatcher_messages_validate` docstring) and `tests/sidecar/test_sidecar_main.py` (file-count pin in `test_sidecar_modules_import_no_network_or_schema_module` is 24). Marker lines in both: 0.
- `drive_all_methods` is unchanged: the gate run below shows the review drive does not depend on the order set, so the conditional reorder was not needed.
- Black: exit 0, `40 files would be left unchanged.` Ruff: exit 0, `All checks passed!` Pyright (tests/sidecar): exit 0, `0 errors`.
- Selection (rule: the edited test files plus every reader of `quicken_helper.sidecar.context`, `quicken_helper.sidecar.dispatcher`, and `sidecar_harness`, which together cover the folder): tests/sidecar; launcher pytest exit 0, `764 passed`, including `test_contract_completeness`, `test_dispatcher_messages_validate`, `test_every_example_validates`, and `test_sidecar_modules_import_no_network_or_schema_module`.
