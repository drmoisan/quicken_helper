# Execution Stop ([P0-T4])

Timestamp: 2026-12-05T09-17
Command: [P0-T4] upstream contract re-read (see `evidence/baseline/upstream-contract.2026-12-05T09-17.md`)
EXIT_CODE: 1
Stop condition: `premise_falsified` upstream name (`## Stop Conditions` of the plan; spec `## Upstream Contract Assumptions` rule)
Last checked task: [P0-T3]
Output Summary: [P0-T4] found two assumptions that cannot be adapted without changing behavior stated in the spec. Execution stopped before [P1-T1]; no production or test file was changed.

## Falsified Premises

1. Review-flag field on a stored order (spec row `A review-flag field on a stored order`). The merged child 3 model has no flag: `Order` in `quicken_helper/orders/model.py` has no flag attribute, the `orders` table in `quicken_helper/orders/schema.py` has no flag column, and `OrderImportService.import_from` accepts no flags. Criteria that depend on stored flags:
   - spec `### Retailer adapters and import`: an order whose line totals do not sum to the stated subtotal, or whose parts do not give the stated total, "is imported with the review flag `unreconciled` and with its amounts unchanged".
   - spec `### Receipt parsing`: a receipt with any flag other than `merchant_missing` or `date_missing` "is passed to the import service with its flags".
   - spec `### Outputs`: "Orders, items, charges, and review flags stored through the child 3 import service."
   - user-story F7: "A flagged receipt that has a merchant and a date is stored for review with its flags".
2. Import of an order whose stated amounts do not reconcile. `Order.__post_init__` runs `evaluate_order` (`quicken_helper/orders/invariants.py`), which raises `OrderInvariantError` for `items_subtotal` and `order_total` mismatches whenever every operand is present. A Target or Walmart order with a subtotal or total mismatch, and a receipt flagged `unreconciled` that keeps its stated subtotal and total with quantity 1 on every item, cannot be constructed, so they cannot be imported "with amounts unchanged". The same check rejects a reconciled receipt whose deposits lie outside the stated subtotal when deposits are mapped to separate items (the spec fallback for the missing deposit link).

## Adaptations Considered and Rejected

- Setting `subtotal` or `total` to `None` for a flagged order makes the checks unverified, but changes the stored amounts; the spec requires amounts unchanged.
- Storing flags in a new table owned by this feature, or adding a flag column to child 3's `orders` table, is a design change outside the plan's file set and task list (and outside the `### Staging` feature paths), which the executor may not introduce.
- Dropping the flags from storage contradicts the cited criteria.

## Further Findings for the Planner (not stop conditions on their own)

- `OrderImportService` writes each order in its own transaction; it is not atomic per submission as the spec assumed. The plan's parse-everything-first design still keeps an unknown shape from importing anything.
- No tip field and no labelled fee entries: `Order.fees` is a scalar, so the fallback "a fee entry labelled `tip`" cannot keep its label.
- The per-retailer opt-in already exists as `retailers.<id>.store_password` (child 1 settings, written through `settings.update`; `apply_retailer_password_policy` deletes the password when it turns off). The plan's key `retailer_sync.<retailer>.password_fill_enabled` would duplicate it. `CredentialKey` has a fixed `password` label per retailer and no user-name key.
- Child 1 exposes no sidecar method that writes a credential, so the six-method set of the plan applies.
- Migration registration for `retailer_sync_history` ([P2-T4]) requires adding a provider to `MIGRATION_PROVIDERS` in `quicken_helper/storage/catalog.py` and updating `tests/storage/test_storage_catalog.py` (and the order-dependent storage selection tests), which lie outside the `### Staging` feature paths.
- `sources.ts` entries use `label`, not `title`.

## Required Planner Action

Return to the planner with these facts. A revision needs a decision on where review flags are stored and how an order whose stated amounts do not reconcile is represented given child 3's construction invariants (for example a child 3 change, or a feature-owned flag table with a defined amount mapping), and it must add the staging paths for `quicken_helper/storage/catalog.py` and its tests.
