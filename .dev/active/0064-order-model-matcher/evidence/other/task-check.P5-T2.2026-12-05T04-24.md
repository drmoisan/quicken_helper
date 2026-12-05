# Task Check — [P5-T2]

Timestamp: 2026-12-05T04-24
Command: sh SCRATCH/issue-64-taskcheck-r1.sh ts "<changed files>" "<selection>"
EXIT_CODE: 0
Output Summary: Prettier 0, ESLint 0, typecheck 0, Jest 10 suites, 78 passed, 0 failed.

## Changed Files

- Production (new): `desktop/renderer/orders/OrdersView.tsx`.
- Production (edited): `desktop/renderer/merge/useSidecarTask.ts` (`"orders.match.run"` added to the `TaskMethod` union only).
- Tests (new): `tests/desktop/renderer/orders/OrdersView.test.tsx`.
- Test support (edited): `tests/desktop/support/fake-quicken-helper-api.ts` (default `invoke` answers `orders.list` with `{ orders: [] }` and `orders.match.list` with empty lists; every other method still resolves `{ task_id: "t" }`).

## Selection and Rule

Rule: the new view test, plus every test importing `useSidecarTask.ts` or `fake-quicken-helper-api.ts`.

- Jest: `tests/desktop/renderer/orders/OrdersView.test.tsx`, `tests/desktop/renderer/api/quicken-helper-client.test.ts`, `tests/desktop/renderer/api/sidecar-status-store.test.ts`, `tests/desktop/renderer/app.convert.test.tsx`, `tests/desktop/renderer/app.status-banner.test.tsx`, `tests/desktop/renderer/app.test.tsx`, `tests/desktop/renderer/convert/convertApiAdapter.test.ts`, `tests/desktop/renderer/merge/mergeApi.test.tsx`, `tests/desktop/renderer/merge/mergeSourceScan.test.ts`, `tests/desktop/renderer/merge/useSidecarTask.test.tsx`.

## Steps

| Step | Command | EXIT_CODE | Findings |
|---|---|---|---|
| Format | `npx prettier --check <files>` | 0 | 0 |
| Lint | `npx eslint <files>` | 0 | 0 |
| Type check | `npm run typecheck` | 0 | 0 |
| Tests | `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest <selection>` | 0 | 0 failed |

## Restart

- Before the first check, ESLint reported `security/detect-object-injection` (warning) on the column-name key lookup of a table cell and `react/display-name` (error) on the test's anonymous panel component. The cell key became the column position, and the panel factory returns a named function `SourcePanel`; no suppression was added.
- The first check failed one test, `run matching shows task progress and its message`: it held the progressbar element and asserted `aria-valuenow` after the second (indeterminate) progress notification, which updates the same element in place. The test now reads the attribute value before that notification. The check restarted from step 1; the pass above is clean.
- Launcher exit 75 queue timeouts (lock held by other repositories) were retried.

## Coverage Probe (informational)

An extra Jest run of `tests/desktop/renderer/orders` with `--coverage` collected over `desktop/renderer/orders/**` (report under SCRATCH) shows 100% statements, branches, functions, and lines for `OrdersView.tsx`, `ordersFormat.ts`, `ordersReducer.ts`, and `sources.ts`. Its exit code 1 comes only from the per-file thresholds of files outside the collection (`Coverage data ... was not found`); all its tests passed. The binding coverage gate is [P6-T2].

## Acceptance

Every listed `OrdersView.test.tsx` test passes; `app.test.tsx` and `app.status-banner.test.tsx` pass with `OrdersView` mounted (no element with role `status` or `tab` is added). `useSidecarTask.test.tsx`, `TaskStatusBar.test.tsx`, `fakeMergeApi.ts`, and `mergeSourceScan.test.ts` are unchanged.
