# Phase Gate P3

Timestamp: 2026-12-03T14-07
Command: sh SCRATCH/issue-58-phasegate.sh PYTEST <union>
EXIT_CODE: 0
Output Summary: One clean pass. Black: 180 files would be left unchanged; Ruff: All checks passed!; Pyright: 0 errors; format:check, lint, typecheck, lint:arch exit 0 (no dependency violations); pytest unit stage 370 passed, 0 failed; Jest: no selected tests.

## Stages

| Stage | Command | EXIT_CODE |
|---|---|---|
| Format (Python) | `env -u VIRTUAL_ENV poetry run black --check .` | 0 |
| Lint (Python) | `env -u VIRTUAL_ENV poetry run ruff check --no-fix` | 0 |
| Type check (Python) | `env -u VIRTUAL_ENV poetry run pyright` | 0 |
| Format (TypeScript) | `npm run format:check` | 0 |
| Lint (TypeScript) | `npm run lint` | 0 |
| Type check (TypeScript) | `npm run typecheck` | 0 |
| Architecture | `npm run lint:arch` | 0 |
| Unit (pytest, one `-n auto` run) | launcher `pytest <union>` | 0 (370 passed; queue retries 0) |
| Unit (Jest) | no selected tests (no TypeScript file changed in Phase 3) | n/a |

## Union and rule

Rule: union of the [P3-T1] to [P3-T4] task-check selections (`### Test Selections` Python rule).

- tests/legacy/test_qif_writer_dates_tags.py
- tests/legacy/test_qif_to_csv_unit.py
- tests/legacy/test_qif_writer_legacy_write.py
- tests/legacy/test_qif_writer_extra.py
- tests/legacy/test_qif_writer.py
- tests/legacy/test_qif_writer_filters.py
- tests/controllers/test_match_excel_transfers.py
- tests/controllers/test_conversion_pipeline_run.py
- tests/controllers/test_conversion_pipeline.py
- tests/controllers/test_conversion_pipeline_properties.py
- tests/controllers/test_io_service_errors.py
- tests/controllers/test_io_service.py
- tests/controllers/test_pipeline_step.py
- tests/controllers/test_pipeline_properties.py
- tests/controllers/test_pipeline.py
- tests/data_model/q_wrapper/test_qif_transaction_to_dict.py
- tests/utilities/test_csv_profiles.py
- tests/sidecar/test_sidecar_convert_parity.py
- tests/sidecar/test_sidecar_handlers_session.py
- tests/sidecar/test_sidecar_tasks.py
- tests/sidecar/test_sidecar_contract.py
- tests/sidecar/test_sidecar_context.py
- tests/test_import_side_effects.py
