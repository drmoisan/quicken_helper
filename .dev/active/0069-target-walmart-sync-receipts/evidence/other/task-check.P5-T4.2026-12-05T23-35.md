# Task check [P5-T4] - 2026-12-05T23-35 (UTC)

Task: receipt import panel (`receipts/receiptImportParams.ts`, `receipts/receiptImportState.ts`, `receipts/ReceiptImportPanel.tsx`), the `receipt` entry of `ORDER_SOURCES`, the `retailerSyncProductionFiles` array in `jest.config.cjs`, and the tests named by the plan.

## Commands and results

| Step | Command | Exit | Findings |
|---|---|---|---|
| Format | `npx prettier --check desktop/renderer tests/desktop/renderer jest.config.cjs` | 0 | 0 |
| Lint | `npx eslint --max-warnings 0 desktop/renderer/orders desktop/renderer/merge/useSidecarTask.ts tests/desktop/renderer/orders tests/desktop/renderer/app.test.tsx jest.config.cjs` | 0 | 0 |
| Type check | `npx tsc --noEmit` | 0 | 0 |
| Architecture (diagnostic) | `npm run lint:arch` | 0 | 0 violations (91 modules, 289 dependencies) |
| Tests | `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest tests/desktop/renderer` | 0 | 51 suites, 612 tests passed |

Selection rule: the mirrored tests of the changed files, the Grep hits for `sources`, `OrdersView`, `useSidecarTask`, and `FakeQuickenHelperApi` (all under `tests/desktop/renderer`), and the created and edited test files. `jest.config.cjs`: a Grep of `tests/` finds no reader, so it selects no test. The selection includes `orders/OrdersView.test.tsx`, `orders/OrdersView.pairing.test.tsx`, `orders/sources.test.ts`, `orders/sources.receipts.test.ts`, `orders/receipts/*.test.ts(x)`, `merge/*` (readers of `useSidecarTask`), and `app.test.tsx`.

## Coverage-mode run over the Phase 4 and Phase 5 selections

- Command: `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest tests/desktop/main tests/desktop/shared/retailer-sync tests/desktop/shared/ipc tests/desktop/preload tests/desktop/renderer tests/desktop/contracts --coverage`
- EXIT_CODE: 1
- Output Summary: 88 suites, 932 tests passed, 0 failed. Every one of the 22 files of `retailerSyncProductionFiles` reports 100% statements, branches, functions, and lines, so no threshold failure names a file of the array. The only threshold messages name `desktop/shared/clock.ts` (0% lines and branches), a pre-existing file outside this feature whose test (`tests/desktop/shared/clock.test.ts`) is not in the Phase 4 or Phase 5 selections; the exit code 1 comes from those two messages only. `sources.ts`, `useSidecarTask.ts`, and `OrdersView.tsx` are at 100%.

## Plan-named tests present

- `receiptImportParams.test.ts`: `builds text params`, `builds pdf_base64 params from a file`, `rejects an oversize file before reading it` (the read spy records no call), `omits empty merchant and date`.
- `receiptImportState.test.ts`: `moves through each state from the task result` (it.each), `failed carries the reason`.
- `ReceiptImportPanel.test.tsx`: `renders the text area, file input, fields, and Import`, `imported view shows the numbered lines and kinds`, `not_imported view shows the reason, flags, stated amounts, and every line`, `failed view shows the pdf reason` (it.each over `encrypted_pdf`, `no_text_layer`, `invalid_pdf`), `too_large text shows the failed state`, `no dialog or prompt is opened during an import` (`window.alert`, `confirm`, `prompt` spies and the fake's `openFile` and `saveFile` records hold no call).
- `sources.receipts.test.ts`: `registry holds the receipt entry from its own component file`.
- `app.test.tsx`: `renders the Orders view inside the Merge provider` also asserts the `receipt` region.

Additional tests: exact-cap file accepted, multi-chunk base64 encoding, malformed-result it.each (14 shapes), imported view without an identifier, no stated amounts, oversize file starts no task, clearing the file input, running state.

## Deviation

`desktop/renderer/merge/useSidecarTask.ts`: `orders.receipts.import` added to the `TaskMethod` union so the receipt panel reuses the shared task hook (one line). Not named by the plan.

All test data is synthetic (`EXAMPLE MARKET`, `receipt-0000000000000000`, `%PDF-synthetic`).
