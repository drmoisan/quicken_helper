# Deviation Note: Upstream Reconciliation (Issue #49)

Timestamp: 2026-12-03T10-38
Command: plan-versus-merged-code comparison at [P0-T1]
EXIT_CODE: 0
Output Summary: The plan predates the merged upstream code (PRs #51, #52, #53). Execution conforms to the merged code; the spec is not edited. Each deviation below is non-blocking.

| Plan or spec assumption | Merged code | Execution choice |
|---|---|---|
| `invoke` rejects with a D4 error; fake scripts "D4 rejections" | `invoke` resolves `InvokeOutcome` `{ ok, result \| error }` | The `MergeApi` port keeps the bridge signature; the fake scripts `{ ok: false, error }` outcomes; the test `resolves failed when invoke rejects` covers both an `ok: false` outcome and a rejected promise (mapped to -32603). |
| `openFile` returns `string \| null` | returns `string[] \| null` | The views use the first path. |
| Status is a property `status` with four values | `SidecarStatusStore` (`subscribe`, `getSnapshot`) over `onStatus`/`getStatus`, eight states plus `unavailable` and null | The port carries a `statusStore` with `subscribe` and `getSnapshot`; the root wiring reuses the banner's store, so no second `onStatus` listener exists. The fake's `setStatus` publishes a snapshot. |
| `explain_bank_index` param and `result.reason` | `include_reasons: true` and `bank[].nonmatch_reason` | "Why not matched?" sends `match.transactions.list` with `{ include_reasons: true }` and shows the reason of the row with the stored index. `valueEqualRows.test.tsx` asserts the request params and that the shown reason is the reason of index 1, not index 0. |
| `session.save` `target: "qif"` / `"excel_categories"`, `path` | `target: "merged_qif"` / `"normalized_excel"`, `output_path` | Upstream names are sent. |
| Save result `path`, `transaction_count` | `output_path`, `transactions_written` | Upstream names are read. |
| Excel `id`, `first_split.*` | `txn_id`, `splits[0].*` | Upstream names are read. |
| Category run `qif_count`, `excel_count` | `unmatched_qif_count`, `unmatched_excel_count` | Totals derived as unmatched plus `pair_count`. |
| Load stats `parse_stats` | `stats` (nullable) | Upstream name; the statistics line is omitted when `stats` is null. |
| D4 text "with the sidecar message" | `message` is the fixed code name; detail in `data.detail` | The views pass `message`, followed by `: <data.detail>` when `data.detail` is a string. |
| Kebab-case file names (`typescript.md`) | n/a | The spec file names are kept (plan `## Open Questions / Notes`). |
