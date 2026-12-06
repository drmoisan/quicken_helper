# Task Check: P1-T4 (remediation cycle 2, #70)

Timestamp: 2026-12-06T01-34
Head: cfd0462426c46aec1659632aa84ffccf659f8ec2 (pre-merge head; merge in progress)

## Files resolved

- `desktop/shared/protocol/v1-methods.ts`: three conflict hunks. Imports: the type import from `./v1-grocery` and the integration tip's import from `./v1-review` are both kept. `SettingsDocument`: `splits` takes the integration tip's `SplitMode` alias (the same two literals this branch held inline) and `grocery` keeps this branch's `GrocerySettingsDocument`; the integration tip did not change the `grocery` member against the old base, so no meaning of either side is altered. `methodNameRecord`: `"probe.run"` precedes the spread `...REVIEW_METHOD_NAME_RECORD`, which precedes `"session.load_excel"`, so the keys stay sorted. `MethodMap` (which extends `ReviewMethodMap`), its `orders.amazon.import` key, and the grocery and probe keys merged without a conflict.
- `contracts/sidecar-protocol/v1/examples/system.handshake.response.json`: one conflict hunk. The `methods` array is the sorted union: `"orders.amazon.import"`, then `"probe.run"`.

## File-size rule

- Merged logical line count of `desktop/shared/protocol/v1-methods.ts`: 795. The count does not exceed 800, so the type-only module `desktop/shared/protocol/v1-categorize.ts` is not created.

## Stop-rule check

- No method name has two different parameter or result types: the names of the two sides are disjoint.

## Commands

| Command | EXIT_CODE | Result |
|---|---|---|
| `grep -c -E '^(<<<<<<<\|=======\|>>>>>>>)'` over the two files | 1 | 0 marker lines in each file |
| `wc -l desktop/shared/protocol/v1-methods.ts` | 0 | 795 |
| `node -e` reading the handshake example | 0 | parses; 29 method names; the array equals its sorted copy |
| `npx prettier --check desktop/shared/protocol/v1-methods.ts` | 0 | formatted |
| `npx eslint desktop/shared/protocol/v1-methods.ts` | 0 | no finding |
| `git add` of the two files | 0 | no unmerged index entry remains for them |

Note: the contract example files are outside the scope of the repository `format:check` script; a direct Prettier check of the handshake example reports a style difference that exists on both sides and is not part of this merge.

## Deferred to P1-T9

- `npm run typecheck` and the Jest selection (`tests/desktop/contracts/`, `tests/desktop/shared/`): the test files still hold conflict markers.

Output Summary: both files resolved keeping both sides, no marker, staged; `v1-methods.ts` at 795 lines, no split; type check and tests deferred to P1-T9.
