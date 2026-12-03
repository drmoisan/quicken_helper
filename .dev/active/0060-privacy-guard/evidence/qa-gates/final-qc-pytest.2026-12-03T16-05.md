# final-qc-pytest

Timestamp: 2026-12-03T16-05
Command: sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov=quicken_helper --cov=scripts --cov-branch --cov-report=term-missing --cov-report=json:artifacts/python/coverage.json; issue-60-coverage.py --save final; --totals; --table
EXIT_CODE: 0
Output Summary: Pass type: full
Tier: CURRENT
Restart reason: none (first pass)
Trigger files: none
Duration seconds: 10
Result: 1589 passed, 0 failed (Phase 0: 1375 passed). Totals: line 99.38% PASS (min 85%), branch 97.75% PASS (min 75%); Phase 0 line 99.34%, branch 97.62%. scripts/privacy: baseline 100/100, check_private_data 99.19/96.67, rules 100/100, sources 100/100.

## Output (fpy-pytest, last 40 lines, sanitized)

```text
quicken_helper\data_model\qif_parsers_emitters\security_parser_emitter.py          0      0      0      0   100%
quicken_helper\data_model\qif_parsers_emitters\split_parser_emitter.py             0      0      0      0   100%
quicken_helper\data_model\qif_parsers_emitters\tag_parser_emitter.py               0      0      0      0   100%
quicken_helper\data_model\qif_parsers_emitters\transaction_parser_emitter.py       0      0      0      0   100%
quicken_helper\legacy\__init__.py                                                  0      0      0      0   100%
quicken_helper\legacy\qdx_probe.py                                               196      7     80      3    96%   33-34, 171-172, 203-204, 299->297, 366->exit, 371
quicken_helper\legacy\qfx_to_txns.py                                              87      0     20      0   100%
quicken_helper\legacy\qif_item_key.py                                              8      0      0      0   100%
quicken_helper\legacy\qif_txn_view.py                                             13      0      0      0   100%
quicken_helper\legacy\qif_writer.py                                              243      4    110      4    98%   142, 183, 186, 188
quicken_helper\sidecar\__init__.py                                                 4      0      0      0   100%
quicken_helper\sidecar\__main__.py                                                59      0     10      0   100%
quicken_helper\sidecar\context.py                                                 77      0      8      0   100%
quicken_helper\sidecar\dispatcher.py                                              93      0     24      0   100%
quicken_helper\sidecar\framing.py                                                 86      0     10      0   100%
quicken_helper\sidecar\handlers_match.py                                          88      0      8      0   100%
quicken_helper\sidecar\handlers_session.py                                        74      0      8      0   100%
quicken_helper\sidecar\payloads.py                                               178      0     40      0   100%
quicken_helper\sidecar\tasks.py                                                  129      0     30      0   100%
quicken_helper\utilities\__init__.py                                               4      0      0      0   100%
quicken_helper\utilities\config_logging.py                                        35      0      6      0   100%
quicken_helper\utilities\converters_collection.py                                 93      0     22      0   100%
quicken_helper\utilities\converters_scalar.py                                    206      7    106      4    96%   147, 338-342, 369, 381-382, 383->389
quicken_helper\utilities\core_util.py                                            139      2     70      2    98%   141, 144
quicken_helper\utilities\csv_profiles.py                                          30      0      4      0   100%
quicken_helper\utilities\data_conversion.py                                        5      0      0      0   100%
quicken_helper\utilities\developer\__init__.py                                     0      0      0      0   100%
quicken_helper\utilities\excel_io.py                                              13      0      2      0   100%
quicken_helper\utilities\progress.py                                              27      0      4      0   100%
scripts\__init__.py                                                                0      0      0      0   100%
scripts\privacy\__init__.py                                                        0      0      0      0   100%
scripts\privacy\baseline.py                                                       79      0     24      0   100%
scripts\privacy\check_private_data.py                                            124      1     30      1    99%   405
scripts\privacy\rules.py                                                         184      0     40      0   100%
scripts\privacy\sources.py                                                        99      0     24      0   100%
--------------------------------------------------------------------------------------------------------------------------
TOTAL                                                                           4699     29   1336     28    99%
Coverage JSON written to file artifacts/python/coverage.json
Coverage LCOV written to file artifacts/python/lcov.info
============================ 1589 passed in 7.74s =============================
```

