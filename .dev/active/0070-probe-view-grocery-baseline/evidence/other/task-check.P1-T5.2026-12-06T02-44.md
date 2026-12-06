# Task Check: [P1-T5] TypeScript test files (cycle 3)

Timestamp: 2026-12-06T02-44
Command: npx prettier --check <the four files> ; npx eslint <the four files>
EXIT_CODE: 0
Head: 687716065fe7bcbc45aa7020b5471b7c8e9c544d (pre-merge head; merge in progress)
Output Summary:

## Files resolved and `it` case counts

Count rule: lines that start an `it(` or `test(` call, on each parent (`git show`) and in the merged file.

| File | Branch | Tip | Merged | Markers | Lines |
|---|---|---|---|---|---|
| `tests/desktop/contracts/protocol-v1.contract.test.ts` (conflicted) | 8 | 7 | 8 | 0 | 704 |
| `tests/desktop/renderer/app.test.tsx` (conflicted) | 6 | 5 | 6 | 0 | 147 |
| `tests/desktop/shared/ipc/channels.test.ts` (conflicted) | 3 | 3 | 3 | 0 | 79 |
| `tests/desktop/shared/protocol/v1-methods.test.ts` (auto-merged, checked) | 5 | 5 | 5 | 0 | 112 |

- `protocol-v1.contract.test.ts`: the fixture imports of both sides (`orderSyncFixtures`, `groceryMethodFixtures`, `categorizeMethodFixtures`, `reviewMethodFixtures`) are present; `methodFixtures` holds the `...orderSyncFixtures` spread followed by the `probe.run` entry; `added methods are a subset of METHOD_NAMES` is kept with `ADDED_METHODS` and its length pin of 6. The integration tip renamed the allowlist test to `renderer allowlist equals method map keys minus main-only methods` and rewrote its body over `MAIN_ONLY_METHODS`; this branch had not changed that test, so the tip's name and body are kept. Its assertion `METHOD_NAMES.length - 5` equals the five entries of `MAIN_ONLY_METHODS`.
- `app.test.tsx`: the Orders test keeps this branch's `statusListeners.size` value of 4 and the integration tip's assertions on the `Sources` region; the comment names both reasons. The other three pins of 4, `renders the Probe and Grocery Report views with a fake client`, and `renders the Split review view with a region name distinct from the Orders review` are present.
- `channels.test.ts`: the allowlist length pin sat inside the conflict hunk (48 on the branch, 46 on the tip). It is set to 52: 57 method schema files minus the 5 entries of `MAIN_ONLY_METHODS`. P1-T7 records the derivation with the other pins. The tip's channel constants and main-only rejections are kept.
- `v1-methods.test.ts`: holds every `it` case of both parents and the tip's added `arrayContaining` assertion. The test title and `expectedCount` (51 on both parents) are set in P1-T7.
- No two constants share one name with different values. No test was deleted, skipped, or weakened. No merged test file exceeds 800 lines; `protocol-v1.contract.test.ts` is at 704 lines (advisory tier).

## Checks

- The three conflicted files hold no conflict marker and are staged.
- Prettier (check): exit 0. ESLint: exit 0, 0 findings (log `SCRATCH/issue-70-r3-p1t5-eslint.log`).

## Deferred to P1-T7

- `typecheck` and the Jest selection, which need a tree with no unmerged path and the pins of P1-T7.
