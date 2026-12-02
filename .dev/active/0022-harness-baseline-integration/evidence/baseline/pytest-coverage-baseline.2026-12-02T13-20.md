# Pytest Coverage Baseline (Phase 0 baseline)

Timestamp: 2026-12-02T13-20
Task: [P0-T5] (second attempt after the recorded deviation `evidence/other/deviation-logs-directory.2026-12-02T13-19.md`; the first attempt `pytest-coverage-baseline.2026-12-02T13-17.md` is kept unchanged)
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov --cov-branch --cov-report=term-missing
EXIT_CODE: 0
Output Summary:
- Run started 2026-12-02T13-19 UTC; duration 7 seconds; 24 xdist workers; configfile `pyproject.toml`.
- Result line: `417 passed in 5.25s`. Passed: 417. Failed: 0. Skipped: 0. Errors: 0.
- Reports written: `artifacts/python/coverage.json` and `artifacts/python/lcov.info`.
- Repo-wide (read with `SCRATCH/issue-22-coverage-summary.py` from `artifacts/python/coverage.json`): lines 2789/4338 = 64.29%; branches 594/1346 = 44.13%.
- Per-file table (line %, branch %; `n/a` = no statements or no branches):

| File | Line % | Branch % |
|---|---|---|
| quicken_helper/__init__.py | n/a | n/a |
| quicken_helper/controllers/__init__.py | n/a | n/a |
| quicken_helper/controllers/category_match_session.py | 94.44 | 77.78 |
| quicken_helper/controllers/data_session.py | 58.18 | 0.00 |
| quicken_helper/controllers/io_service.py | 96.92 | 87.50 |
| quicken_helper/controllers/match_excel.py | 76.61 | 67.19 |
| quicken_helper/controllers/match_helpers.py | 94.59 | 100.00 |
| quicken_helper/controllers/match_session.py | 85.71 | 72.58 |
| quicken_helper/controllers/qif_loader.py | 87.50 | n/a |
| quicken_helper/controllers/transaction_compare.py | 96.49 | 87.50 |
| quicken_helper/data_model/__init__.py | 100.00 | n/a |
| quicken_helper/data_model/excel/__init__.py | 100.00 | n/a |
| quicken_helper/data_model/excel/excel_row.py | 100.00 | n/a |
| quicken_helper/data_model/excel/excel_split.py | 47.50 | 0.00 |
| quicken_helper/data_model/excel/excel_transaction.py | 63.33 | 34.21 |
| quicken_helper/data_model/excel/excel_txn_group.py | 100.00 | n/a |
| quicken_helper/data_model/interfaces/__init__.py | 100.00 | n/a |
| quicken_helper/data_model/interfaces/enum_cleared_status.py | 84.21 | 75.00 |
| quicken_helper/data_model/interfaces/enum_quicken_file_types.py | 100.00 | n/a |
| quicken_helper/data_model/interfaces/enum_quicken_section.py | 100.00 | 100.00 |
| quicken_helper/data_model/interfaces/i_account.py | 100.00 | n/a |
| quicken_helper/data_model/interfaces/i_category.py | 100.00 | n/a |
| quicken_helper/data_model/interfaces/i_comparable.py | 100.00 | n/a |
| quicken_helper/data_model/interfaces/i_equatable.py | 100.00 | n/a |
| quicken_helper/data_model/interfaces/i_has_emit_qif.py | 100.00 | n/a |
| quicken_helper/data_model/interfaces/i_header.py | 100.00 | n/a |
| quicken_helper/data_model/interfaces/i_parser_emitter.py | 100.00 | n/a |
| quicken_helper/data_model/interfaces/i_quicken_file.py | 100.00 | n/a |
| quicken_helper/data_model/interfaces/i_security.py | 100.00 | n/a |
| quicken_helper/data_model/interfaces/i_split.py | 100.00 | n/a |
| quicken_helper/data_model/interfaces/i_tag.py | 100.00 | n/a |
| quicken_helper/data_model/interfaces/i_to_dict.py | 100.00 | n/a |
| quicken_helper/data_model/interfaces/i_transaction.py | 100.00 | n/a |
| quicken_helper/data_model/q_wrapper/__init__.py | 100.00 | n/a |
| quicken_helper/data_model/q_wrapper/q_account.py | 89.47 | 66.67 |
| quicken_helper/data_model/q_wrapper/q_category.py | 88.57 | 66.67 |
| quicken_helper/data_model/q_wrapper/q_file.py | 61.32 | 52.78 |
| quicken_helper/data_model/q_wrapper/q_security.py | 41.18 | 3.57 |
| quicken_helper/data_model/q_wrapper/q_split.py | 78.85 | 58.33 |
| quicken_helper/data_model/q_wrapper/q_tag.py | 58.06 | 0.00 |
| quicken_helper/data_model/q_wrapper/q_transaction.py | 55.56 | 18.42 |
| quicken_helper/data_model/q_wrapper/qif_code.py | 100.00 | 100.00 |
| quicken_helper/data_model/q_wrapper/qif_codes.py | 100.00 | n/a |
| quicken_helper/data_model/q_wrapper/qif_header.py | 84.00 | 50.00 |
| quicken_helper/data_model/qif_parsers_emitters/__init__.py | n/a | n/a |
| quicken_helper/data_model/qif_parsers_emitters/account_parser_emitter.py | 0.00 | n/a |
| quicken_helper/data_model/qif_parsers_emitters/category_parser_emitter.py | n/a | n/a |
| quicken_helper/data_model/qif_parsers_emitters/header_parser_emitter.py | n/a | n/a |
| quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py | 15.07 | 0.00 |
| quicken_helper/data_model/qif_parsers_emitters/security_parser_emitter.py | n/a | n/a |
| quicken_helper/data_model/qif_parsers_emitters/split_parser_emitter.py | n/a | n/a |
| quicken_helper/data_model/qif_parsers_emitters/tag_parser_emitter.py | n/a | n/a |
| quicken_helper/data_model/qif_parsers_emitters/transaction_parser_emitter.py | n/a | n/a |
| quicken_helper/gui_viewers/__init__.py | 80.00 | 50.00 |
| quicken_helper/gui_viewers/app.py | 85.96 | 50.00 |
| quicken_helper/gui_viewers/category_popout.py | 69.57 | 31.25 |
| quicken_helper/gui_viewers/convert_tab.py | 74.35 | 46.43 |
| quicken_helper/gui_viewers/csv_profiles.py | 30.00 | 0.00 |
| quicken_helper/gui_viewers/helpers.py | 15.79 | 0.00 |
| quicken_helper/gui_viewers/merge_tab.py | 58.82 | 30.51 |
| quicken_helper/gui_viewers/message_box_api.py | 100.00 | n/a |
| quicken_helper/gui_viewers/probe_tab.py | 19.55 | 0.00 |
| quicken_helper/gui_viewers/scaling.py | 29.03 | 14.71 |
| quicken_helper/gui_viewers/tk_protocols.py | 0.00 | 0.00 |
| quicken_helper/gui_viewers/utils.py | 0.00 | 0.00 |
| quicken_helper/legacy/__init__.py | n/a | n/a |
| quicken_helper/legacy/qdx_probe.py | 74.74 | 62.50 |
| quicken_helper/legacy/qfx_to_txns.py | 94.12 | 80.00 |
| quicken_helper/legacy/qif_item_key.py | 100.00 | n/a |
| quicken_helper/legacy/qif_txn_view.py | 100.00 | n/a |
| quicken_helper/legacy/qif_writer.py | 93.42 | 81.37 |
| quicken_helper/utilities/__init__.py | 100.00 | n/a |
| quicken_helper/utilities/config_logging.py | 100.00 | n/a |
| quicken_helper/utilities/converters_collection.py | 96.77 | 95.45 |
| quicken_helper/utilities/converters_scalar.py | 79.61 | 82.08 |
| quicken_helper/utilities/core_util.py | 64.90 | 53.95 |
| quicken_helper/utilities/data_conversion.py | 0.00 | n/a |
| quicken_helper/utilities/developer/__init__.py | n/a | n/a |
| quicken_helper/utilities/excel_io.py | 92.31 | 50.00 |
