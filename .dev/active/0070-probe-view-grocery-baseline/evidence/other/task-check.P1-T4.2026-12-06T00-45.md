# Task Check P1-T4 (remediation cycle 1)

Timestamp: 2026-12-06T00-45
Task: [P1-T4] finding 1 part (a), the stored-line reuse rule

## Changed files

- `quicken_helper/grocery/line_analysis.py`: new `OrderAnalyzer._reusable_lines`; `analyze_order` reuses no stored `Judgment` line with the `low_confidence` flag and reuses a stored deposit line only when every non-deposit item of its order is reused; docstrings and the comment in `_classify` updated.
- New: `tests/grocery/test_grocery_analysis_rejudge.py` (three tests).

## Selection and rule

Rule: the mirrored tests of the changed production file and the test files that run the service. Selection: the six files of P1-T3 and `tests/grocery/test_grocery_analysis_rejudge.py`.

## Commands

Command: `env -u VIRTUAL_ENV poetry run black --check quicken_helper/grocery/line_analysis.py tests/grocery/test_grocery_analysis_rejudge.py`
EXIT_CODE: 0 (2 files would be left unchanged)

Command: `env -u VIRTUAL_ENV poetry run ruff check --no-fix` on the same two files
EXIT_CODE: 0 (All checks passed!)

Command: `env -u VIRTUAL_ENV poetry run pyright` on the same two files
EXIT_CODE: 0 (0 errors)

Command: `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest` with the seven selected files
EXIT_CODE: 0
Output Summary: 73 passed, 0 failed.

## Acceptance

- The task check passes on the seven files.
- `test_fallback_line_is_judged_again_by_a_later_run` asserts two judge calls after the second run. The pre-change analyzer reused the stored fallback line and made no further judge call, which is the reviewer reproduction of finding 1; the pre-change run was not repeated in this task check.
