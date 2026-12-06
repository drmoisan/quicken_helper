# Task Check P1-T6

Timestamp: 2026-12-05T14-37
Task: [P1-T6] `overrides.py` and `baseline.py`

## Changed files

- `quicken_helper/grocery/overrides.py` (new)
- `quicken_helper/grocery/baseline.py` (new)
- `tests/grocery/test_grocery_overrides.py` (new)
- `tests/grocery/test_grocery_baseline.py` (new)

## Selection

`tests/grocery/` (rule: mirrored test files of the changed production files, plus every test file that imports a changed module).

## Commands

Command: `env -u VIRTUAL_ENV poetry run black -q quicken_helper/grocery tests/grocery`, then `env -u VIRTUAL_ENV poetry run black --check quicken_helper/grocery tests/grocery`
EXIT_CODE: 0 (22 files would be left unchanged)

Command: `env -u VIRTUAL_ENV poetry run ruff check --no-fix quicken_helper/grocery tests/grocery`
EXIT_CODE: 0 (All checks passed)

Command: `env -u VIRTUAL_ENV poetry run pyright quicken_helper/grocery tests/grocery`
EXIT_CODE: 0 (0 errors, 0 warnings)

Command: `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/grocery --cov=quicken_helper.grocery --cov-branch --cov-report=term-missing`
EXIT_CODE: 0 (247 passed; informational: `overrides.py` and `baseline.py` 100% line and branch)

## Acceptance

- `tests/grocery/test_grocery_overrides.py`: `test_missing_table_means_no_overrides`, `test_invalid_table_reported_and_ignored` (17 cases, including `schema_version` 2, missing `entries`, numeric `price`, price `abc`, and price `1.0000001`; each gives `valid` false, one error, and resolution falls through to the BLS fake), `test_price_string_read_as_decimal` (`1.000001` is valid), and `test_invalid_table_logs_warning_without_path_or_price` (one `warning` record) pass.
- `tests/grocery/test_grocery_baseline.py`: `test_override_wins_over_bls`, `test_bls_used_without_override`, `test_estimated_when_no_price`, `test_override_lookup_by_baseline_equivalent`, `test_override_lookup_by_canonical_without_equivalent`, `test_bls_result_records_period`, and `test_discretionary_requests_no_baseline` pass.
- `baseline.py` imports `buckets`, `lists`, `model`, and `ports` only; it imports neither `overrides` nor `bls`.

## Design notes

- `OverrideTable` takes a path accessor and a read seam that returns `None` for a missing file; nothing is read at construction. Each call reads the text, and the text is parsed again only when it changed, so an edit takes effect on the next call and an invalid table is logged once per content.
- The resolver returns `None` for a discretionary item without a lookup, and an `estimated` price (no unit price) for a necessary item that no source prices.
