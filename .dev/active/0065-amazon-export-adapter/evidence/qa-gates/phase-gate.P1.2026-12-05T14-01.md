# Phase Gate — Phase 1 (Pure adapter core)

Timestamp: 2026-12-05T14-01
Command: env -u VIRTUAL_ENV poetry run black --check . ; env -u VIRTUAL_ENV poetry run ruff check --no-fix ; env -u VIRTUAL_ENV poetry run pyright ; npm ci ; npm run format:check ; npm run lint ; npm run typecheck ; npm run lint:arch ; env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/orders/adapters/amazon/test_errors.py tests/orders/adapters/amazon/test_columns.py tests/orders/adapters/amazon/test_parsing.py tests/orders/adapters/amazon/test_source.py tests/orders/adapters/amazon/test_mapper.py tests/orders/adapters/amazon/test_charges.py tests/orders/adapters/amazon/test_returns.py
EXIT_CODE: 0
Output Summary: One clean pass of stages 1 to 6. Black 333 files unchanged; Ruff all checks passed; Pyright 0 errors, 0 warnings; Prettier all matched files formatted; ESLint 0 findings; tsc 0 errors; dependency-cruiser no violations (69 modules, 200 dependencies); no contract file changed in Phase 1. Unit stage over the Phase 1 union: 145 passed, 0 failed (pytest -n auto). The phase gate measures no coverage. The first two unit-stage launches returned exit 75 (`TEST_EXECUTION_QUEUE_TIMEOUT:`, the machine lock was held by a `pester` suite of another checkout); they are queue timeouts, not failures, and the third launch ran the gate.

## Stages

| Stage | Command | Exit code | Findings |
|---|---|---|---|
| 1 Format (Python) | `poetry run black --check .` | 0 | 0 (333 files unchanged) |
| 1 Format (TypeScript) | `npm run format:check` | 0 | 0 |
| 2 Lint (Python) | `poetry run ruff check --no-fix` | 0 | 0 |
| 2 Lint (TypeScript) | `npm run lint` | 0 | 0 |
| 3 Type check (Python) | `poetry run pyright` | 0 | 0 errors |
| 3 Type check (TypeScript) | `npm run typecheck` | 0 | 0 errors |
| 4 Architecture boundaries | `npm run lint:arch` | 0 | 0 violations |
| 5 Unit (pytest union) | launcher `pytest` suite over the union below | 0 (after two exit-75 queue timeouts) | 145 passed, 0 failed |
| 5 Unit (Jest union) | none | n/a | no selected tests: Phase 1 changed no TypeScript file |
| 6 Contract checks | none run | n/a | Phase 1 changed no file under `contracts/` and no sidecar module; the contract tests read no changed path |

`npm ci` was run once first because the worktree had no `node_modules`; it changed no tracked file.

## Union of the Phase 1 test selections

Rule: the union of the task-check selections of P1-T2 to P1-T7 (mirrored test files of each changed production file plus every test file that imports a changed module or the changed `export_builders` helper), including the mirrored `test_columns.py` of the comment-only `columns.py` edit of P1-T5.

- `tests/orders/adapters/amazon/test_errors.py` (P1-T2)
- `tests/orders/adapters/amazon/test_columns.py` (P1-T2, P1-T5)
- `tests/orders/adapters/amazon/test_parsing.py` (P1-T3)
- `tests/orders/adapters/amazon/test_source.py` (P1-T4, P1-T5)
- `tests/orders/adapters/amazon/test_mapper.py` (P1-T5)
- `tests/orders/adapters/amazon/test_charges.py` (P1-T6)
- `tests/orders/adapters/amazon/test_returns.py` (P1-T7)

## Phase 1 files

- Production (new): `quicken_helper/orders/adapters/__init__.py`, `quicken_helper/orders/adapters/amazon/__init__.py`, `errors.py`, `columns.py`, `parsing.py`, `source.py`, `mapper.py`, `charges.py`, `returns.py` (all under `quicken_helper/orders/adapters/amazon/` except the first).
- Tests (new): the seven files above and the helper `tests/orders/adapters/amazon/export_builders.py`.
- No module of `quicken_helper/orders/` outside `adapters/amazon/` and no storage or settings module was edited (OD-24).
