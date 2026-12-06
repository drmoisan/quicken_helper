# Remediation Inputs: amazon-export-adapter (#65), cycle 1

Review-Verdict: REMEDIATION_REQUIRED
Remediation-Path: full
Remediation-Mode: proportionate

- Opened by: review_outcomes[1] (the HALT_NON_REMEDIABLE review at head `cc75526a4f47fe90d3acfbfffe20df8b66bbffac`, reclassified by owner directive OD-26 to an autonomous finding)
- Source inputs: `.dev/active/0065-amazon-export-adapter/remediation-inputs.2026-12-05T15-03.md` (Finding 1) and `.dev/active/0065-amazon-export-adapter/feature-audit.2026-12-05T15-03.md`
- Integration branch: `epic/all-in-one-helper-integration`

## Blocking Findings

### Finding 1: unit-price-and-item-tax-not-shown

- Remediability: autonomous
- Finding-Scope: contained
- Description: user-story criterion U2 requires each item to show description, quantity, unit price, line total, and item tax, exact to the cent. The Orders view item line (`desktop/renderer/orders/OrdersView.tsx`, `OrderDetail` item `li`) renders only description, quantity, and line total. `OrdersOrderItem` (`desktop/shared/protocol/v1-methods.ts`) already carries `unit_price` and `item_tax`.
- Required change: additively show each item's unit price and item tax on the item line, through the existing `amountText` helper, with tests in `tests/desktop/renderer/orders/OrdersView.test.tsx`.

## Scope Constraints (owner directive OD-26)

- Files #64-owned and permitted for this cycle: `desktop/renderer/orders/OrdersView.tsx` and `tests/desktop/renderer/orders/OrdersView.test.tsx` only (fixtures in `tests/desktop/renderer/orders/ordersViewFixtures.ts` only if unavoidable; name the reason in the plan).
- No other #64 file may be edited. Existing Orders view behavior must not change: every existing assertion keeps passing without edit. Keep the existing item text node unchanged and add the new text in an added child element, so existing exact-text queries are unaffected.
- OD-24 stays in force (per-order imports, no emulated atomicity).
- Jest coverage of `OrdersView.tsx` must stay at 100 percent (repository baseline).
