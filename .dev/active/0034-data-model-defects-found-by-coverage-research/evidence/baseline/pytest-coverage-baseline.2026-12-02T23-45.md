# Pytest Coverage Baseline (Phase 0 baseline, [P0-T5])

Timestamp: 2026-12-02T23-44
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov=quicken_helper --cov-branch --cov-report=term-missing; then env -u VIRTUAL_ENV poetry run python SCRATCH/issue-34-coverage.py --save phase0, --totals, --files, --table
EXIT_CODE: 0
Pass type: full
Tier: CURRENT
Duration seconds: 11
Output Summary:
- pytest: 832 passed, 0 failed (pytest -n auto through the launcher; integration and golden lanes excluded). Queue timeouts: 0.
- Repository totals: line 4021/4376 = 91.89% (PASS, min 85%); branch 1187/1354 = 87.67% (PASS, min 75%).
- In-scope files (line | branch):
  - quicken_helper/controllers/match_excel.py: 169/171 = 98.83% | 62/64 = 96.88%
  - quicken_helper/data_model/excel/excel_transaction.py: 90/90 = 100.00% | 38/38 = 100.00%
  - quicken_helper/data_model/q_wrapper/q_account.py: 38/38 = 100.00% | 6/6 = 100.00%
  - quicken_helper/data_model/q_wrapper/q_transaction.py: 108/108 = 100.00% | 38/38 = 100.00%
  - quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py: 261/269 = 97.03% | 102/112 = 91.07%
  - quicken_helper/gui_viewers/category_popout.py: 46/46 = 100.00% | 15/16 = 93.75%
  - quicken_helper/gui_viewers/helpers.py: 171/171 = 100.00% | 78/78 = 100.00%
  - quicken_helper/utilities/core_util.py: 132/151 = 87.42% | 67/76 = 88.16% (matches the research expectation 132/151)
  - quicken_helper/gui_viewers/utils.py (to be deleted): 14/112 = 12.50% | 0/46 = 0.00% (matches the research expectation 14/112)
- Saved report: SCRATCH/issue-34-cov-phase0.json.

## --table output

