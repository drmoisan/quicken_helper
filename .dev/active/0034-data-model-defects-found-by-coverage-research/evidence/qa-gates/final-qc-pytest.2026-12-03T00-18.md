# Final QC: pytest Full Suite ([P5-T2])

Timestamp: 2026-12-03T00-18
Command: sh SCRATCH/issue-34-full.sh final — env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov=quicken_helper --cov-branch --cov-report=term-missing; then env -u VIRTUAL_ENV poetry run python SCRATCH/issue-34-coverage.py --save final, --totals, --files, --table
EXIT_CODE: 0
Output Summary: 857 passed, 0 failed in 7.51s (Phase 0 baseline: 832 passed). Totals: line 4005/4250 = 94.24% (min 85%) PASS; branch 1200/1316 = 91.19% (min 75%) PASS. Phase 0 totals were line 91.89% and branch 87.67%, so neither total decreased.

Pass type: full
Tier: CURRENT
Restart reason: none (first pass of the final QA loop; [P5-T1] passed with no rewrite)
Trigger files: none
Duration seconds: 10

## Totals

| Metric | Covered | Total | Percent | Threshold | Result |
|---|---|---|---|---|---|
| Line | 4005 | 4250 | 94.24% | 85% | PASS |
| Branch | 1200 | 1316 | 91.19% | 75% | PASS |

## Modified production files (`--files`)

| File | Line | Branch | Result |
|---|---|---|---|
| quicken_helper/controllers/match_excel.py | 155/157 = 98.73% | 54/56 = 96.43% | PASS |
| quicken_helper/data_model/excel/excel_transaction.py | 90/90 = 100.00% | 38/38 = 100.00% | PASS |
| quicken_helper/data_model/q_wrapper/q_account.py | 45/45 = 100.00% | 12/12 = 100.00% | PASS |
| quicken_helper/data_model/q_wrapper/q_transaction.py | 115/115 = 100.00% | 56/56 = 100.00% | PASS |
| quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py | 264/269 = 98.14% | 102/112 = 91.07% | PASS |
| quicken_helper/gui_viewers/category_popout.py | 43/43 = 100.00% | 13/14 = 92.86% | PASS |
| quicken_helper/gui_viewers/helpers.py | 172/172 = 100.00% | 78/78 = 100.00% | PASS |
| quicken_helper/utilities/core_util.py | 137/139 = 98.56% | 68/70 = 97.14% | PASS |

The full per-file table is saved at SCRATCH/issue-34-final-table.txt; `quicken_helper/gui_viewers/scaling.py` reads 28/124 lines and 3/34 branches (Phase 0: 36/124, 5/34), the expected F11 outcome assessed in [P5-T3].
