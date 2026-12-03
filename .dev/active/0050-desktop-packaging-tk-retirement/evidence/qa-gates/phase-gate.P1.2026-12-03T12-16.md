# Phase Gate P1

Timestamp: 2026-12-03T12-16
Command: env -u VIRTUAL_ENV poetry run black --check .; env -u VIRTUAL_ENV poetry run ruff check --no-fix; env -u VIRTUAL_ENV poetry run pyright; npm run format:check; npm run lint; npm run typecheck; npm run lint:arch; env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest <union below>
EXIT_CODE: 0
Output Summary: One clean pass, no restart. Black: 174 files would be left unchanged. Ruff: All checks passed!. Pyright: 0 errors, 0 warnings, 0 informations. Prettier check: All matched files use Prettier code style! (exit 0). ESLint exit 0. tsc --noEmit exit 0. dependency-cruiser: no dependency violations found (56 modules, 154 dependencies cruised). Unit stage (pytest -n auto through the launcher): 630 passed, 0 failed. Jest unit stage: no selected tests (no TypeScript file changed in Phase 1). No coverage measured (phase gate).

## Union of Task-Check Selections ([P1-T2] to [P1-T6])

Rule: the union of the task-check selections recorded in `evidence/other/task-check.P1-T2.*.md` to `task-check.P1-T6.*.md`, minus the test files deleted in [P1-T5] (`tests/gui_viewers/test_convert_tab.py`, `tests/gui_viewers/test_convert_tab_pipeline_parity.py`, `tests/gui_viewers/test_merge_tab_actions.py`). [P1-T4] contributed no tests.

- tests/controllers/ (whole folder, which includes test_transaction_filters.py, test_conversion_pipeline.py, test_conversion_pipeline_run.py, test_conversion_pipeline_properties.py, test_data_session.py, test_io_service.py, test_io_service_errors.py)
- tests/utilities/test_csv_profiles.py
- tests/sidecar/test_sidecar_context.py
- tests/sidecar/test_sidecar_contract.py
- tests/sidecar/test_sidecar_convert_parity.py
- tests/sidecar/test_sidecar_handlers_session.py
- tests/sidecar/test_sidecar_dispatcher.py
- tests/sidecar/test_sidecar_payloads.py
- tests/sidecar/test_sidecar_main.py
- tests/test_import_side_effects.py

Note: the root `format` script runs `prettier --write`; the gate runs its check form `format:check` (`evidence/other/deviation-merged-tree.2026-12-03T12-06.md`).
