# Task Check P2-T1

Timestamp: 2026-12-05T14-59
Task: [P2-T1] `run_probe` service field and `probe.run` handler

## Changed files

- `quicken_helper/sidecar/context.py` (edited: `SidecarServices.run_probe`, default `quicken_helper.legacy.qdx_probe.run_probe`)
- `quicken_helper/sidecar/handlers_probe.py` (new: `PROBE_HANDLERS`, `handle_probe_run`, `read_probe_params`, `report_locations`)
- `tests/sidecar/test_sidecar_handlers_probe.py` (new)
- `tests/sidecar/test_sidecar_context.py` (edited: `test_services_default_to_the_module_functions` asserts the new default)
- `tests/sidecar/test_sidecar_main.py` (edited: `test_sidecar_modules_import_no_network_or_schema_module` file count 17 to 18)
- `quicken_helper/legacy/qdx_probe.py` is not edited.

## Selection and rule

Rule: the mirrored test files of each changed production file, plus every test file that imports a changed module. `quicken_helper/sidecar/context.py` is imported by the shared harness of the sidecar tests, so the selection is the folder `tests/sidecar/`, plus `tests/legacy/test_qdx_probe.py` and `tests/legacy/test_qdx_probe_cli.py`, which cover the module whose function is the new default.

## Commands

Command: `env -u VIRTUAL_ENV poetry run black <5 changed files>`
EXIT_CODE: 0
Output Summary: 5 files left unchanged.

Command: `env -u VIRTUAL_ENV poetry run ruff check --no-fix <5 changed files>`
EXIT_CODE: 0 (All checks passed)

Command: `env -u VIRTUAL_ENV poetry run pyright <5 changed files>`
EXIT_CODE: 0 (0 errors, 0 warnings). A first run reported 1 error (`reportUnknownMemberType` on a partial `data` read in the new test); the assertion was changed to compare the whole `data` object, and the three static steps were re-run clean.

Command: `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/sidecar tests/legacy/test_qdx_probe.py tests/legacy/test_qdx_probe_cli.py -q`
EXIT_CODE: 0 (read from the pytest summary line; the command output was piped through a line filter)
Output Summary: 615 passed, 0 failed.

## Acceptance

All named tests exist in `tests/sidecar/test_sidecar_handlers_probe.py` and pass: `test_probe_run_returns_task_id_and_finishes`, `test_probe_run_rejects_unknown_or_missing_param`, `test_probe_run_missing_qdx_is_32003_not_found`, `test_probe_run_passes_missing_data_model_through`, `test_probe_run_report_paths_follow_cli_derivation` (`.txt`, `.TXT`, directory, none), `test_probe_run_artifacts_are_string_paths_in_order`, `test_probe_run_maps_os_error_to_32003`, `test_probe_run_maps_bad_zip_to_32603`, `test_probe_run_cancel_before_start_is_cancelled`, `test_probe_run_cancel_after_start_succeeds`, and `test_probe_run_overwrites_existing_output`. One further test, `test_probe_run_cancelled_token_stops_before_the_probe`, covers the token check inside the operation. No test creates a file.
