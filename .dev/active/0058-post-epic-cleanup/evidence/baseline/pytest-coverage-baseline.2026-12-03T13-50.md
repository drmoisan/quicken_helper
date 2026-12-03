# Pytest Coverage Baseline (Phase 0 baseline)

Timestamp: 2026-12-03T13-49
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov=quicken_helper --cov-branch --cov-report=term-missing --cov-report=json:artifacts/python/coverage.json; then poetry run python SCRATCH/issue-58-coverage.py --save phase0 --totals --table
EXIT_CODE: 0
Output Summary:
- 1323 passed, 0 failed (one `pytest -n auto` run through the launcher; queue retries 0; duration 10 seconds).
- Totals: line 99.33%, branch 97.60% (terminal TOTAL row 99%); `--totals` prints PASS for both metrics.
- quicken_helper/controllers/match_excel.py: line 98.80%, branch 96.43%
- quicken_helper/controllers/category_match_session.py: line 100.00%, branch 100.00%
- quicken_helper/controllers/pipeline.py: line 100.00%, branch 100.00%
- quicken_helper/controllers/conversion_pipeline.py: line 100.00%, branch 100.00%
- quicken_helper/sidecar/context.py: line 100.00%, branch 100.00%
- quicken_helper/sidecar/handlers_session.py: line 100.00%, branch 100.00%
- quicken_helper/legacy/qif_writer.py: line 98.33%, branch 96.23%
- quicken_helper/utilities/csv_profiles.py: line 100.00%, branch 100.00%
- quicken_helper/controllers/transfer_guard.py: new file, no pre-change run (judged against the 85% line and 75% branch thresholds).

Scripts created in this task under SCRATCH: `issue-58-coverage.py` (coverage helper), `issue-58-taskcheck.sh` (task check), `issue-58-phasegate.sh` (phase gate), plus the full-run wrappers `issue-58-pyfull.sh` and `issue-58-jestfull.sh`.

## `--table` output (saved as `phase0`)

