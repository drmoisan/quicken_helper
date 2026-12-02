# Pytest Coverage Baseline (Phase 0 baseline, [P0-T2])

Timestamp: 2026-12-02T18-50
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov=quicken_helper --cov-branch --cov-report=term-missing
EXIT_CODE: 0
Tier: CURRENT
Output Summary:
- 444 passed, 0 failed, 0 skipped (pytest -n auto through the launcher; integration and golden lanes excluded).
- Totals from artifacts/python/coverage.json: lines 2805/4355 (64.41%), branches 599/1348 (44.44%).
- Margin: 17.80 statements above the 64% line floor; 5.88 branches above the 44% branch floor.
- Helper: SCRATCH/issue-30-coverage.py --save baseline (saved SCRATCH/issue-30-cov-baseline.json) and --summary.

Per-file rows of the eight changed production files (covered_lines / num_statements / missing_lines / covered_branches / num_branches / missing_branches / line% / branch%):

| File | cov lines | stmts | miss lines | cov br | br | miss br | line% | branch% |
|---|---|---|---|---|---|---|---|---|
| quicken_helper/utilities/config_logging.py | 1 | 1 | 0 | 0 | 0 | 0 | 100.00 | 100.00 |
| quicken_helper/utilities/__init__.py | 4 | 4 | 0 | 0 | 0 | 0 | 100.00 | 100.00 |
| quicken_helper/gui_viewers/app.py | 49 | 57 | 8 | 1 | 2 | 1 | 85.96 | 50.00 |
| quicken_helper/controllers/data_session.py | 32 | 55 | 23 | 0 | 4 | 4 | 58.18 | 0.00 |
| quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py | 41 | 272 | 231 | 0 | 112 | 112 | 15.07 | 0.00 |
| quicken_helper/gui_viewers/convert_tab.py | 180 | 239 | 59 | 30 | 58 | 28 | 75.31 | 51.72 |
| quicken_helper/gui_viewers/merge_tab.py | 290 | 493 | 203 | 36 | 118 | 82 | 58.82 | 30.51 |
| quicken_helper/gui_viewers/probe_tab.py | 26 | 133 | 107 | 0 | 22 | 22 | 19.55 | 0.00 |
