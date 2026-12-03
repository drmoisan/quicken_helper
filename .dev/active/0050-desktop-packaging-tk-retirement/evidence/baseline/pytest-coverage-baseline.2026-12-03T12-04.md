# Pytest Coverage Baseline (Phase 0 baseline)

Timestamp: 2026-12-03T12-04
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests --cov=quicken_helper --cov-branch --cov-report=term-missing --cov-context=test; then poetry run python SCRATCH/issue-50-coverage.py --save phase0 --totals --table --gui-only
EXIT_CODE: 0
Output Summary:
- 1465 passed, 0 failed (pytest -n auto through the launcher; run started 2026-12-03T12-03-39, ended 12-04-00 UTC).
- Repo-wide totals: line 96.04% (PASS), branch 93.50% (PASS); terminal TOTAL row 5426 statements, 215 missed, 1522 branches, 57 partial, 95% combined.
- quicken_helper/controllers/conversion_pipeline.py: line 100.00%, branch 100.00%.
- quicken_helper/controllers/io_service.py: line 100.00%, branch 100.00%.
- quicken_helper/sidecar/__main__.py: line 100.00%, branch 100.00%.
- --gui-only: GUI_ONLY_COUNT 0 (contexts present: 1490 test contexts, 285 under tests/gui_viewers/; no line outside quicken_helper/gui_viewers/ is covered only by a tests/gui_viewers/ context).
- Snapshot saved as SCRATCH/issue-50-saved-phase0.json.

## Helper output (--table, --totals, --gui-only)

