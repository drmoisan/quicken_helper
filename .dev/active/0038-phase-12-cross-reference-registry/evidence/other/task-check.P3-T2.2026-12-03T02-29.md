# Task Check [P3-T2] [expect-fail]

Timestamp: 2026-12-03T02-29
Command: sh SCRATCH/issue-38-taskcheck.sh quicken_helper.controllers.category_match_session "tests/controllers/test_category_match_session.py" tests/controllers/test_category_match_session.py tests/gui_viewers/test_merge_tab.py tests/test_import_side_effects.py
EXIT_CODE: 1
ExpectedExitCode: 1
Output Summary: Black 1 file would be left unchanged (exit 0); Ruff All checks passed! (exit 0); Pyright 0 errors (exit 0); pytest 4 failed (exactly the four named tests with the named exceptions), 25 passed (exit 1). Matches the [expect-fail] acceptance.

## Changed Files

- `tests/controllers/test_category_match_session.py`: appended helper `fake_autopairs` and eight tests; no existing test changed by this task.

## Selection

- Rule: S-CMS (Grep of `tests/` for `category_match_session|CategoryMatchSession`) plus `tests/test_import_side_effects.py`.

Fail-before record: `evidence/regression-testing/fail-before.category.2026-12-03T02-29.md`.
