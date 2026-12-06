# Task Check P4-T1

Timestamp: 2026-12-05T23-02
Task: [P4-T1] `grocery_service` factory field, grocery payloads, and grocery handlers

## Changed files

- `quicken_helper/sidecar/context.py` (edited): the import of `GroceryAnalysisService` and `default_grocery_service`, the defaulted field `SidecarServices.grocery_service`, and its docstring entry.
- `quicken_helper/sidecar/payloads_grocery.py` (new, 359 lines): param readers and serializers of the five grocery methods.
- `quicken_helper/sidecar/handlers_grocery.py` (new, 291 lines): `GROCERY_HANDLERS`, `loaded_transactions`, and the five handlers.
- `tests/sidecar/test_sidecar_payloads_grocery.py` (new, 481 lines), `tests/sidecar/test_sidecar_handlers_grocery.py` (new, 553 lines), `tests/sidecar/grocery_handler_support.py` (new, 238 lines).
- `tests/sidecar/test_sidecar_context.py` (edited): `test_services_default_to_the_module_functions` asserts the new default; new test `test_grocery_service_factory_not_called_on_construction`.
- `tests/sidecar/test_sidecar_main.py` (edited): the sidecar module count of `test_sidecar_modules_import_no_network_or_schema_module` is 20.

## Selection and rule

Rule: the mirrored tests of each changed production file and every test file that imports a changed module. `context.py` is imported by the shared harness of every sidecar test, so the selection is the folder.

- pytest: `tests/sidecar/`.

## Commands

Command: `env -u VIRTUAL_ENV poetry run black` on the changed files
EXIT_CODE: 0
Output Summary: files left unchanged on the final run (earlier runs reformatted the two new handler test files; the static checks were repeated after each rewrite).

Command: `env -u VIRTUAL_ENV poetry run ruff check --no-fix quicken_helper/sidecar tests/sidecar`
EXIT_CODE: 0 (All checks passed)

Command: `env -u VIRTUAL_ENV poetry run pyright tests/sidecar quicken_helper/sidecar`
EXIT_CODE: 0 (0 errors, 0 warnings)

Command: `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/sidecar -q -p no:cacheprovider --cov=quicken_helper.sidecar --cov-branch --cov-report=term-missing`
EXIT_CODE: 0
Output Summary: 669 passed, 0 failed. `handlers_grocery.py`, `payloads_grocery.py`, and `context.py` each 100% line and branch (task-check figures, not gate evidence).

## Acceptance

- Result shapes (exact FR-27 key sets, values unchanged, amounts as fixed-point text): `test_analysis_run_finished_result_shape`, `test_report_get_result_shape`, `test_lists_get_result_shape`, `test_lists_correct_result_shape`, `test_overrides_status_result_shape`.
- Disabled: `test_analysis_run_disabled_finishes_with_status_disabled` (a real `GroceryAnalysisService` whose setting is off).
- Unknown and malformed params (-32602): `test_grocery_methods_reject_unknown_params` (five methods), `test_grocery_methods_reject_malformed_params` (a malformed ISO date in both methods, a non-boolean `reanalyze`, a `classification` outside the two values, a missing `description`), and the reader tests of `test_sidecar_payloads_grocery.py`.
- Fixed-point output: `test_decimal_serialized_fixed_point` (`Decimal("1E+2")` gives `100`, `Decimal("-0.50")` gives `-0.50`).
- Forwarding: `test_analysis_run_defaults_reanalyze_false`, `test_analysis_run_forwards_reanalyze_true`, `test_analysis_run_forwards_parsed_date_range`, `test_report_get_forwards_parsed_date_range`, `test_report_get_forwards_none_when_dates_omitted`, `test_lists_correct_forwards_canonical_or_none`.
- Storage outage (D-R11): `test_grocery_methods_map_storage_unavailable_to_32002` (five methods), `test_analysis_run_maps_storage_unavailable_at_start_to_32002`.
- Loaded transactions (D-R08): `test_analysis_run_passes_loaded_qif_transactions_by_key`, `test_analysis_run_without_loaded_qif_passes_empty_mapping`.
- Factory not called at construction: `test_grocery_service_factory_not_called_on_construction`.
- Existing-test dispositions: `test_services_default_to_the_module_functions` updated; `test_sidecar_modules_import_no_network_or_schema_module` count 20 (18 after P2-T1 plus the two new modules; denied-import assertion unchanged); `test_entry_module_import_chain_loads_anthropic_adapter` unchanged and passing.

## Notes

- Wire names chosen for the `grocery.report.get` rows, which FR-27 states in prose: `transaction_key`, `date`, `merchant`, the four amounts, `status`, and `items` with `description`, `classification`, `source_tag`, `baseline_source` (null for a discretionary item), and `flags`.
- The finished result of `grocery.analysis.run` holds exactly the five FR-27 keys. The run-level flags of `AnalysisResult` (`list_invalid`, `line_total_missing`) are not part of the FR-27 result and are not serialized.
- Further mappings not stated in the task: a `CorrectionError` from `grocery.lists.correct` is -32602 with the rule text as `reason`; an `OSError` from a list or override file is -32003 with the exception type only (`test_lists_correct_maps_refused_correction_to_32602`, `test_grocery_sync_methods_map_os_error_to_32003`).
- A cancel is honored at the service's cancellation check (`test_analysis_run_cancel_before_a_transaction_ends_cancelled`); service progress is forwarded to the task reporter (`test_analysis_run_reports_progress_from_the_service`).
- Support module: the fake service and the synthetic values are in `tests/sidecar/grocery_handler_support.py`. `test_sidecar_handlers_grocery.py` has 553 lines, above the 500-line guidance tier and below the 700-line advisory tier, because the task names its tests in that file.
- Process note: one Bash call started an interactive Python process by mistake (an empty stdin program). The process was identified by its start time and stopped; it changed no file.
