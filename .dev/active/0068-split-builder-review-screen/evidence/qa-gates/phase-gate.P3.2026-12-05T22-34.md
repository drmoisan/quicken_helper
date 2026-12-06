# Phase Gate — Phase 3 (Sidecar Methods and Contracts)

Timestamp: 2026-12-05T22-34
Command: static stages run one per call (listed below); env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/sidecar tests/categories/test_categories_binding.py tests/orders/matching/test_matching_purity.py; sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest <16 union files>
EXIT_CODE: 0
Output Summary: One clean pass of stages 1 to 6 with no auto-fix. Black 0 (397 files unchanged), Ruff 0 findings, Pyright 0 errors, Prettier 0, ESLint 0, tsc 0, dependency-cruiser 0 violations (74 modules, 216 dependencies). Unit stage: pytest 662 passed / 0 failed over the union; Jest 16 suites, 128 tests passed / 0 failed over the union. No coverage measured (phase gate).

## Union and rule

Rule: the union of the task-check test selections of P3-T1 and P3-T2 (mirrored test files of each changed production file plus every test file that imports or names a changed module or file). Phase 3 changed `quicken_helper/sidecar/context.py` and `quicken_helper/sidecar/dispatcher.py`, added `handlers_review.py` and `payloads_review.py`, and changed the shared test helper `tests/sidecar/sidecar_harness.py`; nearly every file under `tests/sidecar/` imports one of them, so the whole `tests/sidecar/` folder is in the union, plus the two test files outside it that name `quicken_helper.sidecar` (`tests/categories/test_categories_binding.py`, `tests/orders/matching/test_matching_purity.py`). On the TypeScript side, Phase 3 changed `desktop/shared/protocol/v1-methods.ts`, added `desktop/shared/protocol/v1-review.ts`, and changed `jest.config.cjs`; the union is every Jest test file that imports `v1-methods`, `v1-review`, `ipc/channels`, or the review fixtures, found by searching `tests/desktop`.

- pytest: `tests/sidecar` (27 test files, including `test_sidecar_payloads_review.py`, `test_sidecar_handlers_review.py`, `test_sidecar_context.py`, `test_sidecar_main.py`, `test_sidecar_contract.py`, `test_sidecar_contract_review.py`, `test_sidecar_dispatcher.py`), `tests/categories/test_categories_binding.py`, `tests/orders/matching/test_matching_purity.py`.
- Jest: `tests/desktop/contracts/protocol-v1.contract.test.ts`, `tests/desktop/contracts/protocol-v1-review.contract.test.ts`, `tests/desktop/main/index.test.ts`, `tests/desktop/main/ipc-handlers.dialogs.test.ts`, `tests/desktop/main/ipc-handlers.test.ts`, `tests/desktop/main/json-rpc-client.test.ts`, `tests/desktop/main/notification-forwarder.test.ts`, `tests/desktop/preload/create-bridge.test.ts`, `tests/desktop/renderer/categorize/categorizeApi.test.ts`, `tests/desktop/renderer/merge/TransactionMatchView.errors.test.tsx`, `tests/desktop/renderer/merge/useSidecarTask.test.tsx`, `tests/desktop/renderer/orders/ordersFormat.test.ts`, `tests/desktop/renderer/orders/ordersReducer.test.ts`, `tests/desktop/shared/ipc/channels.test.ts`, `tests/desktop/shared/protocol/v1-methods.test.ts`, `tests/desktop/shared/protocol/v1-review.test.ts`.

## Stages

| Stage | Command | Exit code | Findings |
|---|---|---|---|
| 1 Format (Python) | `env -u VIRTUAL_ENV poetry run black --check .` | 0 | 0 (397 files would be left unchanged) |
| 1 Format (TypeScript) | `npm run format:check` | 0 | 0 |
| 2 Lint (Python) | `env -u VIRTUAL_ENV poetry run ruff check --no-fix` | 0 | 0 (`All checks passed!`) |
| 2 Lint (TypeScript) | `npm run lint` | 0 | 0 |
| 3 Type check (Python) | `env -u VIRTUAL_ENV poetry run pyright` | 0 | 0 errors, 0 warnings |
| 3 Type check (TypeScript) | `npm run typecheck` | 0 | 0 |
| 4 Architecture boundaries | `npm run lint:arch` | 0 | 0 violations |
| 5 Unit (pytest, union) | launcher pytest over the union above | 0 | 662 passed, 0 failed |
| 5 Unit (Jest, union) | launcher jest over the 16 union files | 0 | 128 passed, 0 failed |
| 6 Contract checks | `tests/sidecar/test_sidecar_contract.py`, `tests/sidecar/test_sidecar_contract_review.py`, and the two Jest contract files, inside the unit stage | 0 | every example and dispatcher message validates; 50 schema files; pre-existing method schemas and `$defs/split` match their pins |

Integration and golden lanes are CI-only and were not run locally.

## File sizes

`context.py` 491 (at or below 500); `handlers_review.py` 335; `payloads_review.py` 249; `v1-methods.ts` 757 (at or below 800); `protocol-v1.contract.test.ts` 649 (below 700).
