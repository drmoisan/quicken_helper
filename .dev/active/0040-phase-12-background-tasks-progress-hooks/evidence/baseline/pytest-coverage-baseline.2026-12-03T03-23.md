# Pytest Coverage Baseline — Issue #40 [P0-T5]

Timestamp: 2026-12-03T03-23
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/ --cov=quicken_helper --cov-branch --cov-report=term-missing; then env -u VIRTUAL_ENV poetry run python SCRATCH/issue-40-coverage.py --save phase0, --totals, --table
EXIT_CODE: 0
Output Summary:
- 941 passed, 0 failed (one `pytest -n auto` launcher run; no queue timeout; 9 seconds).
- Repository totals: line 4082/4326 = 94.36%; branch 1215/1328 = 91.49% (`--totals` PASS).
- `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py`: line 273/278 = 98.20%; branch 108/118 = 91.53%; missing lines 486, 490, 492, 496, 537; missing branches 348->338, 408->396, 435->425, 485->486, 491->492, 536->537, 547->535, 551->535, 565->535, 613->612.
- `quicken_helper/controllers/qif_loader.py`: line 40/40 = 100.00%; branch 0/0 = 100.00%; none missing.
- `quicken_helper/controllers/data_session.py`: line 52/52 = 100.00%; branch 4/4 = 100.00%; none missing.
- `quicken_helper/controllers/match_excel.py`: line 155/157 = 98.73%; branch 54/56 = 96.43%; missing lines 427, 428; missing branches 61->65, 63->62.
- `quicken_helper/controllers/match_session.py`: line 150/150 = 100.00%; branch 43/44 = 97.73%; missing branch 437->439 (in `nonmatch_reason`).
- `quicken_helper/utilities/progress.py` and `quicken_helper/controllers/task_runner.py` do not exist yet and have no pre-change run; they are judged against the thresholds.
- Saved report: `SCRATCH/issue-40-cov-phase0.json`.

## `--table` output

```text
quicken_helper/__init__.py | 0/0 | 0/0
quicken_helper/controllers/__init__.py | 0/0 | 0/0
quicken_helper/controllers/category_match_session.py | 58/58 | 14/14
quicken_helper/controllers/cross_reference_registry.py | 63/63 | 24/24
quicken_helper/controllers/data_session.py | 52/52 | 4/4
quicken_helper/controllers/io_service.py | 65/65 | 16/16
quicken_helper/controllers/match_excel.py | 155/157 | 54/56
quicken_helper/controllers/match_helpers.py | 37/37 | 6/6
quicken_helper/controllers/match_session.py | 150/150 | 43/44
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
quicken_helper/data_model/q_wrapper/q_account.py | 45/45 | 12/12
quicken_helper/data_model/q_wrapper/q_category.py | 35/35 | 6/6
quicken_helper/data_model/q_wrapper/q_file.py | 106/106 | 36/36
quicken_helper/data_model/q_wrapper/q_security.py | 51/51 | 28/28
quicken_helper/data_model/q_wrapper/q_split.py | 52/52 | 24/24
quicken_helper/data_model/q_wrapper/q_tag.py | 31/31 | 6/6
quicken_helper/data_model/q_wrapper/q_transaction.py | 115/115 | 56/56
quicken_helper/data_model/q_wrapper/qif_code.py | 14/14 | 2/2
quicken_helper/data_model/q_wrapper/qif_codes.py | 66/66 | 0/0
quicken_helper/data_model/q_wrapper/qif_header.py | 25/25 | 4/4
quicken_helper/data_model/qif_parsers_emitters/__init__.py | 0/0 | 0/0
quicken_helper/data_model/qif_parsers_emitters/account_parser_emitter.py | 2/2 | 0/0
quicken_helper/data_model/qif_parsers_emitters/category_parser_emitter.py | 0/0 | 0/0
quicken_helper/data_model/qif_parsers_emitters/header_parser_emitter.py | 0/0 | 0/0
quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py | 273/278 | 108/118
quicken_helper/data_model/qif_parsers_emitters/security_parser_emitter.py | 0/0 | 0/0
quicken_helper/data_model/qif_parsers_emitters/split_parser_emitter.py | 0/0 | 0/0
quicken_helper/data_model/qif_parsers_emitters/tag_parser_emitter.py | 0/0 | 0/0
quicken_helper/data_model/qif_parsers_emitters/transaction_parser_emitter.py | 0/0 | 0/0
quicken_helper/gui_viewers/__init__.py | 10/10 | 2/2
quicken_helper/gui_viewers/app.py | 52/59 | 1/2
quicken_helper/gui_viewers/category_popout.py | 43/43 | 13/14
quicken_helper/gui_viewers/convert_tab.py | 177/236 | 30/58
quicken_helper/gui_viewers/csv_profiles.py | 30/30 | 4/4
quicken_helper/gui_viewers/helpers.py | 172/172 | 78/78
quicken_helper/gui_viewers/merge_tab.py | 436/490 | 95/118
quicken_helper/gui_viewers/message_box_api.py | 2/2 | 0/0
quicken_helper/gui_viewers/probe_tab.py | 130/130 | 22/22
quicken_helper/gui_viewers/scaling.py | 28/124 | 3/34
quicken_helper/gui_viewers/tk_protocols.py | 71/71 | 34/34
quicken_helper/legacy/__init__.py | 0/0 | 0/0
quicken_helper/legacy/qdx_probe.py | 189/196 | 77/80
quicken_helper/legacy/qfx_to_txns.py | 87/87 | 20/20
quicken_helper/legacy/qif_item_key.py | 8/8 | 0/0
quicken_helper/legacy/qif_txn_view.py | 13/13 | 0/0
quicken_helper/legacy/qif_writer.py | 235/239 | 102/106
quicken_helper/utilities/__init__.py | 4/4 | 0/0
quicken_helper/utilities/config_logging.py | 35/35 | 6/6
quicken_helper/utilities/converters_collection.py | 93/93 | 22/22
quicken_helper/utilities/converters_scalar.py | 199/206 | 100/106
quicken_helper/utilities/core_util.py | 137/139 | 68/70
quicken_helper/utilities/data_conversion.py | 5/5 | 0/0
quicken_helper/utilities/developer/__init__.py | 0/0 | 0/0
quicken_helper/utilities/excel_io.py | 13/13 | 2/2
TOTAL | 4082/4326 | 1215/1328
```
