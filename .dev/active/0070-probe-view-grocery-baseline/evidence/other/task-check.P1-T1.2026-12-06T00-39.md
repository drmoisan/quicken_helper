# Task Check P1-T1 (remediation cycle 1)

Timestamp: 2026-12-06T00-39
Task: [P1-T1] finding 2, the BLS cache rule and the checked-month marker

## Changed files

- `quicken_helper/grocery/bls.py`: `BlsPriceSource.lookup` answers from the cache only for a fresh cached purchase month or under a fresh marker; new `_checked_recently`, `_period_key`, and the exported constant `CHECKED_SOURCE_NAME` (`bls_checked`); the marker is written after a request whose selected period is earlier than the purchase month.
- `tests/grocery/test_grocery_bls.py`: four new tests, `test_fresh_earlier_month_is_used_without_request` replaced by `test_fresh_earlier_month_without_marker_is_requested`, and `test_purchase_month_absent_selects_latest_earlier_month` updated for the marker key.

## Selection and rule

Rule: the mirrored test file of the changed production file. Selection: `tests/grocery/test_grocery_bls.py`.

## Commands

Command: `env -u VIRTUAL_ENV poetry run black --check quicken_helper/grocery/bls.py tests/grocery/test_grocery_bls.py`
EXIT_CODE: 0 (2 files would be left unchanged)

Command: `env -u VIRTUAL_ENV poetry run ruff check --no-fix quicken_helper/grocery/bls.py tests/grocery/test_grocery_bls.py`
EXIT_CODE: 0 (All checks passed!)

Command: `env -u VIRTUAL_ENV poetry run pyright quicken_helper/grocery/bls.py tests/grocery/test_grocery_bls.py`
EXIT_CODE: 0 (0 errors)

Command: `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/grocery/test_grocery_bls.py`
EXIT_CODE: 0
Output Summary: 30 passed, 0 failed.

## Acceptance

- The task check passes on `tests/grocery/test_grocery_bls.py`.
- `test_cached_earlier_month_does_not_answer_a_later_published_month` asserts two requests and period `2026-03` with `4.00` for the March lookup. The pre-change `lookup` returned the fresh cached January entry for the March lookup with one request, which is the reviewer reproduction of finding 2; the pre-change run was not repeated in this task check.

## Notes

- The test file now has more than 500 lines (guidance tier, no gate).
