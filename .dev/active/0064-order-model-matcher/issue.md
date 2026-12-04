# order-model-matcher (Issue #64)

- Date captured: 2026-12-03
- Author: repository owner
- Status: Promoted -> .dev/active/0064-order-model-matcher/ (Issue #64)

- Issue: #64
- Issue URL: https://github.com/drmoisan/quicken_helper/issues/64
- Last Updated: 2026-12-03
- Work Mode: full-feature
- Epic: #62 (all-in-one-helper), integration branch epic/all-in-one-helper-integration

## Problem / Why

The all-in-one helper epic (#62) needs one retailer-neutral representation of itemized orders and a
reliable way to pair each order's charges with the Quicken transactions that paid for them. Without a
shared order model, every retailer adapter (Amazon, Target, Walmart, receipts) would define its own
shapes, and the categorizer and split builder would have nothing stable to consume. Without a matcher,
an itemized order cannot be attached to the bank transaction whose amount must be split by category.

## Proposed Behavior

- `quicken_helper/orders/`: the retailer-neutral model `Order`, `OrderItem`, `OrderCharge`, and refunds
  linked to the returned item, with exact `Decimal` amounts and invariants enforced at construction
  (item totals against subtotal, charges against total, zero tolerance for exact data, and an explicit
  flag where a source omits a value). `OrderSourceAdapter`, the interface every retailer adapter and the
  receipt input implement. An import service that upserts idempotently keyed by retailer and order
  identifier through a repository class and a storage migration under decision E2. A pluggable
  transaction-source interface whose first implementation reads Quicken transactions from QIF exports
  through the existing `quicken_helper/data_model` QIF objects.
- `quicken_helper/orders/matching/`: pure matching logic that pairs order charges to Quicken
  transactions by exact amount (with the QIF purchase sign convention stated in the spec), with the
  transaction date from the order date through 5 days after; one order may match several per-shipment
  charges; refunds match credit transactions; ambiguous candidates are flagged for review, never
  guessed; a paired transaction is not reused. Matches are persisted. Orders before the sync start
  date setting (default 2025-01-01) are excluded.
- Sidecar methods (decision E12, additive, `protocol_version` stays `1.0`): orders list and detail, a
  match run as a long-running task, match list, and manual match and unmatch by identifier, with
  schemas, examples, and contract tests on both sides.
- Renderer: an Orders view under `desktop/renderer/orders/` listing orders and match status, plus the
  source registry `desktop/renderer/orders/sources.ts` (decision E14), shipped with an empty registry
  and tests for registration.

## Acceptance Criteria (early draft)

- [ ] The order model enforces its amount invariants at construction with exact `Decimal` arithmetic and flags omitted source values explicitly.
- [ ] `OrderSourceAdapter` and the transaction-source interface are defined, and the QIF transaction source reads Quicken transactions through the existing data model.
- [ ] Order import is idempotent by retailer and order identifier, persisted through a repository class and a registered storage migration.
- [ ] The matcher pairs charges and refunds to transactions by exact amount within the order date through 5 days after, flags ambiguity, never reuses a paired transaction, and excludes orders before the sync start date; property-based tests cover these invariants.
- [ ] Sidecar methods for orders, match runs, match listing, and manual match and unmatch are additive, with schemas, examples, and contract tests on both sides.
- [ ] The Orders view lists orders with match status, and the source registry ships empty with registration tests.

## Constraints & Risks

- Depends on child 1 (storage-settings-foundation) for the storage interface, migrations registry, and settings (decisions E2 and E3).
- Public repository: every example and fixture is synthetic.
- Exact decimal arithmetic for every amount; string-encoded decimals across the sidecar protocol.

## Test Conditions to Consider

- [ ] Unit coverage areas: model invariants, matcher rules, repository upserts on in-memory SQLite.
- [ ] Integration scenarios: none locally; Postgres tests are integration-marked and run in CI only.
- [ ] CLI/API examples: sidecar request and response examples under `contracts/sidecar-protocol/v1/`.

## Next Step

- [ ] Promote to GitHub issue (feature request template)
- [ ] Create `.dev/active/order-model-matcher/` folder from the template
