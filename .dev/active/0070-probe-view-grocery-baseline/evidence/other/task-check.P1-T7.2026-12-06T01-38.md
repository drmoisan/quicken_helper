# Task Check: P1-T7 (remediation cycle 2, #70)

Timestamp: 2026-12-06T01-38
Head: cfd0462426c46aec1659632aa84ffccf659f8ec2 (pre-merge head; merge in progress)

## Files resolved

- `tests/desktop/contracts/protocol-v1.contract.test.ts`: one conflict hunk (the fixture imports). The imports of `./grocery-fixtures` and of the integration tip's `./reviewFixtures` are both kept. `methodFixtures` merged without a conflict and holds `...categorizeMethodFixtures`, `...reviewMethodFixtures`, `...groceryMethodFixtures`, the `orders.amazon.import` entry, and the `probe.run` entry. `ADDED_METHODS` keeps its length pin of 6.
- `tests/desktop/shared/ipc/channels.test.ts`: one conflict hunk, the allowlist length pin (40 on this branch, 42 on the integration tip). Resolved to the value derived on the merged tree, 48; P1-T9 records the derivation.
- `tests/desktop/shared/protocol/v1-methods.test.ts`: one conflict hunk, `expectedCount` (43 on this branch, 45 on the integration tip). Resolved to the value derived on the merged tree, 51; P1-T9 records the derivation.

## Case counts (lines that open an `it` case)

| File | This branch | Integration tip | Merged |
|---|---|---|---|
| `tests/desktop/contracts/protocol-v1.contract.test.ts` | 8 | 7 | 8 |
| `tests/desktop/shared/ipc/channels.test.ts` | 3 | 3 | 3 |
| `tests/desktop/shared/protocol/v1-methods.test.ts` | 5 | 5 | 5 |

Each merged count is at least the count of each side. No constant of one name carries two values other than the two count pins, which P1-T9 derives.

## File size

- `tests/desktop/contracts/protocol-v1.contract.test.ts`: 692 lines. It does not exceed 800, so no test was moved.

## Commands

| Command | EXIT_CODE | Result |
|---|---|---|
| `grep -c -E '^(<<<<<<<\|=======\|>>>>>>>)'` over the three files | 1 | 0 marker lines in each file |
| `npx prettier --check` over the three files | 0 | All matched files use Prettier code style! |
| `npx eslint` over the three files | 0 | no finding |
| `sh SCRATCH/issue-70-r2-counts.sh` with the `it` pattern over the three files | 0 | the table above |
| `git add` of the three files | 0 | no unmerged index entry remains for them |

## Deferred to P1-T9

- `npm run typecheck` and the Jest selection (`tests/desktop/contracts/`, `tests/desktop/shared/`).

Output Summary: the three files are resolved keeping every test and fixture of both sides, hold no marker, and are staged; format and lint clean; type check and tests deferred to P1-T9.
