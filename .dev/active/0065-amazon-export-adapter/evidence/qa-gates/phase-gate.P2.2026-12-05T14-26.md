# Phase Gate — Phase 2 (Orchestration and sidecar method)

Timestamp: 2026-12-05T14-26
Command: env -u VIRTUAL_ENV poetry run black --check . ; env -u VIRTUAL_ENV poetry run ruff check --no-fix ; env -u VIRTUAL_ENV poetry run pyright ; npm run format:check ; npm run lint ; npm run typecheck ; npm run lint:arch ; env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/orders/adapters/amazon/test_adapter.py tests/sidecar ; sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest <Jest union below>
EXIT_CODE: 0
Output Summary: One clean pass of stages 1 to 6. Black 337 files unchanged; Ruff all checks passed; Pyright 0 errors, 0 warnings; Prettier all matched files use Prettier code style; ESLint 0 findings; tsc 0 errors; dependency-cruiser no violations (69 modules, 200 dependencies). Unit stage: pytest union 525 passed, 0 failed (`pytest -n auto`, 24 workers); Jest union 8 suites, 68 passed, 0 failed. Contract checks: the Python contract tests (`test_contract_completeness`, `test_dispatcher_messages_validate`, `test_every_example_validates`, `test_each_d4_error_response_validates`) and the Jest contract suite `tests/desktop/contracts/protocol-v1.contract.test.ts` are in the unions and pass. The phase gate measures no coverage. No renderer build is needed, because no Phase 2 change depends on Phase 3.

## Stages

| Stage | Command | Exit code | Findings |
|---|---|---|---|
| 1 Format (Python) | `poetry run black --check .` | 0 | 0 (337 files unchanged) |
| 1 Format (TypeScript) | `npm run format:check` | 0 | 0 |
| 2 Lint (Python) | `poetry run ruff check --no-fix` | 0 | 0 |
| 2 Lint (TypeScript) | `npm run lint` | 0 | 0 |
| 3 Type check (Python) | `poetry run pyright` | 0 | 0 errors |
| 3 Type check (TypeScript) | `npm run typecheck` | 0 | 0 errors |
| 4 Architecture boundaries | `npm run lint:arch` | 0 | 0 violations |
| 5 Unit (pytest union) | launcher `pytest` suite over the pytest union | 0 | 525 passed, 0 failed |
| 5 Unit (Jest union) | launcher `jest` suite over the Jest union | 0 | 68 passed, 0 failed |
| 6 Contract checks | Python and Jest contract tests within the unions | 0 | all pass; `protocol_version` stays `1.0` |

## Union of the Phase 2 test selections

Rule: the union of the task-check selections of P2-T1 and P2-T2 (mirrored test files of each changed production file plus every test file that imports a changed module; for the changed contract files, the contract tests that read them). `context.py` and `dispatcher.py` are imported through `tests/sidecar/sidecar_harness.py` by every sidecar test, so the whole `tests/sidecar` folder is selected.

pytest:
- `tests/orders/adapters/amazon/test_adapter.py` (P2-T1)
- `tests/sidecar` (P2-T2), including `test_sidecar_handlers_orders_amazon.py`, `test_sidecar_contract.py`, `test_sidecar_dispatcher.py`, `test_sidecar_main.py`, and `test_sidecar_context.py`

Jest (P2-T2):
- `tests/desktop/shared/protocol/v1-methods.test.ts`
- `tests/desktop/contracts/protocol-v1.contract.test.ts`
- `tests/desktop/shared/ipc/channels.test.ts`
- direct importers of `desktop/shared/protocol/v1-methods.ts`: `tests/desktop/renderer/orders/ordersFormat.test.ts`, `tests/desktop/renderer/orders/ordersReducer.test.ts`, `tests/desktop/renderer/merge/useSidecarTask.test.tsx`, `tests/desktop/renderer/merge/TransactionMatchView.errors.test.tsx`, `tests/desktop/main/json-rpc-client.test.ts`

## Phase 2 files

- Production (new): `quicken_helper/orders/adapters/amazon/adapter.py`, `quicken_helper/sidecar/handlers_orders_amazon.py`.
- Production (additive edits): `quicken_helper/sidecar/context.py`, `quicken_helper/sidecar/dispatcher.py`, `desktop/shared/protocol/v1-methods.ts`.
- Contract (new): `contracts/sidecar-protocol/v1/methods/orders.amazon.import.schema.json`; examples `orders.amazon.import.request.json`, `.response.json`, `.finished.json`. Contract (edited): `examples/system.handshake.response.json` method list only.
- Tests (new): `tests/orders/adapters/amazon/test_adapter.py`, `tests/sidecar/test_sidecar_handlers_orders_amazon.py`. Tests (updated): `tests/sidecar/sidecar_harness.py`, `test_sidecar_contract.py`, `test_sidecar_dispatcher.py`, `test_sidecar_main.py`, `tests/desktop/shared/protocol/v1-methods.test.ts`, `tests/desktop/contracts/protocol-v1.contract.test.ts`, `tests/desktop/shared/ipc/channels.test.ts`.
- OD-24 boundary: `git status --porcelain` lists no file under `quicken_helper/orders/` outside `adapters/amazon/` and no storage or settings module; neither `adapter.py` nor `handlers_orders_amazon.py` opens a transaction.
