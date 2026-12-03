# Phase Gate P2

Timestamp: 2026-12-03T14-03
Command: sh SCRATCH/issue-58-phasegate.sh PYTEST <python union> JEST <jest union>
EXIT_CODE: 0
Output Summary: One clean pass. Black: 179 files would be left unchanged; Ruff: All checks passed!; Pyright: 0 errors; format:check, lint, typecheck, lint:arch exit 0 (no dependency violations); pytest unit stage 211 passed, 0 failed; Jest unit stage 6 suites, 56 tests passed.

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
| Unit + contract (pytest, one `-n auto` run) | launcher `pytest <python union>` | 0 (211 passed) |
| Unit + contract (Jest) | launcher `jest <jest union>` | 0 (56 passed) |

## Union and rule

Rule: union of the [P2-T1] to [P2-T5] task-check selections (`### Test Selections`); the contract tests are part of the union because the contract JSON paths changed.

Python:
- tests/sidecar/test_sidecar_contract.py
- tests/sidecar/test_sidecar_context.py
- tests/sidecar/test_sidecar_tasks.py
- tests/sidecar/test_sidecar_handlers_session.py
- tests/sidecar/test_sidecar_main.py
- tests/sidecar/test_sidecar_framing.py
- tests/sidecar/test_sidecar_handlers_match.py
- tests/sidecar/test_sidecar_convert_parity.py
- tests/sidecar/test_sidecar_dispatcher.py
- tests/sidecar/test_sidecar_save_transfers.py
- tests/test_import_side_effects.py

Jest:
- tests/desktop/contracts/protocol-v1.contract.test.ts
- tests/desktop/shared/protocol/v1-methods.test.ts
- tests/desktop/renderer/merge/rowFormat.test.ts
- tests/desktop/renderer/merge/mergeSourceScan.test.ts
- tests/desktop/renderer/merge/transactionMatchReducer.test.ts
- tests/desktop/renderer/merge/TransactionMatchView.transfers.test.tsx
