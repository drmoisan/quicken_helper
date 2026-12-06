# Task check P4-T2

Timestamp: 2026-12-05T22-51
Command: npx prettier --write desktop/renderer/review tests/desktop/renderer/review desktop/renderer/app.tsx desktop/renderer/merge/useSidecarTask.ts jest.config.cjs; npx eslint desktop/renderer/review tests/desktop/renderer/review desktop/renderer/app.tsx desktop/renderer/merge/useSidecarTask.ts jest.config.cjs; npx tsc --noEmit; sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest <selection below>; npm run lint:arch
EXIT_CODE: 0
Output Summary: Prettier left every file unchanged on the final pass; ESLint 0 findings; tsc 0 errors; Jest 13 suites, 89 tests passed, 0 failed, no console warning; `npm run lint:arch` printed `no dependency violations found (80 modules, 242 dependencies cruised)`.

## Changed files

- `desktop/renderer/review/ReviewView.tsx` (new)
- `desktop/renderer/review/ReviewRow.tsx` (new)
- `desktop/renderer/review/CategoryEditor.tsx` (new)
- `desktop/renderer/review/TagEditor.tsx` (new)
- `desktop/renderer/merge/useSidecarTask.ts` (`TaskMethod` gains `"review.splits.build"`)
- `desktop/renderer/app.tsx` (one import, one `<ReviewView />` element inside `MergeApiProvider`, and the `App` docstring names the Review view)
- `jest.config.cjs` (`reviewProductionFiles` gains the four components)
- `tests/desktop/renderer/review/ReviewView.test.tsx`, `ReviewRow.test.tsx`, `CategoryEditor.test.tsx`, `TagEditor.test.tsx` (new)
- `tests/desktop/renderer/review/reviewViewFixtures.ts` (new shared fixtures of the four test files, in the pattern of `tests/desktop/renderer/orders/ordersViewFixtures.ts`)

## Selection

Rule: the mirrored test files of each changed production file under `tests/desktop/renderer/review/`, plus every test file that imports a changed module (`desktop/renderer/app.tsx`, `desktop/renderer/merge/useSidecarTask.ts`), found by searching `tests/desktop` for the import specifiers; `mount.test.tsx` and `main.test.tsx` reach `app.tsx` through `mount.tsx`.

Selection: `tests/desktop/renderer/review/` (6 files), `tests/desktop/renderer/app.test.tsx`, `app.settings.test.tsx`, `app.convert.test.tsx`, `app.status-banner.test.tsx`, `main.test.tsx`, `mount.test.tsx`, `tests/desktop/renderer/merge/useSidecarTask.test.tsx`.

## Commands

| Step | Command | Exit code | Findings |
|---|---|---|---|
| Format | `npx prettier --write` over the changed files | 0 | every file `(unchanged)` on the final pass |
| Lint | `npx eslint` over the changed files | 0 | 0 |
| Type check | `npx tsc --noEmit` | 0 | 0 (proves the `TaskMethod` member and the typed `review.*` calls) |
| Tests | launcher `jest` suite with the selection | 0 | 89 passed, 0 failed |
| Architecture | `npm run lint:arch` | 0 | 0 violations |

## Existing-test dispositions (conflict 14)

All unchanged and passing: the four tests of `app.test.tsx` (each still sees `statusListeners.size` equal to 2, because `ReviewView` reads status through the shared Merge port), both tests of `app.settings.test.tsx`, `app.convert.test.tsx`, `app.status-banner.test.tsx` (the view renders no `status` role), `useSidecarTask.test.tsx`, `mount.test.tsx`, and `main.test.tsx`.

## Notes

- The view loads `review.rows.list` on mount once the sidecar is ready (as `OrdersView` loads its lists), after a successful approve-all, and after the build task ends in any outcome, because a cancelled or failed build keeps the transactions it already committed.
- A list result without a row array (the default `{task_id}` result of the fake client) shows the alert `The review list could not be read.` and an empty list without throwing.
- Debugging-only coverage read (not a gate): a scoped run over `desktop/renderer/review/**/*.{ts,tsx}` reported 100% statements, branches, functions, and lines for all six files.
- Logical line counts: largest new production file 212 (`ReviewRow.tsx`), largest new test file 479 (`ReviewView.test.tsx`); every new file is below 500.
