# Task Check P1-T4

Timestamp: 2026-12-05T14-32
Task: [P1-T4] `lists.py` and the default list file

## Changed files

- `quicken_helper/grocery/lists.py` (new, 270 lines)
- `quicken_helper/grocery/list_schema.py` (new, 298 lines; see Deviations)
- `quicken_helper/grocery/data/grocery-lists.default.json` (new, synthetic)
- `tests/grocery/test_grocery_lists.py` (new, 311 lines)
- `tests/grocery/test_grocery_list_schema.py` (new, 142 lines)
- `tests/grocery/grocery_lists_support.py` (new test support)

## Selection

`tests/grocery/` (rule: mirrored test files of the changed production files, plus every test file that imports a changed module).

## Commands

Command: `env -u VIRTUAL_ENV poetry run black -q quicken_helper/grocery tests/grocery`, then `env -u VIRTUAL_ENV poetry run black --check quicken_helper/grocery tests/grocery`
EXIT_CODE: 0 (15 files would be left unchanged)

Command: `env -u VIRTUAL_ENV poetry run ruff check --no-fix quicken_helper/grocery tests/grocery`
EXIT_CODE: 0 (All checks passed)

Command: `env -u VIRTUAL_ENV poetry run pyright quicken_helper/grocery tests/grocery`
EXIT_CODE: 0 (0 errors, 0 warnings). A first run reported 3 errors (`reportUnknownVariableType` in `lists.py`, two in the test file); they were fixed by typing the values, and the loop was restarted from formatting.

Command: `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/grocery --cov=quicken_helper.grocery --cov-branch --cov-report=term-missing`
EXIT_CODE: 0 (194 passed; informational: `lists.py` and `list_schema.py` 100% line and branch)

## Acceptance

- `test_default_list_file_content` reads the default file through `importlib.resources` and asserts the PD-LIST canonical names of both lists, the non-entry fields, and the four PD-BLS-MAP mappings.
- `test_invalid_schema_is_rejected` (21 cases), `test_longest_alias_wins`, `test_generic_name_mapping_is_deterministic`, `test_correction_with_canonical_adds_alias_to_named_entry`, `test_correction_without_canonical_creates_entry_in_chosen_list`, `test_correction_changes_list_version`, and `test_chicken_nuggets_resolve_to_chicken_breast_equivalent` pass.

## Deviations

- File split: with the required docstrings the single module reached 542 lines, above the 500-line limit of the plan. Validation and serialization (`parse_lists`, `parse_lists_text`, `lists_to_document`, `lists_to_text`, `ListValidationError`, `SCHEMA_VERSION`) are in the new pure module `quicken_helper/grocery/list_schema.py`, and `lists.py` re-exports those names, so the public surface the plan states for `lists.py` is unchanged. The schema tests are in the mirrored file `tests/grocery/test_grocery_list_schema.py`. `list_schema.py` imports only `model.py`; the pure-module import test of P3-T6 can add it to its module list.

## Design notes

- A correction whose canonical name exists in neither list creates that entry in the chosen list with the description as its alias. A correction whose target canonical entry is in the other list raises `CorrectionError`. An alias equal to the corrected text is removed from every other entry, so the corrected entry is the one a later match returns.
- The default file adds generic synthetic aliases (for example `soda`, `candy bar`); the canonical names are exactly those of PD-LIST. No brand name is used.