saved 90 files as final (py)
PASS total line 99.38% (min 85%)
PASS total branch 97.75% (min 75%)
file                                                                    stmts   line%   brs  branch%
quicken_helper/__init__.py                                                  0  100.00     0   100.00
quicken_helper/controllers/__init__.py                                      0  100.00     0   100.00
quicken_helper/controllers/category_match_session.py                       60  100.00    14   100.00
quicken_helper/controllers/conversion_pipeline.py                          93  100.00    16   100.00
quicken_helper/controllers/cross_reference_registry.py                     63  100.00    24   100.00
quicken_helper/controllers/data_session.py                                 53  100.00     4   100.00
quicken_helper/controllers/io_service.py                                   65  100.00    16   100.00
quicken_helper/controllers/match_excel.py                                 173   98.84    58    96.55
quicken_helper/controllers/match_helpers.py                                37  100.00     6   100.00
quicken_helper/controllers/match_session.py                               161  100.00    46    97.83
quicken_helper/controllers/pipeline.py                                    100  100.00    28   100.00
quicken_helper/controllers/qif_loader.py                                   43  100.00     0   100.00
quicken_helper/controllers/task_runner.py                                  61  100.00     8   100.00
quicken_helper/controllers/transaction_compare.py                          57   98.25    16    93.75
quicken_helper/controllers/transaction_filters.py                          96  100.00    48   100.00
quicken_helper/controllers/transfer_guard.py                               10  100.00     2   100.00
quicken_helper/data_model/__init__.py                                       4  100.00     0   100.00
quicken_helper/data_model/excel/__init__.py                                 4  100.00     0   100.00
quicken_helper/data_model/excel/excel_row.py                               22  100.00     0   100.00
quicken_helper/data_model/excel/excel_split.py                             40  100.00    16   100.00
quicken_helper/data_model/excel/excel_transaction.py                       93  100.00    38   100.00
quicken_helper/data_model/excel/excel_txn_group.py                         11  100.00     0   100.00
quicken_helper/data_model/interfaces/__init__.py                           17  100.00     0   100.00
quicken_helper/data_model/interfaces/enum_cleared_status.py                38  100.00    20   100.00
quicken_helper/data_model/interfaces/enum_quicken_file_types.py             7  100.00     0   100.00
quicken_helper/data_model/interfaces/enum_quicken_section.py               26  100.00     4   100.00
quicken_helper/data_model/interfaces/i_account.py                          16  100.00     0   100.00
quicken_helper/data_model/interfaces/i_category.py                         14  100.00     0   100.00
quicken_helper/data_model/interfaces/i_comparable.py                        6  100.00     0   100.00
quicken_helper/data_model/interfaces/i_equatable.py                         4  100.00     0   100.00
quicken_helper/data_model/interfaces/i_has_emit_qif.py                      7  100.00     0   100.00
quicken_helper/data_model/interfaces/i_header.py                           10  100.00     0   100.00
quicken_helper/data_model/interfaces/i_parser_emitter.py                   11  100.00     0   100.00
quicken_helper/data_model/interfaces/i_quicken_file.py                     18  100.00     0   100.00
quicken_helper/data_model/interfaces/i_security.py                         13  100.00     0   100.00
quicken_helper/data_model/interfaces/i_split.py                            12  100.00     0   100.00
quicken_helper/data_model/interfaces/i_tag.py                              11  100.00     0   100.00
quicken_helper/data_model/interfaces/i_to_dict.py                           5  100.00     0   100.00
quicken_helper/data_model/interfaces/i_transaction.py                      26  100.00     0   100.00
quicken_helper/data_model/q_wrapper/__init__.py                            10  100.00     0   100.00
quicken_helper/data_model/q_wrapper/q_account.py                           45  100.00    12   100.00
quicken_helper/data_model/q_wrapper/q_category.py                          35  100.00     6   100.00
quicken_helper/data_model/q_wrapper/q_file.py                             106  100.00    36   100.00
quicken_helper/data_model/q_wrapper/q_security.py                          51  100.00    28   100.00
quicken_helper/data_model/q_wrapper/q_split.py                             52  100.00    24   100.00
quicken_helper/data_model/q_wrapper/q_tag.py                               31  100.00     6   100.00
quicken_helper/data_model/q_wrapper/q_transaction.py                      115  100.00    56   100.00
quicken_helper/data_model/q_wrapper/qif_code.py                            14  100.00     2   100.00
quicken_helper/data_model/q_wrapper/qif_codes.py                           66  100.00     0   100.00
quicken_helper/data_model/q_wrapper/qif_header.py                          25  100.00     4   100.00
quicken_helper/data_model/qif_parsers_emitters/__init__.py                  0  100.00     0   100.00
quicken_helper/data_model/qif_parsers_emitters/account_parser_emitter.py      2  100.00     0   100.00
quicken_helper/data_model/qif_parsers_emitters/category_parser_emitter.py      0  100.00     0   100.00
quicken_helper/data_model/qif_parsers_emitters/header_parser_emitter.py      0  100.00     0   100.00
quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py    287   98.26   118    91.53
quicken_helper/data_model/qif_parsers_emitters/security_parser_emitter.py      0  100.00     0   100.00
quicken_helper/data_model/qif_parsers_emitters/split_parser_emitter.py      0  100.00     0   100.00
quicken_helper/data_model/qif_parsers_emitters/tag_parser_emitter.py        0  100.00     0   100.00
quicken_helper/data_model/qif_parsers_emitters/transaction_parser_emitter.py      0  100.00     0   100.00
quicken_helper/legacy/__init__.py                                           0  100.00     0   100.00
quicken_helper/legacy/qdx_probe.py                                        196   96.43    80    96.25
quicken_helper/legacy/qfx_to_txns.py                                       87  100.00    20   100.00
quicken_helper/legacy/qif_item_key.py                                       8  100.00     0   100.00
quicken_helper/legacy/qif_txn_view.py                                      13  100.00     0   100.00
quicken_helper/legacy/qif_writer.py                                       243   98.35   110    96.36
quicken_helper/sidecar/__init__.py                                          4  100.00     0   100.00
quicken_helper/sidecar/__main__.py                                         59  100.00    10   100.00
quicken_helper/sidecar/context.py                                          77  100.00     8   100.00
quicken_helper/sidecar/dispatcher.py                                       93  100.00    24   100.00
quicken_helper/sidecar/framing.py                                          86  100.00    10   100.00
quicken_helper/sidecar/handlers_match.py                                   88  100.00     8   100.00
quicken_helper/sidecar/handlers_session.py                                 74  100.00     8   100.00
quicken_helper/sidecar/payloads.py                                        178  100.00    40   100.00
quicken_helper/sidecar/tasks.py                                           129  100.00    30   100.00
quicken_helper/utilities/__init__.py                                        4  100.00     0   100.00
quicken_helper/utilities/config_logging.py                                 35  100.00     6   100.00
quicken_helper/utilities/converters_collection.py                          93  100.00    22   100.00
quicken_helper/utilities/converters_scalar.py                             206   96.60   106    94.34
quicken_helper/utilities/core_util.py                                     139   98.56    70    97.14
quicken_helper/utilities/csv_profiles.py                                   30  100.00     4   100.00
quicken_helper/utilities/data_conversion.py                                 5  100.00     0   100.00
quicken_helper/utilities/developer/__init__.py                              0  100.00     0   100.00
quicken_helper/utilities/excel_io.py                                       13  100.00     2   100.00
quicken_helper/utilities/progress.py                                       27  100.00     4   100.00
scripts/__init__.py                                                         0  100.00     0   100.00
scripts/privacy/__init__.py                                                 0  100.00     0   100.00
scripts/privacy/baseline.py                                                79  100.00    24   100.00
scripts/privacy/check_private_data.py                                     124   99.19    30    96.67
scripts/privacy/rules.py                                                  184  100.00    40   100.00
scripts/privacy/sources.py                                                 99  100.00    24   100.00
TOTAL                                                                    4699   99.38  1336    97.75
