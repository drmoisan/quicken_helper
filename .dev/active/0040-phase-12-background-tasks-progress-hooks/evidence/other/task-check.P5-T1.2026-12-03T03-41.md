# Task Check — [P5-T1] [expect-fail]

Timestamp: 2026-12-03T03-41
Command: sh SCRATCH/issue-40-taskcheck.sh none "tests/controllers/test_match_session_progress.py" tests/controllers/test_match_session_progress.py
EXIT_CODE: 1
ExpectedExitCode: 1
Output Summary: Black unchanged (exit 0); Ruff `All checks passed!` (exit 0); Pyright `0 errors` (exit 0); pytest 1 failed, 1 passed (exit 1). The only failure is `test_auto_match_interrupted_midway_keeps_prior_pairs` with `AssertionError` (`[(0, 0)] == [(2, 2)]`), as the task names; the control `test_auto_match_ignores_manual_pair_on_its_candidate` passes. The expect-fail task check passes.

## Changed files

- `tests/controllers/test_match_session_progress.py` (new; Glob of `tests/**/test_match_session_progress.py` returned no file before creation)

## Selection and rule

Rule: the test file the task creates (the task changes no production file).
Selection: `tests/controllers/test_match_session_progress.py`.

## Evidence

Fail-before record: `evidence/regression-testing/fail-before.auto-match.2026-12-03T03-41.md`.
