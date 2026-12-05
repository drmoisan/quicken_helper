# Task Check P1-T2

Timestamp: 2026-12-05T14-25
Task: [P1-T2] `units.py`

## Changed files

- `quicken_helper/grocery/units.py` (new)
- `tests/grocery/test_grocery_units.py` (new)

## Selection

`tests/grocery/` (rule: mirrored test file of the changed production file, plus every test file that imports a changed module).

## Commands

Command: `env -u VIRTUAL_ENV poetry run black -q quicken_helper/grocery tests/grocery`
EXIT_CODE: 0

Command: `env -u VIRTUAL_ENV poetry run ruff check --no-fix quicken_helper/grocery tests/grocery`
EXIT_CODE: 0 (All checks passed)

Command: `env -u VIRTUAL_ENV poetry run pyright quicken_helper/grocery tests/grocery`
EXIT_CODE: 0 (0 errors, 0 warnings)

Command: `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/grocery --cov=quicken_helper.grocery --cov-branch --cov-report=term-missing`
EXIT_CODE: 0 (133 passed; informational: `units.py` 100% line and branch)

## Acceptance

- `test_converts_each_table_pair_exactly` (27 cases covering every unit of PD-UNIT, exact `Decimal` equality), `test_parses_each_size_form` (nine forms), `test_refuses_mass_volume_conversion`, `test_bare_oz_is_fl_oz_only_for_volume_baseline`, `test_count_baseline_uses_quantity_without_size`, `test_first_size_expression_is_used`, and `test_fallback_reason_codes` pass.

## Design notes

- Each unit is stored as an exact numerator and denominator to the base unit of its dimension; conversion multiplies before dividing in a 34-digit context, so no factor is a rounded reciprocal.
- With no parsed size and a count baseline (`each` or `dozen`), one quantity unit counts as one baseline unit. A fractional quantity with no parsed size gives `weight_unit_unknown` before the count rule is considered.
- A number that continues another number (for example the `2` of `1/2 gal`) is not read as a size; such a description has no parsed size.
