# Pytest Coverage Baseline (Phase 0 baseline)

Timestamp: 2026-12-02T21-53
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov=quicken_helper --cov-branch --cov-report=term-missing; then SCRATCH/issue-32-coverage.py --save phase0, --totals, --table
EXIT_CODE: 0
Output Summary: 562 passed, 0 failed (pytest -n auto through the launcher, integration and golden lanes excluded). Line coverage 3403/4376 = 77.77%; branch coverage 792/1354 = 58.49% (counts from artifacts/python/coverage.json totals; matches the research expectation 3403/4376 and 792/1354). --totals prints FAIL against the 86%/76% margin (expected at Phase 0, not a stop; --totals EXIT_CODE 1). Report saved as SCRATCH/issue-32-cov-phase0.json. Pytest suite duration about 8 seconds (runtime tier CURRENT).

## --totals

```text
Line 3403/4376 = 77.77% (margin 86%): FAIL
Branch 792/1354 = 58.49% (margin 76%): FAIL
FAIL
```

## Per-File Table (--table; reference for AC-9)

```text
quicken_helper/__init__.py | 0/0 | 0/0
quicken_helper/controllers/__init__.py | 0/0 | 0/0
quicken_helper/controllers/category_match_session.py | 51/54 | 14/18
quicken_helper/controllers/data_session.py | 52/52 | 4/4
quicken_helper/controllers/io_service.py | 60/65 | 14/16
quicken_helper/controllers/match_excel.py | 131/171 | 43/64
quicken_helper/controllers/match_helpers.py | 35/37 | 6/6
quicken_helper/controllers/match_session.py | 138/161 | 45/62
quicken_helper/controllers/qif_loader.py | 35/40 | 0/0
quicken_helper/controllers/transaction_compare.py | 55/57 | 14/16
quicken_helper/data_model/__init__.py | 4/4 | 0/0
quicken_helper/data_model/excel/__init__.py | 4/4 | 0/0
quicken_helper/data_model/excel/excel_row.py | 22/22 | 0/0
quicken_helper/data_model/excel/excel_split.py | 19/40 | 0/16
quicken_helper/data_model/excel/excel_transaction.py | 57/90 | 13/38
quicken_helper/data_model/excel/excel_txn_group.py | 11/11 | 0/0
quicken_helper/data_model/interfaces/__init__.py | 17/17 | 0/0
quicken_helper/data_model/interfaces/enum_cleared_status.py | 32/38 | 15/20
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
quicken_helper/data_model/q_wrapper/q_account.py | 34/38 | 4/6
quicken_helper/data_model/q_wrapper/q_category.py | 31/35 | 4/6
quicken_helper/data_model/q_wrapper/q_file.py | 65/106 | 19/36
quicken_helper/data_model/q_wrapper/q_security.py | 21/51 | 1/28
quicken_helper/data_model/q_wrapper/q_split.py | 41/52 | 14/24
quicken_helper/data_model/q_wrapper/q_tag.py | 22/31 | 1/6
quicken_helper/data_model/q_wrapper/q_transaction.py | 60/108 | 7/38
quicken_helper/data_model/q_wrapper/qif_code.py | 14/14 | 2/2
quicken_helper/data_model/q_wrapper/qif_codes.py | 66/66 | 0/0
quicken_helper/data_model/q_wrapper/qif_header.py | 21/25 | 2/4
quicken_helper/data_model/qif_parsers_emitters/__init__.py | 0/0 | 0/0
quicken_helper/data_model/qif_parsers_emitters/account_parser_emitter.py | 2/2 | 0/0
quicken_helper/data_model/qif_parsers_emitters/category_parser_emitter.py | 0/0 | 0/0
quicken_helper/data_model/qif_parsers_emitters/header_parser_emitter.py | 0/0 | 0/0
quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py | 254/269 | 96/112
quicken_helper/data_model/qif_parsers_emitters/security_parser_emitter.py | 0/0 | 0/0
quicken_helper/data_model/qif_parsers_emitters/split_parser_emitter.py | 0/0 | 0/0
quicken_helper/data_model/qif_parsers_emitters/tag_parser_emitter.py | 0/0 | 0/0
quicken_helper/data_model/qif_parsers_emitters/transaction_parser_emitter.py | 0/0 | 0/0
quicken_helper/gui_viewers/__init__.py | 8/10 | 1/2
quicken_helper/gui_viewers/app.py | 52/59 | 1/2
quicken_helper/gui_viewers/category_popout.py | 32/46 | 5/16
quicken_helper/gui_viewers/convert_tab.py | 177/236 | 30/58
quicken_helper/gui_viewers/csv_profiles.py | 8/30 | 0/4
quicken_helper/gui_viewers/helpers.py | 49/171 | 4/78
quicken_helper/gui_viewers/merge_tab.py | 436/490 | 95/118
quicken_helper/gui_viewers/message_box_api.py | 2/2 | 0/0
quicken_helper/gui_viewers/probe_tab.py | 130/130 | 22/22
quicken_helper/gui_viewers/scaling.py | 36/124 | 5/34
quicken_helper/gui_viewers/tk_protocols.py | 33/71 | 0/34
quicken_helper/gui_viewers/utils.py | 14/112 | 0/46
quicken_helper/legacy/__init__.py | 0/0 | 0/0
quicken_helper/legacy/qdx_probe.py | 148/196 | 50/80
quicken_helper/legacy/qfx_to_txns.py | 85/87 | 17/20
quicken_helper/legacy/qif_item_key.py | 8/8 | 0/0
quicken_helper/legacy/qif_txn_view.py | 13/13 | 0/0
quicken_helper/legacy/qif_writer.py | 213/228 | 83/102
quicken_helper/utilities/__init__.py | 4/4 | 0/0
quicken_helper/utilities/config_logging.py | 35/35 | 6/6
quicken_helper/utilities/converters_collection.py | 90/93 | 21/22
quicken_helper/utilities/converters_scalar.py | 164/206 | 87/106
quicken_helper/utilities/core_util.py | 100/151 | 42/76
quicken_helper/utilities/data_conversion.py | 4/5 | 0/0
quicken_helper/utilities/developer/__init__.py | 0/0 | 0/0
quicken_helper/utilities/excel_io.py | 12/13 | 1/2
TOTAL | 3403/4376 | 792/1354
```

## term-missing Rows Used by Later Tasks

```text
quicken_helper\controllers\category_match_session.py                              54      3     18      4    90%   39->38, 70, 72, 77
quicken_helper\controllers\match_helpers.py                                       37      2      6      0    95%   57-58
quicken_helper\controllers\transaction_compare.py                                 57      2     16      2    95%   30, 42
quicken_helper\legacy\qfx_to_txns.py                                              87      2     20      3    95%   63, 68->94, 77
```
