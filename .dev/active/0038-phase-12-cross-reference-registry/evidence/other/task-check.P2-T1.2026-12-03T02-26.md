# Task Check [P2-T1] [expect-fail]

Timestamp: 2026-12-03T02-25
Command: sh SCRATCH/issue-38-taskcheck.sh quicken_helper.controllers.match_session "tests/controllers/test_match_session_registry.py" <S-MS selection> tests/test_import_side_effects.py
EXIT_CODE: 1
ExpectedExitCode: 1
Output Summary: Black 1 file would be left unchanged (exit 0); Ruff All checks passed! (exit 0); Pyright 33 errors (exit 1), all in tests/controllers/test_match_session_registry.py and all reportAttributeAccessIssue or reportUnknown* errors derived from the four undefined accessors excel_index_for, bank_index_for, pair_indices, pairing_snapshot; pytest 9 failed (the six named tests, AttributeError), 99 passed, including the four controls (exit 1). Matches the [expect-fail] acceptance.

## Changed Files

- `tests/controllers/test_match_session_registry.py` (new; basename checked unique with a Glob of `tests/**/test_match_session_registry.py`, no prior match)

## Selection

- Rule: S-MS (Grep of `tests/` for `match_session|MatchSession`) plus the new file and `tests/test_import_side_effects.py`.
- Files: tests/controllers/test_match_session_registry.py, tests/gui_viewers/test_category_popout.py, tests/controllers/test_match_excel_workflows.py, tests/controllers/test_category_match_session.py, tests/controllers/test_match_session_internals.py, tests/gui_viewers/test_merge_tab_actions.py, tests/gui_viewers/test_merge_tab.py, tests/controllers/test_match_session_apply_updates_unit.py, tests/controllers/test_match_session_unit_methods.py, tests/controllers/test_match_session.py, tests/controllers/test_match_excel.py, tests/test_import_side_effects.py.

## Commands and Exit Codes

| Step | EXIT_CODE | Result |
|---|---|---|
| Black check (new file) | 0 | unchanged |
| Ruff `--no-fix` (new file) | 0 | All checks passed! |
| Pyright (new file) | 1 | 33 errors, all from the undefined accessors (expected) |
| pytest selection | 1 | 9 failed (expected, AttributeError), 99 passed |

Fail-before record: `evidence/regression-testing/fail-before.match-session.2026-12-03T02-26.md`.
