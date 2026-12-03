# pytest-coverage-baseline

Timestamp: 2026-12-03T10-37
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov=quicken_helper --cov-branch --cov-report=term-missing
EXIT_CODE: 0
Duration seconds: 20
Output Summary:
```text
quicken_helper\utilities\converters_collection.py                                 93      0     22      0   100%
quicken_helper\utilities\converters_scalar.py                                    206      7    106      4    96%   147, 338-342, 369, 381-382, 383->389
quicken_helper\utilities\core_util.py                                            139      2     70      2    98%   141, 144
quicken_helper\utilities\data_conversion.py                                        5      0      0      0   100%
quicken_helper\utilities\developer\__init__.py                                     0      0      0      0   100%
quicken_helper\utilities\excel_io.py                                              13      0      2      0   100%
quicken_helper\utilities\progress.py                                              27      0      4      0   100%
--------------------------------------------------------------------------------------------------------------------------
TOTAL                                                                           5426    215   1522     57    95%
Coverage JSON written to file artifacts/python/coverage.json
Coverage LCOV written to file artifacts/python/lcov.info
============================ 1465 passed in 17.16s ============================
```

Pytest: 1465 passed, 0 failed. Repository line 95% (215 missed of 5426 statements), branch: 57 partial of 1522 branches (full figures in the JSON, SCRATCH/issue-48-pytest-phase0.json).
Per-file (stmts missed branches partial pct): gui_viewers/app.py 59 7 2 1 87%; convert_tab.py 236 30 58 8 85%; merge_tab.py 490 54 118 19 87%; scaling.py 124 96 34 1 20%; csv_profiles.py 100%; helpers.py 100%; category_popout.py 98%; probe_tab.py 100%; tk_protocols.py 100%; __init__.py 100%; message_box_api.py 100%.
