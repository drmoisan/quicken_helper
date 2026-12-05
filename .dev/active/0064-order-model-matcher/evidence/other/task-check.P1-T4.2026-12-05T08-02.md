# Task Check P1-T4 (dispatcher.py)

Timestamp: 2026-12-05T08-02
Command: env -u VIRTUAL_ENV poetry run black --check quicken_helper/sidecar/dispatcher.py; env -u VIRTUAL_ENV poetry run ruff check --no-fix quicken_helper/sidecar/dispatcher.py
EXIT_CODE: 0
Output Summary: Black "1 file would be left unchanged" (exit 0); Ruff "All checks passed!" (exit 0); conflict-marker lines 0; `25 served` occurrences 0. The `Dispatcher` handler table holds `**ORDERS_HANDLERS` and `**CATEGORY_HANDLERS`; the module docstring states the 31 served names (16 D3, `settings.get`, `settings.update`, `storage.status`, six `categories.*`, six `orders.*`); `_handlers` states "The 31 served methods by name."

## Changed files

- quicken_helper/sidecar/dispatcher.py

## Selection and rule

Format and lint only (`### Task Checks During the Merge`); Pyright and the selection (`tests/sidecar/test_sidecar_dispatcher.py`, `tests/sidecar/test_sidecar_contract.py`, and every test importing `quicken_helper.sidecar.dispatcher`) run in P1-T10.
