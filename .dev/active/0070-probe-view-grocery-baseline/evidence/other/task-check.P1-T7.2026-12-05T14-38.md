# Task Check P1-T7

Timestamp: 2026-12-05T14-38
Task: [P1-T7] `lists_store.py`

## Changed files

- `quicken_helper/grocery/lists_store.py` (new)
- `tests/grocery/test_grocery_lists_store.py` (new)

## Selection

`tests/grocery/` (rule: mirrored test file of the changed production file, plus every test file that imports a changed module).

## Commands

Command: `env -u VIRTUAL_ENV poetry run black -q quicken_helper/grocery tests/grocery`, then `env -u VIRTUAL_ENV poetry run black --check quicken_helper/grocery tests/grocery`
EXIT_CODE: 0 (24 files would be left unchanged)

Command: `env -u VIRTUAL_ENV poetry run ruff check --no-fix quicken_helper/grocery tests/grocery`
EXIT_CODE: 0 (All checks passed)

Command: `env -u VIRTUAL_ENV poetry run pyright quicken_helper/grocery tests/grocery`
EXIT_CODE: 0 (0 errors, 0 warnings)

Command: `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/grocery --cov=quicken_helper.grocery --cov-branch --cov-report=term-missing`
EXIT_CODE: 0 (255 passed; informational: `lists_store.py` 100% line and branch)

## Acceptance

- `test_first_use_copies_default_resource`, `test_valid_load_returns_list`, `test_invalid_edit_keeps_previous_copy_and_reports_error` (parametrized: `schema_version` 2, missing `necessary`), `test_invalid_edit_logs_warning_without_path_or_description` (one `warning` record), and `test_save_writes_through_write_seam` pass.
- Every file operation in the tests goes through in-memory seams. The only file read is the shipped default list as a package resource.

## Design notes

- The store has no default file seams; the composition root of P3-T6 supplies the real read, write, and exists functions. The write seam is expected to create the parent folder.
- When the first load in a process finds an invalid file, the shipped default is the active copy, because no previous valid copy exists in memory.
