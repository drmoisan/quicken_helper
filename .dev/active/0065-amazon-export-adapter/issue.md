# amazon-export-adapter (Issue #65)

- Date captured: 2026-12-03
- Author: repository owner
- Status: Promoted -> .dev/active/0065-amazon-export-adapter/ (Issue #65)

- Issue: #65
- Issue URL: https://github.com/drmoisan/quicken_helper/issues/65
- Last Updated: 2026-12-03
- Work Mode: full-feature
- Epic: #62 (all-in-one-helper), integration branch epic/all-in-one-helper-integration

## Problem / Why

Amazon purchases appear in Quicken as single transactions that often cover several items in different categories. The all-in-one helper (epic #62) needs itemized Amazon orders in the retailer-neutral order model (decision E6) so that the matcher can pair each charge with a Quicken transaction and later children can categorize and split it. Amazon publishes the user's order history through its official account-data export ("Request Your Data"), which is the only Amazon source in this epic (decision E7); session-based Amazon sync is out of scope.

## Proposed Behavior

- A new `OrderSourceAdapter` implementation under `quicken_helper/orders/adapters/amazon/` reads the official Amazon account-data export, selected by the user as a ZIP archive or as an extracted folder, and parses its order-history CSV files plus the return and refund files when the export contains them.
- Each row maps into the E6 model: `Order`, `OrderItem` (description, quantity, unit price, line total, item tax, returned flag), `OrderCharge` per shipment or payment amount, and refunds linked to the returned item. Amounts parse to `Decimal` exactly; an order in a currency other than USD is skipped and counted (spec PD-10).
- Orders dated before the sync start date setting (default 2025-01-01, decisions E3 and E6) are skipped.
- Import runs through the idempotent import service of child 3, so re-importing the same export creates no duplicates.
- Malformed files or unexpected columns fail fast with a precise error, raised while the export is read and before any order is written. A failure or cancellation during saving may leave earlier orders saved (per-order transactions of the child 3 import service, owner directive OD-24); re-importing the same export repairs it.
- An additive sidecar method (decision E12, `protocol_version` stays `1.0`) imports an export as a long-running task with progress and cancellation, with schema, example, and contract tests on both sides.
- The renderer registers an Amazon import panel in `desktop/renderer/orders/sources.ts` with its own component files (decision E14), using the existing preload file-dialog bridge.

## Acceptance Criteria (early draft)

- [ ] The Amazon adapter implements `OrderSourceAdapter` and reads a ZIP archive or an extracted folder of the official export.
- [ ] Every documented order-history column used by the mapping parses into the E6 model with exact `Decimal` amounts; non-USD orders are skipped and counted.
- [ ] Per-shipment or per-payment amounts map to `OrderCharge` entries, several per order where the export lists several.
- [ ] Returned and refunded items are marked and linked to their refunds when the export carries return and refund files.
- [ ] Orders before the sync start date setting are skipped.
- [ ] Re-importing the same export is idempotent through the child 3 import service.
- [ ] Malformed or unexpected columns fail fast with a precise error before any order is written; an interrupted import is repaired by re-importing the same export.
- [ ] An additive sidecar method imports an export as a long-running task with progress and cancellation, with schema, example, and contract tests on both sides.
- [ ] An Amazon import panel is registered in the Orders view source registry and uses the existing file-dialog bridge.
- [ ] All fixtures are synthetic and held as in-memory bytes; no temporary files.

## Constraints & Risks

- The repository is public: fixtures are hand-built synthetic CSV and archive content with invented order numbers, products, amounts, and dates; never a real export.
- The export layout is controlled by Amazon and can change; the adapter validates the header set and fails fast on drift.
- Depends on child 1 (storage and settings) and child 3 (order model, adapter interface, import service, Orders view registry).
- Coverage thresholds of `CLAUDE.md` apply per new or modified production file.

## Test Conditions to Consider

- [ ] Unit coverage of column mapping, Decimal parsing, date filtering, return linking, and header validation
- [ ] Idempotent re-import against in-memory SQLite through the child 3 import service
- [ ] Sidecar contract tests in Python and TypeScript for the new method

## Next Step

- [ ] Promote to GitHub issue (feature request template)
- [ ] Create `.dev/active/amazon-export-adapter/` folder from the template
