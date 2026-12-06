# Task Check P1-T3

Timestamp: 2026-12-05T14-26
Task: [P1-T3] `normalize.py`

## Changed files

- `quicken_helper/grocery/normalize.py` (new)
- `tests/grocery/test_grocery_normalize.py` (new)

## Selection

`tests/grocery/` (rule: mirrored test file of the changed production file, plus every test file that imports a changed module).

## Commands

Command: `env -u VIRTUAL_ENV poetry run black -q quicken_helper/grocery tests/grocery`, then `env -u VIRTUAL_ENV poetry run black --check quicken_helper/grocery tests/grocery`
EXIT_CODE: 0 (10 files would be left unchanged)

Command: `env -u VIRTUAL_ENV poetry run ruff check --no-fix quicken_helper/grocery tests/grocery`
EXIT_CODE: 0 (All checks passed)

Command: `env -u VIRTUAL_ENV poetry run pyright quicken_helper/grocery tests/grocery`
EXIT_CODE: 0 (0 errors, 0 warnings)

Command: `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/grocery --cov=quicken_helper.grocery --cov-branch --cov-report=term-missing`
EXIT_CODE: 0 (154 passed; informational: `normalize.py` 100% line and branch)

## Acceptance

- `test_normalize_lowercases`, `test_normalize_collapses_whitespace`, `test_normalize_removes_punctuation_outside_numbers`, `test_normalize_removes_size_tokens`, `test_normalize_removes_modifier_token`, `test_normalize_removes_configured_premium_brand_token`, and `test_detects_each_default_deposit_pattern` (four patterns) pass. Each single-rule test uses an input that exercises only its rule.

## Design notes

- An apostrophe is dropped; any other punctuation outside a number becomes a space. Size tokens are removed through `units.strip_size_tokens` before punctuation, so the period of a size such as `16.9 fl oz` is still present when the size is read.
- A modifier or premium-brand term of several words is removed as a whole-word phrase.
