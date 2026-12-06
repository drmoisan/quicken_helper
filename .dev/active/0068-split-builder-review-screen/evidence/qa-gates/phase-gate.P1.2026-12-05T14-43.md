# Phase Gate — Phase 1 (Pure Split Core)

Timestamp: 2026-12-05T14-43
Command: sh SCRATCH/issue-68-gate-static.sh SCRATCH; env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/splits/test_allocation.py tests/splits/test_flags.py tests/splits/test_memo.py tests/splits/test_components.py tests/splits/test_reconcile.py tests/splits/test_builder.py tests/splits/test_builder_properties.py tests/splits/test_fingerprint.py
EXIT_CODE: 0
Output Summary: One clean pass of stages 1 to 6 with no auto-fix. Black 0 (378 files unchanged), Ruff 0 findings, Pyright 0 errors, Prettier 0, ESLint 0, tsc 0, dependency-cruiser 0 violations (73 modules, 215 dependencies). Unit stage: pytest 141 passed / 0 failed over the 8-file union; Jest: no selected tests. No coverage measured (phase gate).

## Union and rule

Rule: the union of the task-check test selections of P1-T1 to P1-T5 (mirrored test files of each changed production file plus test files that import a changed module). Phase 1 changed only new Python files under `quicken_helper/splits/` and `tests/splits/`; no TypeScript, contract, Markdown-rule, or configuration path changed, so the Jest union is empty.

- P1-T1: `tests/splits/test_allocation.py`, `tests/splits/test_flags.py`
- P1-T2: `tests/splits/test_memo.py`
- P1-T3: `tests/splits/test_components.py`
- P1-T4: `tests/splits/test_reconcile.py`
- P1-T5: `tests/splits/test_builder.py`, `tests/splits/test_builder_properties.py`, `tests/splits/test_fingerprint.py`

## Stages

| Stage | Command | Exit code | Findings |
|---|---|---|---|
| 1 Format (Python) | `env -u VIRTUAL_ENV poetry run black --check .` | 0 | 0 (378 files would be left unchanged) |
| 1 Format (TypeScript) | `npm run format:check` | 0 | 0 (`All matched files use Prettier code style!`) |
| 2 Lint (Python) | `env -u VIRTUAL_ENV poetry run ruff check --no-fix` | 0 | 0 (`All checks passed!`) |
| 2 Lint (TypeScript) | `npm run lint` | 0 | 0 |
| 3 Type check (Python) | `env -u VIRTUAL_ENV poetry run pyright` | 0 | 0 errors, 0 warnings |
| 3 Type check (TypeScript) | `npm run typecheck` | 0 | 0 |
| 4 Architecture boundaries | `npm run lint:arch` | 0 | 0 violations |
| 5 Unit (pytest, union) | `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest <8 union files>` | 0 | 141 passed, 0 failed |
| 5 Unit (Jest) | none | n/a | no selected tests |
| 6 Contract checks | none | n/a | no contract or protocol path changed in Phase 1 |

Integration and golden lanes are CI-only and were not run locally.