```text
SAVED phase0: 92 files
quicken_helper/__init__.py	line 100.00	branch 100.00
quicken_helper/controllers/__init__.py	line 100.00	branch 100.00
quicken_helper/controllers/category_match_session.py	line 100.00	branch 100.00
quicken_helper/controllers/conversion_pipeline.py	line 100.00	branch 100.00
quicken_helper/controllers/cross_reference_registry.py	line 100.00	branch 100.00
quicken_helper/controllers/data_session.py	line 100.00	branch 100.00
quicken_helper/controllers/io_service.py	line 100.00	branch 100.00
quicken_helper/controllers/match_excel.py	line 98.80	branch 96.43
quicken_helper/controllers/match_helpers.py	line 100.00	branch 100.00
quicken_helper/controllers/match_session.py	line 100.00	branch 97.83
quicken_helper/controllers/pipeline.py	line 100.00	branch 100.00
quicken_helper/controllers/qif_loader.py	line 100.00	branch 100.00
quicken_helper/controllers/task_runner.py	line 100.00	branch 100.00
quicken_helper/controllers/transaction_compare.py	line 98.25	branch 93.75
quicken_helper/data_model/__init__.py	line 100.00	branch 100.00
quicken_helper/data_model/excel/__init__.py	line 100.00	branch 100.00
quicken_helper/data_model/excel/excel_row.py	line 100.00	branch 100.00
quicken_helper/data_model/excel/excel_split.py	line 100.00	branch 100.00
quicken_helper/data_model/excel/excel_transaction.py	line 100.00	branch 100.00
quicken_helper/data_model/excel/excel_txn_group.py	line 100.00	branch 100.00
quicken_helper/data_model/interfaces/__init__.py	line 100.00	branch 100.00
quicken_helper/data_model/interfaces/enum_cleared_status.py	line 100.00	branch 100.00
quicken_helper/data_model/interfaces/enum_quicken_file_types.py	line 100.00	branch 100.00
quicken_helper/data_model/interfaces/enum_quicken_section.py	line 100.00	branch 100.00
quicken_helper/data_model/interfaces/i_account.py	line 100.00	branch 100.00
quicken_helper/data_model/interfaces/i_category.py	line 100.00	branch 100.00
quicken_helper/data_model/interfaces/i_comparable.py	line 100.00	branch 100.00
quicken_helper/data_model/interfaces/i_equatable.py	line 100.00	branch 100.00
quicken_helper/data_model/interfaces/i_has_emit_qif.py	line 100.00	branch 100.00
quicken_helper/data_model/interfaces/i_header.py	line 100.00	branch 100.00
quicken_helper/data_model/interfaces/i_parser_emitter.py	line 100.00	branch 100.00
quicken_helper/data_model/interfaces/i_quicken_file.py	line 100.00	branch 100.00
quicken_helper/data_model/interfaces/i_security.py	line 100.00	branch 100.00
quicken_helper/data_model/interfaces/i_split.py	line 100.00	branch 100.00
quicken_helper/data_model/interfaces/i_tag.py	line 100.00	branch 100.00
quicken_helper/data_model/interfaces/i_to_dict.py	line 100.00	branch 100.00
quicken_helper/data_model/interfaces/i_transaction.py	line 100.00	branch 100.00
quicken_helper/data_model/q_wrapper/__init__.py	line 100.00	branch 100.00
quicken_helper/data_model/q_wrapper/q_account.py	line 100.00	branch 100.00
quicken_helper/data_model/q_wrapper/q_category.py	line 100.00	branch 100.00
quicken_helper/data_model/q_wrapper/q_file.py	line 100.00	branch 100.00
quicken_helper/data_model/q_wrapper/q_security.py	line 100.00	branch 100.00
quicken_helper/data_model/q_wrapper/q_split.py	line 100.00	branch 100.00
quicken_helper/data_model/q_wrapper/q_tag.py	line 100.00	branch 100.00
quicken_helper/data_model/q_wrapper/q_transaction.py	line 100.00	branch 100.00
quicken_helper/data_model/q_wrapper/qif_code.py	line 100.00	branch 100.00
quicken_helper/data_model/q_wrapper/qif_codes.py	line 100.00	branch 100.00
quicken_helper/data_model/q_wrapper/qif_header.py	line 100.00	branch 100.00
quicken_helper/data_model/qif_parsers_emitters/__init__.py	line 100.00	branch 100.00
quicken_helper/data_model/qif_parsers_emitters/account_parser_emitter.py	line 100.00	branch 100.00
quicken_helper/data_model/qif_parsers_emitters/category_parser_emitter.py	line 100.00	branch 100.00
quicken_helper/data_model/qif_parsers_emitters/header_parser_emitter.py	line 100.00	branch 100.00
quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py	line 98.26	branch 91.53
quicken_helper/data_model/qif_parsers_emitters/security_parser_emitter.py	line 100.00	branch 100.00
quicken_helper/data_model/qif_parsers_emitters/split_parser_emitter.py	line 100.00	branch 100.00
quicken_helper/data_model/qif_parsers_emitters/tag_parser_emitter.py	line 100.00	branch 100.00
quicken_helper/data_model/qif_parsers_emitters/transaction_parser_emitter.py	line 100.00	branch 100.00
quicken_helper/gui_viewers/__init__.py	line 100.00	branch 100.00
quicken_helper/gui_viewers/app.py	line 88.14	branch 50.00
quicken_helper/gui_viewers/category_popout.py	line 100.00	branch 92.86
quicken_helper/gui_viewers/convert_tab.py	line 87.29	branch 75.86
quicken_helper/gui_viewers/csv_profiles.py	line 100.00	branch 100.00
quicken_helper/gui_viewers/helpers.py	line 100.00	branch 100.00
quicken_helper/gui_viewers/merge_tab.py	line 88.98	branch 80.51
quicken_helper/gui_viewers/message_box_api.py	line 100.00	branch 100.00
quicken_helper/gui_viewers/probe_tab.py	line 100.00	branch 100.00
quicken_helper/gui_viewers/scaling.py	line 22.58	branch 8.82
quicken_helper/gui_viewers/tk_protocols.py	line 100.00	branch 100.00
quicken_helper/legacy/__init__.py	line 100.00	branch 100.00
quicken_helper/legacy/qdx_probe.py	line 96.43	branch 96.25
quicken_helper/legacy/qfx_to_txns.py	line 100.00	branch 100.00
quicken_helper/legacy/qif_item_key.py	line 100.00	branch 100.00
quicken_helper/legacy/qif_txn_view.py	line 100.00	branch 100.00
quicken_helper/legacy/qif_writer.py	line 98.33	branch 96.23
quicken_helper/sidecar/__init__.py	line 100.00	branch 100.00
quicken_helper/sidecar/__main__.py	line 100.00	branch 100.00
quicken_helper/sidecar/context.py	line 100.00	branch 100.00
quicken_helper/sidecar/dispatcher.py	line 100.00	branch 100.00
quicken_helper/sidecar/framing.py	line 100.00	branch 100.00
quicken_helper/sidecar/handlers_match.py	line 100.00	branch 100.00
quicken_helper/sidecar/handlers_session.py	line 100.00	branch 100.00
quicken_helper/sidecar/payloads.py	line 100.00	branch 100.00
quicken_helper/sidecar/tasks.py	line 100.00	branch 100.00
quicken_helper/utilities/__init__.py	line 100.00	branch 100.00
quicken_helper/utilities/config_logging.py	line 100.00	branch 100.00
quicken_helper/utilities/converters_collection.py	line 100.00	branch 100.00
quicken_helper/utilities/converters_scalar.py	line 96.60	branch 94.34
quicken_helper/utilities/core_util.py	line 98.56	branch 97.14
quicken_helper/utilities/data_conversion.py	line 100.00	branch 100.00
quicken_helper/utilities/developer/__init__.py	line 100.00	branch 100.00
quicken_helper/utilities/excel_io.py	line 100.00	branch 100.00
quicken_helper/utilities/progress.py	line 100.00	branch 100.00
TOTAL line 96.04 PASS
TOTAL branch 93.50 PASS
GUI_ONLY_COUNT 0
```
