# Task Check P1-T7 (remediation cycle 1)

Timestamp: 2026-12-06T00-50
Task: [P1-T7] finding 1, the delivered wiring (test only)

## Changed files

- New: `tests/grocery/test_grocery_wiring_judgment.py` (`test_run_without_loaded_qif_sends_one_judgment_request`, `test_fallback_line_is_judged_after_a_key_is_stored`). No production file changed.

## Selection and rule

Rule: the new test file. Selection: `tests/grocery/test_grocery_wiring_judgment.py`.

## Commands

Command: `env -u VIRTUAL_ENV poetry run black --check tests/grocery/test_grocery_wiring_judgment.py`
EXIT_CODE: 0 (1 file would be left unchanged)

Command: `env -u VIRTUAL_ENV poetry run ruff check --no-fix tests/grocery/test_grocery_wiring_judgment.py`
EXIT_CODE: 0 (All checks passed!)

Command: `env -u VIRTUAL_ENV poetry run pyright tests/grocery/test_grocery_wiring_judgment.py`
EXIT_CODE: 0 (0 errors)

Command: `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/grocery/test_grocery_wiring_judgment.py`
EXIT_CODE: 0
Output Summary: 2 passed, 0 failed.

## Acceptance

- Both tests pass over the service that `build_grocery_service` composes, with the default empty transactions mapping.
- Dependence on the earlier tasks, stated from the code paths and not from a reverted run: the first test needs P1-T6 (without the stored-result handle the judge returns the fallback and no request is sent); the second test needs P1-T6 for the same reason and P1-T4 (without the reuse rule the stored fallback line is reused and the second run sends no request).

## Notes

- The reply uses an empty generic name, so the stored class is the class of the reply and no list entry is mapped.