```text
quicken_helper/__init__.py | 0/0 | 0/0
quicken_helper/controllers/__init__.py | 0/0 | 0/0
quicken_helper/controllers/category_match_session.py | 54/54 | 18/18
quicken_helper/controllers/data_session.py | 52/52 | 4/4
quicken_helper/controllers/io_service.py | 65/65 | 16/16
quicken_helper/controllers/match_excel.py | 169/171 | 62/64
quicken_helper/controllers/match_helpers.py | 37/37 | 6/6
quicken_helper/controllers/match_session.py | 160/161 | 59/62
quicken_helper/controllers/qif_loader.py | 40/40 | 0/0
quicken_helper/controllers/transaction_compare.py | 56/57 | 15/16
quicken_helper/data_model/__init__.py | 4/4 | 0/0
quicken_helper/data_model/excel/__init__.py | 4/4 | 0/0
quicken_helper/data_model/excel/excel_row.py | 22/22 | 0/0
quicken_helper/data_model/excel/excel_split.py | 40/40 | 16/16
quicken_helper/data_model/excel/excel_transaction.py | 90/90 | 38/38
quicken_helper/data_model/excel/excel_txn_group.py | 11/11 | 0/0
quicken_helper/data_model/interfaces/__init__.py | 17/17 | 0/0
quicken_helper/data_model/interfaces/enum_cleared_status.py | 38/38 | 20/20
quicken_helper/data_model/interfaces/enum_quicken_file_types.py | 7/7 | 0/0
quicken_helper/data_model/interfaces/enum_quicken_section.py | 26/26 | 4/4
quicken_helper/data_model/interfaces/i_account.py | 16/16 | 0/0
quicken_helper/data_model/interfaces/i_category.py | 14/14 | 0/0
quicken_helper/data_model/interfaces/i_comparable.py | 6/6 | 0/0
quicken_helper/data_model/interfaces/i_equatable.py | 4/4 | 0/0
quicken_helper/data_model/interfaces/i_has_emit_qif.py | 7/7 | 0/0
quicken_helper/data_model/interfaces/i_header.py | 10/10 | 0/0
quicken_helper/data_model/interfaces/i_parser_emitter.py | 11/11 | 0/0
quicken_helper/data_model/interfaces/i_quicken_file.py | 18/18 | 0/0
quicken_helper/data_model/interfaces/i_security.py | 13/13 | 0/0
quicken_helper/data_model/interfaces/i_split.py | 12/12 | 0/0
quicken_helper/data_model/interfaces/i_tag.py | 11/11 | 0/0
quicken_helper/data_model/interfaces/i_to_dict.py | 5/5 | 0/0
quicken_helper/data_model/interfaces/i_transaction.py | 26/26 | 0/0
quicken_helper/data_model/q_wrapper/__init__.py | 10/10 | 0/0
quicken_helper/data_model/q_wrapper/q_account.py | 38/38 | 6/6
quicken_helper/data_model/q_wrapper/q_category.py | 35/35 | 6/6
quicken_helper/data_model/q_wrapper/q_file.py | 106/106 | 36/36
quicken_helper/data_model/q_wrapper/q_security.py | 51/51 | 28/28
quicken_helper/data_model/q_wrapper/q_split.py | 52/52 | 23/24
quicken_helper/data_model/q_wrapper/q_tag.py | 31/31 | 6/6
quicken_helper/data_model/q_wrapper/q_transaction.py | 108/108 | 38/38
quicken_helper/data_model/q_wrapper/qif_code.py | 14/14 | 2/2
quicken_helper/data_model/q_wrapper/qif_codes.py | 66/66 | 0/0
quicken_helper/data_model/q_wrapper/qif_header.py | 25/25 | 4/4
quicken_helper/data_model/qif_parsers_emitters/__init__.py | 0/0 | 0/0
quicken_helper/data_model/qif_parsers_emitters/account_parser_emitter.py | 2/2 | 0/0
quicken_helper/data_model/qif_parsers_emitters/category_parser_emitter.py | 0/0 | 0/0
quicken_helper/data_model/qif_parsers_emitters/header_parser_emitter.py | 0/0 | 0/0
quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py | 261/269 | 102/112
quicken_helper/data_model/qif_parsers_emitters/security_parser_emitter.py | 0/0 | 0/0
quicken_helper/data_model/qif_parsers_emitters/split_parser_emitter.py | 0/0 | 0/0
quicken_helper/data_model/qif_parsers_emitters/tag_parser_emitter.py | 0/0 | 0/0
quicken_helper/data_model/qif_parsers_emitters/transaction_parser_emitter.py | 0/0 | 0/0
quicken_helper/gui_viewers/__init__.py | 10/10 | 2/2
quicken_helper/gui_viewers/app.py | 52/59 | 1/2
quicken_helper/gui_viewers/category_popout.py | 46/46 | 15/16
quicken_helper/gui_viewers/convert_tab.py | 177/236 | 30/58
quicken_helper/gui_viewers/csv_profiles.py | 30/30 | 4/4
quicken_helper/gui_viewers/helpers.py | 171/171 | 78/78
quicken_helper/gui_viewers/merge_tab.py | 436/490 | 95/118
quicken_helper/gui_viewers/message_box_api.py | 2/2 | 0/0
quicken_helper/gui_viewers/probe_tab.py | 130/130 | 22/22
quicken_helper/gui_viewers/scaling.py | 36/124 | 5/34
quicken_helper/gui_viewers/tk_protocols.py | 71/71 | 34/34
quicken_helper/gui_viewers/utils.py | 14/112 | 0/46
quicken_helper/legacy/__init__.py | 0/0 | 0/0
quicken_helper/legacy/qdx_probe.py | 189/196 | 77/80
quicken_helper/legacy/qfx_to_txns.py | 87/87 | 20/20
quicken_helper/legacy/qif_item_key.py | 8/8 | 0/0
quicken_helper/legacy/qif_txn_view.py | 13/13 | 0/0
quicken_helper/legacy/qif_writer.py | 224/228 | 98/102
quicken_helper/utilities/__init__.py | 4/4 | 0/0
quicken_helper/utilities/config_logging.py | 35/35 | 6/6
quicken_helper/utilities/converters_collection.py | 93/93 | 22/22
quicken_helper/utilities/converters_scalar.py | 199/206 | 100/106
quicken_helper/utilities/core_util.py | 132/151 | 67/76
quicken_helper/utilities/data_conversion.py | 5/5 | 0/0
quicken_helper/utilities/developer/__init__.py | 0/0 | 0/0
quicken_helper/utilities/excel_io.py | 13/13 | 2/2
TOTAL | 4021/4376 | 1187/1354
```
