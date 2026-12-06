# Phase Gate — Phase 5

Timestamp: 2026-12-05T04-39
Command: sh SCRATCH/issue-64-phasegate-r1.sh "" "<Phase 5 Jest union>"
EXIT_CODE: 0
Output Summary: every stage exited 0 in one pass. Black 278 files would be left unchanged; Ruff All checks passed!; Pyright 0 errors; format:check, lint, typecheck 0; lint:arch no dependency violations found (61 modules, 172 dependencies cruised); pytest no selected tests; Jest 13 suites, 95 passed, 0 failed.

## Union and Rule

Rule: union of the [P5-T1], [P5-T2], and [P5-T3] task-check selections: the Phase 5 test files, the three `app*.test.tsx` files, and every test importing `fake-quicken-helper-api.ts` or `useSidecarTask.ts`. Phase 5 changes no Python file, so the pytest union is empty.

- pytest: no selected tests.
- Jest: `tests/desktop/renderer/orders/sources.test.ts`, `tests/desktop/renderer/orders/ordersFormat.test.ts`, `tests/desktop/renderer/orders/ordersReducer.test.ts`, `tests/desktop/renderer/orders/OrdersView.test.tsx`, `tests/desktop/renderer/app.test.tsx`, `tests/desktop/renderer/app.convert.test.tsx`, `tests/desktop/renderer/app.status-banner.test.tsx`, `tests/desktop/renderer/api/quicken-helper-client.test.ts`, `tests/desktop/renderer/api/sidecar-status-store.test.ts`, `tests/desktop/renderer/convert/convertApiAdapter.test.ts`, `tests/desktop/renderer/merge/mergeApi.test.tsx`, `tests/desktop/renderer/merge/mergeSourceScan.test.ts`, `tests/desktop/renderer/merge/useSidecarTask.test.tsx`.

## Stages

| Stage | Command | EXIT_CODE | Findings |
|---|---|---|---|
| Format (Python) | `env -u VIRTUAL_ENV poetry run black --check .` | 0 | 0 |
| Lint (Python) | `env -u VIRTUAL_ENV poetry run ruff check --no-fix` | 0 | 0 |
| Type check (Python) | `env -u VIRTUAL_ENV poetry run pyright` | 0 | 0 |
| Format (TS) | `npm run format:check` | 0 | 0 |
| Lint (TS) | `npm run lint` | 0 | 0 |
| Type check (TS) | `npm run typecheck` | 0 | 0 |
| Architecture | `npm run lint:arch` | 0 | 0 violations (S-37) |
| Unit (pytest) | no selected tests | n/a | n/a |
| Unit (Jest) | `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest <union>` | 0 | 0 failed |

Launcher exit 75 queue timeouts (lock held by other repositories' pester suites) were retried three times and are recorded as queue timeouts, not failures. No coverage is measured at a phase gate.
