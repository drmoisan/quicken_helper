# Task Check — P2-T2

Timestamp: 2026-12-05T14-23
Command: env -u VIRTUAL_ENV poetry run black --check quicken_helper/sidecar tests/sidecar; env -u VIRTUAL_ENV poetry run ruff check --no-fix quicken_helper/sidecar tests/sidecar; env -u VIRTUAL_ENV poetry run pyright quicken_helper/sidecar tests/sidecar; npm run format:check; npx eslint <changed TypeScript files>; npm run typecheck; env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/sidecar; sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest <selected Jest files>
EXIT_CODE: 0
Output Summary: Black 41 files unchanged (after one formatting rewrite of the new handler test and a restart); Ruff all checks passed; Pyright 0 errors; Prettier `format:check` all matched files use Prettier code style (after one rewrite of `v1-methods.ts` and a restart); ESLint 0 findings on the four changed TypeScript files; `tsc --noEmit` 0 errors. pytest selection `tests/sidecar` 509 passed, 0 failed (one earlier selection run failed 1 test, `test_import_returns_task_id_then_progress_then_finished_counts`, because the expected progress count was 2 instead of 3; the test expectation was corrected and the loop restarted). Two launcher exit 75 queue timeouts (lock held by another worktree's `pester` suite) were re-run and are not failures. Jest selection 8 suites, 68 passed, 0 failed. Debugging view `--cov` for `handlers_orders_amazon`, `context`, `dispatcher`, and the Amazon `adapter` over `tests/sidecar` plus `test_adapter.py`: each 100% line and branch (context.py 127 statements, dispatcher.py 97; Phase 0 baseline 100%/100% for both), not gate evidence.

## Changed files

Python production:
- `quicken_helper/sidecar/handlers_orders_amazon.py` (new; `AMAZON_ORDER_HANDLERS`, `handle_amazon_import`, `read_amazon_import_params`, `export_error_data`, `serialize_import_result`)
- `quicken_helper/sidecar/context.py` (additive: `amazon_export_source`, `default_import_amazon_export`, field `SidecarServices.import_amazon_export`, docstrings)
- `quicken_helper/sidecar/dispatcher.py` (additive: merge of `AMAZON_ORDER_HANDLERS`; docstring 31 to 32)

Contract files:
- `contracts/sidecar-protocol/v1/methods/orders.amazon.import.schema.json` (new)
- `contracts/sidecar-protocol/v1/examples/orders.amazon.import.request.json`, `.response.json`, `.finished.json` (new)
- `contracts/sidecar-protocol/v1/examples/system.handshake.response.json` (method list gains `orders.amazon.import`; no other example or schema changed)

TypeScript production:
- `desktop/shared/protocol/v1-methods.ts` (`MethodMap` and `methodNameRecord` entries for `orders.amazon.import`)

Tests:
- `tests/sidecar/test_sidecar_handlers_orders_amazon.py` (new)
- `tests/sidecar/sidecar_harness.py` (`D3_METHODS` gains the name; comment 31 to 32)
- `tests/sidecar/test_sidecar_contract.py` (`LONG_RUNNING`, fake `import_amazon_export`, `drive_all_methods` sends the method, docstrings 31 to 32, schema count 36 to 37)
- `tests/sidecar/test_sidecar_dispatcher.py` (docstring of `test_handshake_lists_sorted_d3_methods` 31 to 32)
- `tests/sidecar/test_sidecar_main.py` (`len(files)` 15 to 16)
- `tests/desktop/shared/protocol/v1-methods.test.ts` (thirty-two, `expectedCount` 32)
- `tests/desktop/contracts/protocol-v1.contract.test.ts` (`methodFixtures` entry)
- `tests/desktop/shared/ipc/channels.test.ts` (`toHaveLength(29)`)

`tests/sidecar/test_sidecar_context.py` is unchanged and passes.

## Selection

- Rule: mirrored tests of each changed production file, plus every test file that imports a changed module; for changed contract files, the contract tests that read them. `context.py` and `dispatcher.py` are imported through `sidecar_harness.py` by every sidecar test, so the pytest selection is the folder `tests/sidecar`.
- pytest selection: `tests/sidecar` (all files).
- Jest selection: `tests/desktop/shared/protocol/v1-methods.test.ts`, `tests/desktop/contracts/protocol-v1.contract.test.ts`, `tests/desktop/shared/ipc/channels.test.ts`, and the direct importers of `v1-methods.ts`: `tests/desktop/renderer/orders/ordersFormat.test.ts`, `tests/desktop/renderer/orders/ordersReducer.test.ts`, `tests/desktop/renderer/merge/useSidecarTask.test.tsx`, `tests/desktop/renderer/merge/TransactionMatchView.errors.test.tsx`, `tests/desktop/main/json-rpc-client.test.ts`.

## Named acceptance tests

- `test_contract_completeness`, `test_dispatcher_messages_validate`, and `test_every_example_validates` (including `orders.amazon.import.request.json`, `.response.json`, `.finished.json`) pass.
- Handler tests: `test_import_returns_task_id_then_progress_then_finished_counts`, `test_invalid_params_are_rejected_before_any_task` (5 cases), `test_amazon_export_error_maps_to_input_parse_error_with_data` (header, value, order, layout), `test_os_error_maps_to_io_error`, `test_cancellation_maps_to_task_cancelled`, `test_import_while_a_task_runs_is_busy`, `test_handler_surfaces_partial_import_failure_unchanged`, `test_default_import_amazon_export_passes_settings_start_date`, `test_amazon_export_source_selects_zip_or_folder`, `test_services_default_to_the_amazon_import_functions`.
- `protocol_version` stays `1.0`. No module under `quicken_helper/orders/` outside `adapters/amazon/` changed.

## Note

- The -32004 `data` also carries `column` for an `ExportValueError`, beside `detail`, `file`, and `row`, so the panel can name the column (user story: the message names the file, the column, and the row number). The keys of the plan's list are all present where they apply.

## Commands

| Step | Command | Exit code |
|---|---|---|
| Python format | `poetry run black --check quicken_helper/sidecar tests/sidecar` | 0 |
| Python lint | `poetry run ruff check --no-fix quicken_helper/sidecar tests/sidecar` | 0 |
| Python type check | `poetry run pyright quicken_helper/sidecar tests/sidecar` | 0 |
| TS format | `npm run format:check` | 0 |
| TS lint | `npx eslint` on the four changed TypeScript files | 0 |
| TS type check | `npm run typecheck` | 0 |
| pytest | launcher `pytest` suite with `tests/sidecar` | 0 (509 passed) |
| Jest | launcher `jest` suite with the eight selected files | 0 (68 passed) |