```text
TOTAL line 99.33% PASS; branch 97.60% PASS
quicken_helper/__init__.py: line 100.00% branch 100.00%
quicken_helper/controllers/__init__.py: line 100.00% branch 100.00%
quicken_helper/controllers/category_match_session.py: line 100.00% branch 100.00%
quicken_helper/controllers/conversion_pipeline.py: line 100.00% branch 100.00%
quicken_helper/controllers/cross_reference_registry.py: line 100.00% branch 100.00%
quicken_helper/controllers/data_session.py: line 100.00% branch 100.00%
quicken_helper/controllers/io_service.py: line 100.00% branch 100.00%
quicken_helper/controllers/match_excel.py: line 98.80% branch 96.43%
quicken_helper/controllers/match_helpers.py: line 100.00% branch 100.00%
quicken_helper/controllers/match_session.py: line 100.00% branch 97.83%
quicken_helper/controllers/pipeline.py: line 100.00% branch 100.00%
quicken_helper/controllers/qif_loader.py: line 100.00% branch 100.00%
quicken_helper/controllers/task_runner.py: line 100.00% branch 100.00%
quicken_helper/controllers/transaction_compare.py: line 98.25% branch 93.75%
quicken_helper/controllers/transaction_filters.py: line 100.00% branch 100.00%
quicken_helper/data_model/__init__.py: line 100.00% branch 100.00%
quicken_helper/data_model/excel/__init__.py: line 100.00% branch 100.00%
quicken_helper/data_model/excel/excel_row.py: line 100.00% branch 100.00%
quicken_helper/data_model/excel/excel_split.py: line 100.00% branch 100.00%
quicken_helper/data_model/excel/excel_transaction.py: line 100.00% branch 100.00%
quicken_helper/data_model/excel/excel_txn_group.py: line 100.00% branch 100.00%
quicken_helper/data_model/interfaces/__init__.py: line 100.00% branch 100.00%
quicken_helper/data_model/interfaces/enum_cleared_status.py: line 100.00% branch 100.00%
quicken_helper/data_model/interfaces/enum_quicken_file_types.py: line 100.00% branch 100.00%
quicken_helper/data_model/interfaces/enum_quicken_section.py: line 100.00% branch 100.00%
quicken_helper/data_model/interfaces/i_account.py: line 100.00% branch 100.00%
quicken_helper/data_model/interfaces/i_category.py: line 100.00% branch 100.00%
quicken_helper/data_model/interfaces/i_comparable.py: line 100.00% branch 100.00%
quicken_helper/data_model/interfaces/i_equatable.py: line 100.00% branch 100.00%
quicken_helper/data_model/interfaces/i_has_emit_qif.py: line 100.00% branch 100.00%
quicken_helper/data_model/interfaces/i_header.py: line 100.00% branch 100.00%
quicken_helper/data_model/interfaces/i_parser_emitter.py: line 100.00% branch 100.00%
quicken_helper/data_model/interfaces/i_quicken_file.py: line 100.00% branch 100.00%
quicken_helper/data_model/interfaces/i_security.py: line 100.00% branch 100.00%
quicken_helper/data_model/interfaces/i_split.py: line 100.00% branch 100.00%
quicken_helper/data_model/interfaces/i_tag.py: line 100.00% branch 100.00%
quicken_helper/data_model/interfaces/i_to_dict.py: line 100.00% branch 100.00%
quicken_helper/data_model/interfaces/i_transaction.py: line 100.00% branch 100.00%
quicken_helper/data_model/q_wrapper/__init__.py: line 100.00% branch 100.00%
quicken_helper/data_model/q_wrapper/q_account.py: line 100.00% branch 100.00%
quicken_helper/data_model/q_wrapper/q_category.py: line 100.00% branch 100.00%
quicken_helper/data_model/q_wrapper/q_file.py: line 100.00% branch 100.00%
quicken_helper/data_model/q_wrapper/q_security.py: line 100.00% branch 100.00%
quicken_helper/data_model/q_wrapper/q_split.py: line 100.00% branch 100.00%
quicken_helper/data_model/q_wrapper/q_tag.py: line 100.00% branch 100.00%
quicken_helper/data_model/q_wrapper/q_transaction.py: line 100.00% branch 100.00%
quicken_helper/data_model/q_wrapper/qif_code.py: line 100.00% branch 100.00%
quicken_helper/data_model/q_wrapper/qif_codes.py: line 100.00% branch 100.00%
quicken_helper/data_model/q_wrapper/qif_header.py: line 100.00% branch 100.00%
quicken_helper/data_model/qif_parsers_emitters/__init__.py: line 100.00% branch 100.00%
quicken_helper/data_model/qif_parsers_emitters/account_parser_emitter.py: line 100.00% branch 100.00%
quicken_helper/data_model/qif_parsers_emitters/category_parser_emitter.py: line 100.00% branch 100.00%
quicken_helper/data_model/qif_parsers_emitters/header_parser_emitter.py: line 100.00% branch 100.00%
quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py: line 98.26% branch 91.53%
quicken_helper/data_model/qif_parsers_emitters/security_parser_emitter.py: line 100.00% branch 100.00%
quicken_helper/data_model/qif_parsers_emitters/split_parser_emitter.py: line 100.00% branch 100.00%
quicken_helper/data_model/qif_parsers_emitters/tag_parser_emitter.py: line 100.00% branch 100.00%
quicken_helper/data_model/qif_parsers_emitters/transaction_parser_emitter.py: line 100.00% branch 100.00%
quicken_helper/legacy/__init__.py: line 100.00% branch 100.00%
quicken_helper/legacy/qdx_probe.py: line 96.43% branch 96.25%
quicken_helper/legacy/qfx_to_txns.py: line 100.00% branch 100.00%
quicken_helper/legacy/qif_item_key.py: line 100.00% branch 100.00%
quicken_helper/legacy/qif_txn_view.py: line 100.00% branch 100.00%
quicken_helper/legacy/qif_writer.py: line 98.33% branch 96.23%
quicken_helper/sidecar/__init__.py: line 100.00% branch 100.00%
quicken_helper/sidecar/__main__.py: line 100.00% branch 100.00%
quicken_helper/sidecar/context.py: line 100.00% branch 100.00%
quicken_helper/sidecar/dispatcher.py: line 100.00% branch 100.00%
quicken_helper/sidecar/framing.py: line 100.00% branch 100.00%
quicken_helper/sidecar/handlers_match.py: line 100.00% branch 100.00%
quicken_helper/sidecar/handlers_session.py: line 100.00% branch 100.00%
quicken_helper/sidecar/payloads.py: line 100.00% branch 100.00%
quicken_helper/sidecar/tasks.py: line 100.00% branch 100.00%
quicken_helper/utilities/__init__.py: line 100.00% branch 100.00%
quicken_helper/utilities/config_logging.py: line 100.00% branch 100.00%
quicken_helper/utilities/converters_collection.py: line 100.00% branch 100.00%
quicken_helper/utilities/converters_scalar.py: line 96.60% branch 94.34%
quicken_helper/utilities/core_util.py: line 98.56% branch 97.14%
quicken_helper/utilities/csv_profiles.py: line 100.00% branch 100.00%
quicken_helper/utilities/data_conversion.py: line 100.00% branch 100.00%
quicken_helper/utilities/developer/__init__.py: line 100.00% branch 100.00%
quicken_helper/utilities/excel_io.py: line 100.00% branch 100.00%
quicken_helper/utilities/progress.py: line 100.00% branch 100.00%
```
