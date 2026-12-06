# Task check P3-T2

Timestamp: 2026-12-05T14-35
Task: [P3-T2] Amazon import panel under `desktop/renderer/orders/amazon/` and one `ORDER_SOURCES` entry.

Changed files:
- desktop/renderer/orders/amazon/AmazonImportPanel.tsx (new; component)
- desktop/renderer/orders/amazon/amazonImportState.ts (new; state reducer)
- desktop/renderer/orders/amazon/amazonImportApi.ts (new; API adapter)
- desktop/renderer/orders/sources.ts (one `OrderSourceEntry`, id `amazon`; the E14 registry entry)
- tests/desktop/renderer/orders/amazon/AmazonImportPanel.test.tsx (new)
- tests/desktop/renderer/orders/amazon/amazonImportState.test.ts (new)
- tests/desktop/renderer/orders/amazon/amazonImportApi.test.ts (new)
- tests/desktop/renderer/orders/amazon/amazonImportFixtures.ts (new; synthetic payloads)
- tests/desktop/renderer/orders/sources.test.ts (test `ORDER_SOURCES ships empty` renamed to `ORDER_SOURCES ships one entry, the Amazon source`; asserts exactly one entry with id `amazon`)
- tests/desktop/renderer/orders/OrdersView.test.tsx (test renamed to `renders the empty-registry text for an empty source list`; passes an explicit empty `sources` list)

Selection rule: the mirrored test files of the changed production files (`tests/desktop/renderer/orders/amazon/`, `tests/desktop/renderer/orders/sources.test.ts`) plus every test file that imports a changed module: `OrdersView.test.tsx`, `OrdersView.pairing.test.tsx`, and `ordersViewFixtures.ts` (through `OrdersView.tsx`, which imports `sources.ts`), and `tests/desktop/renderer/app.test.tsx` (renders the default `ORDER_SOURCES`). The selection is the folder `tests/desktop/renderer/orders` plus `tests/desktop/renderer/app.test.tsx`.

## Steps

Command: npx prettier --write desktop/renderer/orders tests/desktop/renderer/orders
EXIT_CODE: 0
Output Summary: rewrote 2 test files (amazonImportApi.test.ts, amazonImportFixtures.ts); the loop restarted from format.

Command: npx eslint desktop/renderer/orders desktop/renderer/merge/useSidecarTask.ts tests/desktop/renderer/orders
EXIT_CODE: 0
Output Summary: first pass 0 errors, 3 `security/detect-object-injection` warnings in amazonImportApi.ts; fixed by reading fields through a `Map` (no suppression); the loop restarted from format.

Command: npx prettier --check desktop/renderer/orders desktop/renderer/merge/useSidecarTask.ts tests/desktop/renderer/orders
EXIT_CODE: 0
Output Summary: All matched files use Prettier code style.

Command: npx eslint desktop/renderer/orders desktop/renderer/merge/useSidecarTask.ts tests/desktop/renderer/orders
EXIT_CODE: 0
Output Summary: 0 findings.

Command: npm run typecheck
EXIT_CODE: 0
Output Summary: tsc --noEmit reported 0 errors.

Command: npm run lint:arch
EXIT_CODE: 0
Output Summary: no dependency violations found (72 modules, 215 dependencies cruised); the panel has no Node or Electron import.

Command: sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest tests/desktop/renderer/orders tests/desktop/renderer/app.test.tsx
EXIT_CODE: 0
Output Summary: 9 suites passed; 65 passed, 0 failed. Includes the fake-bridge panel tests (selection with filter `{ name: "Amazon export", extensions: ["zip"] }`, progress, cancel with the partial-import note, result summary, precise error with file, column, and row and the partial-import note, failed cancel request, unreadable result), the updated `sources.test.ts` and `OrdersView.test.tsx`, the unchanged `OrdersView.pairing.test.tsx`, and the unchanged `app.test.tsx` (`api.statusListeners.size` stays 2).

A debugging-only scoped coverage run of the same selection (collection limited to `desktop/renderer/orders`) showed 100% statements, branches, functions, and lines for the three new files and `sources.ts`; it is not gate evidence (its exit 1 came from the thresholds of files outside the scoped collection).
