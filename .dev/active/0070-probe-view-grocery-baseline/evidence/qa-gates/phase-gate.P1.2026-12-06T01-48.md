# Phase Gate P1 (remediation cycle 2): sync check on the merged head

Timestamp: 2026-12-06T01-48
Task: [P1-T11] [phase-gate]
Head: cfa66ea5143a2ffc487374c0f0ec989364c89d37 (the merge commit 21a21b6941f90a1a096cb18450ef4c594d6c64e7 plus one fix commit)
Command: the stages listed below, in order
EXIT_CODE: 0
Output Summary: second pass clean. Static stages zero findings; pytest selection 2416 passed, 0 failed; Jest selection 879 passed, 0 failed; the five conflict-resolved production files are at 100% for lines and branches.

## Passes

1. First pass, on the merge commit 21a21b6: static stages clean; the pytest selection reported 1 failed and 2415 passed. The failure was `test_grocery_migration_changes_no_other_table` (`tests/grocery/test_grocery_migrations.py`), which pins the position of the grocery provider in `MIGRATION_PROVIDERS` (index 3, three preceding providers). The merged tuple holds the splits provider before the grocery provider, so the position is 4. The position pin and its comment were set for the merged tuple; the assertions are unchanged. The fix is commit cfa66ea on top of the merge commit. It changes no user-visible scope.
2. Second pass, on cfa66ea, restarted from stage 1: clean. The figures below are from this pass.

## Changed paths since OLD_BASE (31e0ea028d6401993e8132d82cf971756691e0bc)

| Side | Paths that differ from OLD_BASE |
|---|---|
| This branch (first parent, cfd0462) | 246 |
| Integration tip (second parent, 337f4eb) | 273 |
| Union | 497 |

## Selection and rule

Rule: the task-check selection rule applied to the union: the mirrored test files of each changed production file, the test files that import or name a changed module, and the contract tests of each changed contract or configuration path; integration and golden lanes excluded by the launcher.

- Changed production and contract directories: `quicken_helper/categorization`, `quicken_helper/grocery`, `quicken_helper/orders/adapters`, `quicken_helper/settings`, `quicken_helper/sidecar`, `quicken_helper/splits`, `quicken_helper/storage`, `desktop/renderer` (root, `grocery`, `merge`, `orders`, `orders/amazon`, `probe`, `review`), `desktop/shared/protocol`, `contracts/sidecar-protocol/v1`, `jest.config.cjs`, `package.json`.
- pytest selection: `tests/categorization`, `tests/grocery`, `tests/orders`, `tests/settings`, `tests/sidecar`, `tests/splits`, `tests/storage`. `tests/sidecar` holds the Python contract tests and the test that reads `package.json`.
- Jest selection: `tests/desktop/contracts`, `tests/desktop/shared`, `tests/desktop/renderer`. `tests/desktop/contracts` holds the protocol contract tests and the test that reads `package.json`.

## Static stages (repository-wide, second pass)

| Stage | Command | EXIT_CODE | Result |
|---|---|---|---|
| Format (Python) | `env -u VIRTUAL_ENV poetry run black --check .` | 0 | 478 files would be left unchanged |
| Lint (Python) | `env -u VIRTUAL_ENV poetry run ruff check --no-fix` | 0 | All checks passed! |
| Type check (Python) | `env -u VIRTUAL_ENV poetry run pyright` | 0 | 0 errors, 0 warnings, 0 informations |
| Format (TypeScript) | `npm run format:check` | 0 | All matched files use Prettier code style! |
| Lint (TypeScript) | `npm run lint` | 0 | 0 findings |
| Type check (TypeScript) | `npm run typecheck` | 0 | 0 errors |
| Architecture | `npm run lint:arch` | 0 | no dependency violations found (98 modules, 299 dependencies cruised) |
| Build | `npm run build:renderer` | 0 | built |

No stage rewrote a file.

## Unit stage (second pass)

| Command | EXIT_CODE | Result |
|---|---|---|
| `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/categorization tests/grocery tests/orders tests/settings tests/sidecar tests/splits tests/storage --cov=quicken_helper --cov-branch --cov-report=term-missing` | 0 | 2416 passed, 0 failed |
| `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest --coverage tests/desktop/contracts tests/desktop/shared tests/desktop/renderer` | 1 | 80 suites passed; 879 tests passed, 0 failed; see the note |
| `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest tests/desktop/contracts tests/desktop/shared tests/desktop/renderer` (same tree content, before the fix commit was created) | 0 | 80 suites passed; 879 tests passed, 0 failed |

Note on the Jest exit code: the coverage-mode run of a selection exits 1 because `jest.config.cjs` holds explicit per-file thresholds for files under `desktop/main` and `desktop/preload`, whose tests are outside the selection, so those files report 0%. Every threshold message of the run names a file under `desktop/main` or `desktop/preload`; none names a file under `desktop/renderer` or `desktop/shared`. No test failed. The full Jest gate of Phase 2 evaluates every threshold.

## Per-file coverage of the five conflict-resolved production files

| File | Lines | Branches |
|---|---|---|
| `quicken_helper/sidecar/context.py` | 100.00% (146 of 146) | 100.00% (12 of 12) |
| `quicken_helper/sidecar/dispatcher.py` | 100.00% (101 of 101) | 100.00% (24 of 24) |
| `quicken_helper/storage/catalog.py` | 100.00% (23 of 23) | 100.00% (2 of 2) |
| `desktop/shared/protocol/v1-methods.ts` | 100% (8 of 8) | 100% (0 of 0) |
| `desktop/renderer/app.tsx` | 100% (31 of 31) | 100% (18 of 18) |

Python figures are read from `artifacts/python/coverage.json` and the TypeScript figures from `artifacts/typescript/coverage/coverage-summary.json` of the runs above. The repository totals of these selection runs are not gate figures.

## Contract and integration stages

The contract tests of both languages are part of the selection and passed. Integration tests run in CI.

## Result

One clean pass of every stage on cfa66ea, with zero test failures.
