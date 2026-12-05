# Task Check P1-T7 (test_sidecar_contract.py)

Timestamp: 2026-12-05T08-05
Command: find contracts/sidecar-protocol/v1 -name '*.schema.json' | wc -l; env -u VIRTUAL_ENV poetry run black --check tests/sidecar/test_sidecar_contract.py; env -u VIRTUAL_ENV poetry run ruff check --no-fix tests/sidecar/test_sidecar_contract.py
EXIT_CODE: 0
Output Summary: merged-tree schema-file count 36 (30 on each side plus the six `categories.*` method schemas), so the `test_contract_completeness` assertion is set to 36. Black "1 file would be left unchanged"; Ruff "All checks passed!"; conflict-marker lines 0; `25 methods` occurrences 0. Module docstring names 31 methods and keeps the in-memory orders backend sentence; `Session.__init__` passes `orders_backend=lambda: self.orders.backend` and `open_category_services=CategoryServicesFactory()` and keeps `SidecarState(orders_backend=self.orders.backend)`; the `Session` docstring also names the in-memory `CategoryServicesFactory`; `drive_all_methods` keeps the orders `target` and sends every `categories.*` and `orders.*` method; its docstring and that of `test_dispatcher_messages_validate` state 31.

## Changed files

- tests/sidecar/test_sidecar_contract.py

## Selection and rule

Format and lint only (`### Task Checks During the Merge`); the file itself is the selection and runs in P1-T10.
