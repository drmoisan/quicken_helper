# Phase Gate P1 (sync check on the merge commit)

Timestamp: 2026-12-05T08-32
Command: env -u VIRTUAL_ENV poetry run black --check .; env -u VIRTUAL_ENV poetry run ruff check --no-fix; env -u VIRTUAL_ENV poetry run pyright; npm run format:check; npm run lint; npm run typecheck; npm run lint:arch; env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest -n auto <Python union>; sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest <Jest union>
EXIT_CODE: 0
Output Summary: one clean pass on head 69299aded91718a469797554f92b6be3213244ff (the merge commit). Black 316 files unchanged; Ruff All checks passed!; Pyright 0 errors; Prettier all files conform; ESLint 0 problems; tsc 0 errors; dependency-cruiser no violations (69 modules, 200 dependencies). Python union 1116 passed, 0 failed; Jest union 68 suites, 704 tests passed, 0 failed. No coverage measured (phase-gate form).

## Commands

| Stage | Command | Exit | Findings |
|---|---|---|---|
| Format (Python) | env -u VIRTUAL_ENV poetry run black --check . | 0 | 0 (316 files would be left unchanged) |
| Lint (Python) | env -u VIRTUAL_ENV poetry run ruff check --no-fix | 0 | 0 |
| Type check (Python) | env -u VIRTUAL_ENV poetry run pyright | 0 | 0 errors, 0 warnings |
| Format (TypeScript) | npm run format:check | 0 | 0 |
| Lint (TypeScript) | npm run lint | 0 | 0 |
| Type check (TypeScript) | npm run typecheck | 0 | 0 |
| Architecture | npm run lint:arch | 0 | 0 violations |
| Unit (Python union) | launcher pytest -n auto (union below) | 0 | 1116 passed, 0 failed |
| Unit (Jest union) | launcher jest (union below) | 0 | 68 suites, 704 passed, 0 failed |
| Contract checks | covered by `tests/sidecar/test_sidecar_contract.py` and `tests/desktop/contracts/` in the unions | 0 | 0 |

The Python run exited 75 six times and the Jest run twice (queue timeout: the machine lock was held by Pester suites of another repository) before the attempts recorded above; each was re-run through a bounded retry script under SCRATCH and is recorded as a queue timeout, not a failure.

## Union and rule

Rule (`### Test Selection Rule` of the plan): for every path in `git diff --name-only MB HEAD^1` and `git diff --name-only MB HEAD^2` (MB e2066673b79942f9dc1fb5b0d5baf8a7da14205e), the mirrored test files plus every test file that imports or names the changed module or file, and the contract tests for schema paths; integration and golden lanes excluded.

Changed areas: #64 side (HEAD^1) `quicken_helper/orders/**`, `quicken_helper/sidecar/*`, `quicken_helper/storage/catalog.py`, `contracts/sidecar-protocol/v1/**`, `desktop/renderer/{app.tsx,merge,orders}`, `desktop/shared/protocol`, `jest.config.cjs`, `CLAUDE.md`, `docs/README.md`, and tests under `tests/orders`, `tests/sidecar`, `tests/storage`, `tests/desktop`; #67 side (HEAD^2) `quicken_helper/categories/**`, `quicken_helper/sidecar/*`, `contracts/sidecar-protocol/v1/**`, `desktop/renderer/{app.tsx,settings}`, `desktop/shared/protocol`, `jest.config.cjs`, `package.json`, and tests under `tests/categories`, `tests/sidecar`, `tests/desktop`. Agent-memory and feature-folder Markdown paths have no test reader.

Python union: `tests/orders` (all), `tests/categories` (all), `tests/sidecar` (all), and `tests/storage/test_storage_selection_identity.py`, `test_storage_selection.py`, `test_storage_migrations.py`, `test_storage_database.py`, `test_storage_catalog.py` (importers of `quicken_helper.storage`); `tests/storage/test_storage_postgres_integration.py` is an integration-lane file and is not selected. No Python test reads `CLAUDE.md` or `docs/README.md`.

Jest union: `tests/desktop/contracts`, `tests/desktop/main`, `tests/desktop/renderer`, `tests/desktop/shared` (the importers of `desktop/shared/protocol/v1-methods.ts`, the renderer modules, `tests/desktop/support/fake-quicken-helper-api.ts`, and the readers of `package.json`; `jest.config.cjs` and `CLAUDE.md` are read by every Jest run). This includes `method map keys equal the method schema files`, `METHOD_NAMES lists the thirty-one v1 methods`, and `isAllowedMethod accepts every allowlisted method`; the Python union includes `test_contract_completeness`, `test_dispatcher_messages_validate`, and `test_handshake_lists_sorted_d3_methods`, all passing.

## git status --porcelain

Only untracked paths under the #64 feature folder (cycle-2 evidence and this plan); no path outside the feature folder, so the two diffs cover every product and test change.
