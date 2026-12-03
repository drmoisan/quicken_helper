# Upstream Fallbacks (Issue #49)

Timestamp: 2026-12-03T10-38
Command: reconciliation of spec `## Required Upstream Payload Fields` against the merged contracts (see `evidence/baseline/upstream-contracts.2026-12-03T10-38.md`)
EXIT_CODE: 0
Output Summary: No spec field is ABSENT, so no spec fallback (disabled "Why not matched?", omitted category save, omitted column or details line) applies. The renamed and derived fields below are upstream names that govern under the reconciliation rule.

## Fallbacks Applied

None.

## Reconciled Substitutions (not fallbacks)

| Spec field | Upstream mechanism | Dependent control | Follow-up |
|---|---|---|---|
| `explain_bank_index` / `result.reason` | `match.transactions.list` with `include_reasons: true`; reason = `nonmatch_reason` of the bank row whose `index` equals the stored bank index | "Why not matched?" (enabled) | None required. |
| `match.categories.run` `qif_count`, `excel_count` | totals derived as `unmatched_qif_count + pair_count` and `unmatched_excel_count + pair_count` | Category summary line | None required. |
| `session.save` result `transaction_count` | `transactions_written`, which may be null (normalized workbook) | Save status line | None required. |
| Bridge `invoke` rejection | `InvokeOutcome` `{ ok: false, error }` | D4 handling | None required. |
| Status values | `SidecarStatusStore` snapshot; actions enabled only at `ready` | Every action control | None required. |
