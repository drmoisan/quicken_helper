# Task Check P1-T5

Timestamp: 2026-12-05T14-34
Task: [P1-T5] `buckets.py`

## Changed files

- `quicken_helper/grocery/buckets.py` (new)
- `tests/grocery/test_grocery_buckets.py` (new)
- `tests/grocery/test_buckets_properties.py` (new)

## Selection

`tests/grocery/` (rule: mirrored test files of the changed production file, plus every test file that imports a changed module).

## Commands

Command: `env -u VIRTUAL_ENV poetry run black -q quicken_helper/grocery tests/grocery`, then `env -u VIRTUAL_ENV poetry run black --check quicken_helper/grocery tests/grocery`
EXIT_CODE: 0 (18 files would be left unchanged)

Command: `env -u VIRTUAL_ENV poetry run ruff check --no-fix quicken_helper/grocery tests/grocery`
EXIT_CODE: 0 (All checks passed)

Command: `env -u VIRTUAL_ENV poetry run pyright quicken_helper/grocery tests/grocery`
EXIT_CODE: 0 (0 errors, 0 warnings)

Command: `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/grocery --cov=quicken_helper.grocery --cov-branch --cov-report=term-missing`
EXIT_CODE: 0 (214 passed; informational: `buckets.py` 100% line and branch)

## Acceptance

- Unit tests: `test_research_example_buckets` (15.28, 2.45, 4.09, subtotal 21.82), `test_baseline_line_rounds_half_even_once`, `test_premium_is_actual_minus_necessary` (one-cent hazard case), `test_buckets_ignore_ambient_decimal_context` (precision 6), `test_transaction_check_reports_ok_and_mismatch`, `test_subtotal_is_sum_of_line_totals`, `test_deposit_inherits_nearest_preceding_class_and_tag`, `test_inherited_necessary_deposit_has_zero_premium`, `test_inherited_discretionary_deposit_is_discretionary`, `test_orphan_deposit_is_flagged_necessary_at_price_paid`, `test_deposit_inheritance_stays_within_order` pass.
- Properties in `tests/grocery/test_buckets_properties.py` (six tests, each with `@settings(derandomize=True, database=None, deadline=None)`): partition equality and bounds, zero premium at or below the baseline, discretionary and estimated constraints, report sum equal to subtotal, permutation invariance without deposits, and deposit inheritance with the orphan case.

## Design notes

- The module context has 34 digits and `ROUND_HALF_EVEN`; every sum, product, and difference uses it, so the ambient context does not affect a result.
- An orphan deposit carries the source tag `List`, because the deposit patterns come from the list file, and `orphan` true so that the analysis flags it.
