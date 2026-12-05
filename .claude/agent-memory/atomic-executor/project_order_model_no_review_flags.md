---
name: order-model-no-review-flags
description: Child 3 Order has no review-flag field and its constructor rejects unreconciled subtotal/total; epic children assuming "import flagged orders with amounts unchanged" stop at Phase 0
metadata:
  type: project
---

The merged child 3 order model (`quicken_helper/orders/model.py`, #64) has no review-flag field, the `orders` table has no flag column, and `OrderImportService` takes an adapter (input at construction) with no flags and writes one transaction per order. `Order.__post_init__` runs `evaluate_order`, which raises `OrderInvariantError` when the stated subtotal or total does not reconcile and every operand is present. Opt-in is `retailers.<id>.store_password` (child 1), not a new settings key.

**Why:** Issue #69 execution stopped at [P0-T4] on 2026-12-05 with `premise_falsified`: its spec requires unreconciled orders imported "with the review flag and amounts unchanged".

**How to apply:** At preflight or Phase 0 of any epic child that stores flagged or unreconciled orders (receipts, retailer sync, categorization), check the plan says where flags live and how a non-reconciling order is constructed; otherwise raise it before execution. Related: [[storage-catalog-registration]].
