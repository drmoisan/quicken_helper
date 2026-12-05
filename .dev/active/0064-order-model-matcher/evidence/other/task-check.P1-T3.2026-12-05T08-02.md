# Task Check P1-T3 (context.py)

Timestamp: 2026-12-05T08-02
Command: env -u VIRTUAL_ENV poetry run black --check quicken_helper/sidecar/context.py; env -u VIRTUAL_ENV poetry run ruff check --no-fix quicken_helper/sidecar/context.py
EXIT_CODE: 0
Output Summary: Black "1 file would be left unchanged" (exit 0); Ruff "All checks passed!" (exit 0); conflict-marker lines 0. Both sides kept: `SidecarServices.orders_backend` (default `default_orders_backend`) and `SidecarServices.open_category_services` (default `open_category_services`) with both docstring entries; `SidecarState.orders_backend` with `require_orders` and `drop_orders_backend`, and `SidecarState.categories`, with both docstring entries. `CategoryServices` and `open_category_services` are imported once; `OrdersBackend` and `default_orders_backend` are defined once in the module.

## Changed files

- quicken_helper/sidecar/context.py

## Selection and rule

Format and lint only (`### Task Checks During the Merge`): the tree does not import or type check while other files hold markers; Pyright and the selection (`tests/sidecar/test_sidecar_context.py` and every test importing `quicken_helper.sidecar.context`) run in P1-T10.
