# Task Check P1-T8 (remediation cycle 1)

Timestamp: 2026-12-06T00-52
Task: [P1-T8] FR-17, the last valid list file across store instances (optional task; run on the orchestrator's decision)

## Changed files

- `quicken_helper/grocery/lists_store.py`: constant `BACKUP_SUFFIX` (`.last-valid`); a valid load writes the backup when it is absent or its text differs; `save` writes the working file and the backup; an invalid working file uses the valid backup, otherwise the shipped default. The store keeps no state between calls.
- `quicken_helper/grocery/analysis.py`: `GroceryAnalysisService.correct` raises `CorrectionError` when the loaded lists carry an error, before any save or correction row.
- `tests/grocery/test_grocery_lists_store.py`: new `test_invalid_file_uses_the_backup_across_store_instances`, `test_valid_load_writes_the_backup_once`, `test_invalid_backup_falls_back_to_default`; updated `test_first_use_copies_default_resource`, `test_valid_load_returns_list`, `test_invalid_edit_keeps_previous_copy_and_reports_error`, `test_save_writes_through_write_seam`.
- `tests/grocery/test_grocery_analysis_operations.py`: new `test_correct_is_refused_while_the_list_file_is_invalid`.
- `tests/grocery/test_grocery_wiring.py`: `test_service_operations_run_through_the_adapters` expects the working file path and the backup path as the written paths.

## Selection and rule

Rule: the mirrored test files of the changed production files plus the handler test that maps `CorrectionError`. Selection: `tests/grocery/test_grocery_lists_store.py`, `tests/grocery/test_grocery_analysis_operations.py`, `tests/grocery/test_grocery_wiring.py`, `tests/sidecar/test_sidecar_handlers_grocery.py`.

## Commands

Command: `env -u VIRTUAL_ENV poetry run black --check` on the five changed files
EXIT_CODE: 0 (5 files would be left unchanged)

Command: `env -u VIRTUAL_ENV poetry run ruff check --no-fix` on the five changed files
EXIT_CODE: 0 (All checks passed!)

Command: `env -u VIRTUAL_ENV poetry run pyright` on the five changed files
EXIT_CODE: 0 (0 errors)

Command: `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/grocery/test_grocery_lists_store.py tests/grocery/test_grocery_analysis_operations.py tests/grocery/test_grocery_wiring.py tests/sidecar/test_sidecar_handlers_grocery.py`
EXIT_CODE: 0
Output Summary: 71 passed, 0 failed.

Command: `git ls-files` filtered for `last-valid`
Output Summary: 0 tracked paths; no backup file is tracked.

## Acceptance

- The task check passes on the four files.
- The refusal message names the rule and holds no item text, no path, and no validation detail.
