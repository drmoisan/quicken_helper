# Task Check — [P5-T3]

Timestamp: 2026-12-05T04-33
Command: sh SCRATCH/issue-64-taskcheck-r1.sh ts "<changed files>" "<selection>"
EXIT_CODE: 0
Output Summary: Prettier 0, ESLint 0, typecheck 0, Jest 3 suites, 9 passed, 0 failed.

## Changed Files

- Production (edited): `desktop/renderer/app.tsx` (renders `OrdersView` inside the existing `MergeApiProvider`; JSDoc updated).
- Tests (edited): `tests/desktop/renderer/app.test.tsx` (new test `renders the Orders view inside the Merge provider`).
- Configuration (edited): `jest.config.cjs` (`ordersProductionFiles` and its spread into `perFileThresholds`).
- Documentation (edited): `CLAUDE.md` `## Architecture` (`orders` bullet); `docs/README.md` (`## Key Features` Orders view bullet, `orders/` in the `quicken_helper/` tree, Orders view in the `renderer/` comment).

## Selection and Rule

Rule: the mirrored test of `app.tsx` and every test that renders `App` (the three `app*.test.tsx` files). No test under `tests/` reads `jest.config.cjs`, `CLAUDE.md`, or `docs/README.md` (search of `tests/` for those names returned no file), so no contract test is selected for them.

- Jest: `tests/desktop/renderer/app.test.tsx`, `tests/desktop/renderer/app.convert.test.tsx`, `tests/desktop/renderer/app.status-banner.test.tsx`.

## Steps

| Step | Command | EXIT_CODE | Findings |
|---|---|---|---|
| Format | `npx prettier --check desktop/renderer/app.tsx tests/desktop/renderer/app.test.tsx jest.config.cjs` | 0 | 0 |
| Lint | `npx eslint desktop/renderer/app.tsx tests/desktop/renderer/app.test.tsx jest.config.cjs` | 0 | 0 |
| Type check | `npm run typecheck` | 0 | 0 |
| Tests | `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest <selection>` | 0 | 0 failed |

Launcher exit 75 queue timeouts (lock held by another repository's pester suite) were retried twice and are recorded as queue timeouts, not failures.

## Acceptance (BASE-anchored diffs)

- `git diff BASE -- jest.config.cjs`: adds the `ordersProductionFiles` list (four files, with a two-line comment) and the `...ordersProductionFiles` spread only (S-35).
- `git diff BASE -- CLAUDE.md`: one added line in `## Architecture` (`orders` bullet); `## Coverage Thresholds` and both threshold lines are unchanged.
- `renders the Orders view inside the Merge provider` passes; `renders the Merge view with a fake client`, `app.convert.test.tsx`, and `app.status-banner.test.tsx` are unchanged and pass.
