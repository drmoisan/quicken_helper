# Coverage Comparison ([P4-T2], AC12)

Timestamp: 2026-12-02T19-01
Command: env -u VIRTUAL_ENV poetry run python SCRATCH/issue-30-coverage.py --save final; ... --summary; ... --compare baseline
EXIT_CODE: 0
Baseline artifact: evidence/baseline/pytest-coverage-baseline.2026-12-02T18-50.md (greatest pytest-coverage-baseline.*.md)
Output Summary:
- Baseline totals: lines 2805/4355 (64.41%), branches 599/1348 (44.44%).
- Post-change totals: lines 2880/4376 (65.81%), branches 605/1354 (44.68%).
- New and changed code: quicken_helper/utilities/config_logging.py 35/35 lines, 6/6 branches (missing_lines 0, missing_branches 0); main() of quicken_helper/gui_viewers/app.py (lines 143-168) fully covered; the only uncovered app.py lines are 43, 44, 50, 51, 62, 63 (pre-existing except handlers) and 172 (the __main__ guard call).
- Compare output (no FAIL line; exit 0):
  - PASS R1 totals line 65.81% branch 44.68%
  - PASS R2 quicken_helper/utilities/config_logging.py missing_lines/missing_branches (0, 0)
  - PASS R3 quicken_helper/controllers/data_session.py missing_lines 23->23 missing_branches 4->4 (line 55.77% branch 0.00%)
  - PASS R3 quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py missing_lines 231->231 missing_branches 112->112 (line 14.13% branch 0.00%)
  - PASS R3 quicken_helper/gui_viewers/app.py missing_lines 8->7 missing_branches 1->1 (line 88.14% branch 50.00%)
  - PASS R3 quicken_helper/gui_viewers/convert_tab.py missing_lines 59->59 missing_branches 28->28 (line 75.00% branch 51.72%)
  - PASS R3 quicken_helper/gui_viewers/merge_tab.py missing_lines 203->203 missing_branches 82->82 (line 58.57% branch 30.51%)
  - PASS R3 quicken_helper/gui_viewers/probe_tab.py missing_lines 107->107 missing_branches 22->22 (line 17.69% branch 0.00%)
  - PASS R4 every other file at or above baseline line and branch %
- quicken_helper/utilities/__init__.py: 4/4 lines (100%), unchanged.
