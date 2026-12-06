# Task Check [P1-T8] (remediation cycle 2)

Timestamp: 2026-12-06T01-52
Command: npx prettier --check desktop/shared/protocol/v1-methods.ts desktop/renderer/merge/useSidecarTask.ts; npx eslint desktop/shared/protocol/v1-methods.ts desktop/renderer/merge/useSidecarTask.ts; npm run typecheck (exit code read in a second run); wc -l desktop/shared/protocol/v1-methods.ts
EXIT_CODE: 2
Output Summary:
- Exit codes: prettier 0; eslint 0; typecheck 2 (deferred findings, see below).
- Changed file: `desktop/shared/protocol/v1-methods.ts`. Kept the HEAD imports and re-exports of `./v1-categorize` and `./v1-order-sync`, then the MERGE_HEAD import of `REVIEW_METHOD_NAME_RECORD`, `ReviewMethodMap`, and `SplitMode` from `./v1-review`; `methodNameRecord` keeps the six `orders.receipts.import` and `orders.sync.*` entries followed by `...REVIEW_METHOD_NAME_RECORD`. `MethodMap extends ReviewMethodMap`, the module docstring, and every other declaration unchanged. Marker lines: 0.
- Prettier: `All matched files use Prettier code style!` ESLint: 0 problems for this file and for `useSidecarTask.ts` (the [P1-T7] deferred ESLint errors are cleared).
- `npm run typecheck`: 6 errors, all `TS1185: Merge conflict marker encountered.` in `tests/desktop/shared/ipc/channels.test.ts` and `tests/desktop/shared/protocol/v1-methods.test.ts` (resolved by [P1-T9]); no error in `v1-methods.ts` (no missing or duplicate `methodNameRecord` key).
- Logical line count of `v1-methods.ts`: 745 (file ends with one line terminator). At most 800; above 700, recorded for [P2-T6] as an advisory Warning.
- Selection (`tests/desktop/shared/`, `tests/desktop/contracts/`): deferred to [P1-T10], because the two test files above still hold markers.
