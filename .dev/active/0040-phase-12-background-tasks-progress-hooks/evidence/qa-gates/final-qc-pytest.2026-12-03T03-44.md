# Final QC — Pytest Full Suite with Coverage

Timestamp: 2026-12-03T03-44
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/ --cov=quicken_helper --cov-branch --cov-report=term-missing; then env -u VIRTUAL_ENV poetry run python SCRATCH/issue-40-coverage.py --save final, --totals, --table
EXIT_CODE: 0
Pass type: full
Tier: CURRENT
Restart reason: none
Trigger files: none
Duration seconds: 11
Output Summary:
- 1014 passed, 0 failed (one `pytest -n auto` launcher run; no queue timeout). Phase 0: 941 passed; the 73 added tests are the new and appended tests of this change. `tests/test_import_side_effects.py` and every existing test named in a plan disposition pass.
- Repository totals: line 4204/4448 = 94.51%; branch 1229/1342 = 91.58%; `--totals` prints PASS for both (thresholds 85% and 75%). Phase 0: 94.36% and 91.49%.
- Per-file (lines, branches): `quicken_helper/utilities/progress.py` 27/27, 4/4; `quicken_helper/controllers/task_runner.py` 61/61, 8/8; `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py` 282/287, 108/118; `quicken_helper/controllers/qif_loader.py` 43/43, 0/0; `quicken_helper/controllers/data_session.py` 53/53, 4/4; `quicken_helper/controllers/match_excel.py` 165/167, 54/56; `quicken_helper/controllers/match_session.py` 161/161, 45/46.
- Saved report: `SCRATCH/issue-40-cov-final.json`. Per-file comparison with the Phase 0 baseline: `evidence/qa-gates/coverage-per-file.<timestamp>.md`.

## Changed rows of `--table` against the Phase 0 baseline

```text
Phase 0                                                                      Final
quicken_helper/controllers/data_session.py | 52/52 | 4/4                     53/53 | 4/4
quicken_helper/controllers/match_excel.py | 155/157 | 54/56                  165/167 | 54/56
quicken_helper/controllers/match_session.py | 150/150 | 43/44                161/161 | 45/46
quicken_helper/controllers/qif_loader.py | 40/40 | 0/0                       43/43 | 0/0
quicken_helper/controllers/task_runner.py | (new)                           61/61 | 8/8
quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py | 273/278 | 108/118    282/287 | 108/118
quicken_helper/utilities/progress.py | (new)                                27/27 | 4/4
TOTAL | 4082/4326 | 1215/1328                                                4204/4448 | 1229/1342
```

Every other row of `--table` is identical to the Phase 0 baseline table in `evidence/baseline/pytest-coverage-baseline.2026-12-03T03-23.md`.
