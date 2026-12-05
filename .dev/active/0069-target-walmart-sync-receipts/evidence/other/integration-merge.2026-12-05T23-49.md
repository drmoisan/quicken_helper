# Integration Merge Resolution (issue 69)

Timestamp: 2026-12-05T23-49
Command: git merge --no-ff --no-commit origin/epic/all-in-one-helper-integration (run by the orchestrator); conflict resolution and the scoped verification pass below
EXIT_CODE: 0
Output Summary:
- Merge of the integration branch into `feature/target-walmart-sync-receipts-69-r2` (incoming side: issue 66 `categorize.*` methods, `quicken_helper/categorization/`, renderer Categorize view). Both sides kept in all 19 conflicted files; no unmerged path remains. Not committed (the orchestrator commits the merge).
- `desktop/shared/protocol/v1-methods.ts` split to stay under 800 lines: 734 lines, plus `v1-order-sync.ts` 78 lines and `v1-categorize.ts` 87 lines (type-only, no test mirror needed).
- `poetry.lock`: incoming version taken, then regenerated with `env -u VIRTUAL_ENV poetry lock`; `poetry check --lock` passes.
- Scoped verification: Black, Ruff, Pyright, Prettier check, ESLint, tsc, dependency-cruiser all exit 0; pytest selection 1149 passed; Jest selection 964 passed (96 suites).

## Per-file Resolution

| File | Resolution |
|---|---|
| `.claude/agent-memory/atomic-executor/MEMORY.md` | Both index lines kept. |
| `pyproject.toml` | Both main dependencies kept (`pypdf`, `anthropic`). |
| `poetry.lock` | Incoming version taken, then regenerated with `poetry lock`. |
| `jest.config.cjs` | Both per-file threshold arrays kept (`retailerSyncProductionFiles`, `categorizeProductionFiles`). |
| `desktop/shared/protocol/v1-methods.ts` | Both type sets kept; the order-sync and receipt types moved to `v1-order-sync.ts` and the categorize types to `v1-categorize.ts`; both re-exported by type, so the public import surface is unchanged (`RetailerParams` stays internal: imported, not re-exported). |
| `quicken_helper/sidecar/context.py` | Both `TYPE_CHECKING` imports, `default_credential_store`, `default_sync_history`, `default_categorization_service`, and the three `SidecarServices` fields and docstring entries kept. |
| `quicken_helper/sidecar/dispatcher.py` | `ORDER_SYNC_HANDLERS`, `RECEIPT_HANDLERS`, and `CATEGORIZE_HANDLERS` all registered; docstrings state 43 served names. |
| `quicken_helper/storage/catalog.py` | Providers: core, orders, adapters (sync history), categorization. |
| `tests/storage/test_storage_catalog.py` | Package set and provider tuple hold both downstream additions. |
| `tests/storage/test_storage_postgres_integration.py` | Incoming docstring kept; the auto-merged assertions already list all four packages. |
| `tests/storage/test_storage_selection.py` | Incoming comment kept; auto-merged assertion lists all four packages. |
| `tests/sidecar/sidecar_harness.py` | Comment states 43 methods; `D3_METHODS` holds both sides. |
| `tests/sidecar/test_sidecar_context.py` | Both sides' tests kept (order-sync defaults and the two categorizer tests). |
| `tests/sidecar/test_sidecar_contract.py` | Session wires `credential_store`, `sync_history`, and `categorization`; `drive_all_methods` sends the sync, login, receipt, and categorize steps; counts updated. |
| `tests/sidecar/test_sidecar_dispatcher.py` | Docstring states 43 sorted names. |
| `tests/sidecar/test_sidecar_main.py` | Sidecar module count updated. |
| `tests/desktop/shared/ipc/channels.test.ts` | Renderer allowlist length updated. |
| `tests/desktop/shared/protocol/v1-methods.test.ts` | `expectedCount` updated; test title updated. |
| `tests/desktop/support/fake-quicken-helper-api.ts` | Default results for `orders.sync.status` and both categorize list methods kept. |

Files merged without conflict that depend on both sides (`tests/desktop/contracts/protocol-v1.contract.test.ts`, `tests/desktop/renderer/app.test.tsx`, `desktop/renderer/app.tsx`, `desktop/shared/ipc/channels.ts`, `contracts/sidecar-protocol/v1/common.schema.json`, settings model and validation): checked through the scoped pass; no semantic break found. `protocol-v1.contract.test.ts` derives the allowlist as `METHOD_NAMES.length - 5`, which remains correct (main-only set: three `system.*`, `orders.sync.submit`, `orders.sync.login_secret`).

## Literal-Count Table

| Literal | Location | HEAD (69) | Incoming (66) | Merged |
|---|---|---|---|---|
| Schema file total | `tests/sidecar/test_sidecar_contract.py` `test_contract_completeness` | 42 | 42 | 48 |
| `D3_METHODS` length | `tests/sidecar/sidecar_harness.py` | 37 | 37 | 43 |
| Dispatcher served names (docstrings) | `quicken_helper/sidecar/dispatcher.py`, contract and dispatcher test docstrings | 37 | unstated | 43 |
| `expectedCount` of `METHOD_NAMES` | `tests/desktop/shared/protocol/v1-methods.test.ts` | 37 | 37 | 43 |
| Renderer allowlist length | `tests/desktop/shared/ipc/channels.test.ts` | 32 | 34 | 38 |
| Main-only offset | `tests/desktop/contracts/protocol-v1.contract.test.ts` | 5 | 3 | 5 (auto-merged, unchanged) |
| Sidecar module count | `tests/sidecar/test_sidecar_main.py` | 19 | 17 | 21 |
| Storage provider list | `quicken_helper/storage/catalog.py`, `tests/storage/test_storage_catalog.py` | core, orders, adapters | core, orders, categorization | core, orders, adapters, categorization |

## Verification Commands

| Step | Command | EXIT_CODE | Result |
|---|---|---|---|
| Format (Python) | `env -u VIRTUAL_ENV poetry run black --check .` | 0 | 406 files unchanged |
| Lint (Python) | `env -u VIRTUAL_ENV poetry run ruff check --no-fix` | 0 | All checks passed |
| Type check (Python) | `env -u VIRTUAL_ENV poetry run pyright` | 0 | 0 errors, 0 warnings |
| Format (TS) | `npm run format:check` | 0 | All matched files use Prettier code style |
| Lint (TS) | `npm run lint` | 0 | 0 findings |
| Type check (TS) | `npm run typecheck` | 0 | 0 errors |
| Architecture | `npm run lint:arch` | 0 | no dependency violations (97 modules, 306 dependencies) |
| pytest selection | `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/sidecar tests/storage tests/settings tests/categorization -p no:cacheprovider` | 0 | 1149 passed |
| Jest selection | `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest tests/desktop/contracts tests/desktop/shared tests/desktop/main tests/desktop/preload tests/desktop/renderer` | 0 | 96 suites, 964 tests passed |

The full suites and coverage run in Phase 6. The integration lane (`tests/storage/test_storage_postgres_integration.py`) runs in CI only.
