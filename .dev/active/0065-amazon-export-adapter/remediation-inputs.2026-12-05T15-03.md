# Remediation Inputs: amazon-export-adapter (#65)

Review-Verdict: HALT_NON_REMEDIABLE
Remediation-Path: full

- Base: `origin/epic/all-in-one-helper-integration` (merge base `31e0ea028d6401993e8132d82cf971756691e0bc`)
- Reviewed head: `cc75526a4f47fe90d3acfbfffe20df8b66bbffac`
- Review artifacts:
  - `.dev/active/0065-amazon-export-adapter/policy-audit.2026-12-05T15-03.md`
  - `.dev/active/0065-amazon-export-adapter/code-review.2026-12-05T15-03.md`
  - `.dev/active/0065-amazon-export-adapter/feature-audit.2026-12-05T15-03.md`

No finding is autonomous, so no remediation plan target is created. The verdict routes to the halt path pending an owner decision.

## Blocking Findings

### Finding 1: unit-price-and-item-tax-not-shown

- Severity: Blocker
- Files: `desktop/renderer/orders/OrdersView.tsx` (line 95, item line of the order detail; #64-owned, not in the branch diff); `tests/desktop/renderer/orders/OrdersView.test.tsx`
- Description: the `user-story.md` criterion "After an import, each Amazon order shows its items with description, quantity, unit price, line total, and item tax, with every amount exact to the cent" is PARTIAL. The adapter stores `unit_price`, `line_total`, and `item_tax` exactly, and `orders.get` returns all three (`OrdersOrderItem`, `desktop/shared/protocol/v1-methods.ts` lines 271-279), but the Orders view renders only description, quantity, and line total. No plan task covers the display. Plan v1.2 P3-T2 names the `ORDER_SOURCES` entry as the only change to a #64 file, and OD-24 restricts #63 and #64 edits to the named additive ones, so the display change is outside the permitted scope of this branch. The Amazon panel lists no orders, so the criterion cannot be met inside the #65-owned files without a design change outside the spec.
- Resolution: the owner decides one of: (a) authorize an additive edit of `OrdersView.tsx` (show `unit_price` and `item_tax` on each item line through the existing `amountText`) with a test in `OrdersView.test.tsx`, on this branch or as a follow-up item of the epic; (b) defer the display to a later child and amend or move the criterion; (c) accept the criterion as met by the stored and returned data. After (a) on this branch, the change is a contained remediation and U2 is re-reviewed.
Remediability: human_decision_required
Remediability-Evidence: The display fix requires editing a file owned by child #64 that the recorded directive OD-24 and plan task P3-T2 exclude from this branch, so only the owner can widen the scope, move the work to another item, or amend the criterion.
Finding-Scope: contained

## Non-Blocking Notes (not remediation items)

- AC15 (`Privacy scan` CI job and CI toolchains) is pending integration CI under `child_ci: integration_only`; it is not a finding.
- A missing or unlistable export folder is reported as `ExportLayoutError` (-32004) instead of `OSError` (-32003) because `os.walk` ignores errors; the comment in `context.py` `amazon_export_source` states otherwise (Minor).
- `_result` in `adapter.py` re-derives the imported set from `order_date >= sync_start` instead of from the service (Minor).
- `Product Name` is trimmed although the spec says "Kept as exported" (Nit).
- `desktop/shared/protocol/v1-methods.ts` is at 755 logical lines, in the 700-line advisory tier (Warning).
