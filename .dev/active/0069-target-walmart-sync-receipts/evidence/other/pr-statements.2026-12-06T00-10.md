# Pull Request Statements for Issue 69 ([P6-T5])

Timestamp: 2026-12-06T00-10
Command: none (statements compiled from `spec.md`, `evidence/other/pypdf-premises.2026-12-05T14-13.md`, `evidence/baseline/upstream-contract.2026-12-05T13-50.md`, and the plan)
EXIT_CODE: 0
Output Summary: Statements for the author of the epic integration pull request (`epic/all-in-one-helper-integration` into `main`) and for the orchestrator. Fast mode: this child opens no pull request of its own; each item below is carried into the integration pull request body.

## 1. Runtime dependency `pypdf` (E13)

- Package: `pypdf` 7.2.0, constraint `^7.2.0` under `[tool.poetry.dependencies]` in `pyproject.toml`; `poetry.lock` updated.
- Licence: BSD-3-Clause (package metadata `License-Expression: BSD-3-Clause`, recorded in [P1-T4]).
- Reason: the receipt import accepts a PDF receipt (spec D4); `pypdf` extracts its text layer in memory (`quicken_helper/orders/adapters/receipts/pdf_text.py`, the only module that imports it, enforced by `test_pypdf_imported_only_by_pdf_text`). No other dependency was added.

## 2. Known risk K1 (high)

Retailer URLs, capture rules, login and challenge patterns, and payload key names cannot be verified in development or CI (spec D5). The first real sync may end in `error(no_expected_payload)` or `error(unknown_shape)`. Mitigation: the sync fails closed; a value-free shape report is written to the local log and the sync-history row; the retailer profile and the key mapping are each isolated in one module for a follow-up change.

## 3. Owner questions K2 and K3

- K2: retailer terms of use may restrict automated access to account pages. The design loads pages in the user's own session and reads only responses the page itself requested. Owner decision requested.
- K3: the repository has no `LICENSE` file (spec D6); `pypdf` is BSD-3-Clause, which carries a notice obligation for a distributed build. No licence or notice file is added by this feature. Owner decision requested.
- Further owner question carried from the spec: whether the panel should display the value-free shape report (D9 keeps it out of the renderer).

## 4. `JsonRpcClient` log change ([P4-T5], risk K8)

`JsonRpcClient.handleLine` in `desktop/main/json-rpc-client.ts` now logs `{ length }` in place of `{ line }` for a malformed line and for an unrecognized message, so no sidecar output text (which can hold receipt or order content) reaches the main-process log. This changes a log payload only; no method, schema, channel, or bridge member changed. The test `logs malformed lines at warn and drops them` was updated accordingly.

## 5. Merged names used ([P0-T4])

All rows of spec `## Upstream Contract (merged)` were `as specified`: `Order`, `OrderItem`, `OrderCharge` (`quicken_helper/orders/model.py`); `evaluate_order`, `OrderInvariantError` with attribute `check` (`quicken_helper/orders/invariants.py`); `OrderSourceAdapter` (`quicken_helper/orders/adapter.py`); `OrderImportService`, `import_from`, `ImportSummary` (`quicken_helper/orders/import_service.py`); `SidecarServices.orders_backend`, `SidecarState.require_orders`, `read_settings`, `update_settings` (`quicken_helper/sidecar/context.py`); `CredentialStore`, `InMemoryCredentialStore`, `retailer_password_key`, `set_retailer_password` (`quicken_helper/credentials/`); `MIGRATION_PROVIDERS` (`quicken_helper/storage/catalog.py`); `ORDER_SOURCES`, `validateOrderSources` (`desktop/renderer/orders/sources.ts`).

## 6. Owner directive OD-25 and its effect

- Directive (scope narrowing): a receipt or order that does not reconcile is not imported.
- Effect: an order or receipt is stored only when it passes every construction check of the merged child 3 `Order` (and, for a receipt, has no parse flag); any other is reported as a not-imported entry `{order_identifier, reason, flags, stated}` (spec D14), shown in the panel and stored in the sync-history row, and not stored as an order. No review flag is stored. No child 3 (issue 64) file is edited. The import service's one transaction per order is accepted.
- One edit outside this child's own modules: `MIGRATION_PROVIDERS` in child 1's `quicken_helper/storage/catalog.py` gains `sync_history_migrations.register` (the `retailer_sync_history` table), with the catalog, selection, and Postgres-integration tests updated.

## 7. CI checks pending on the integration pull request `(pending integration CI)`

- `Desktop packaging smoke`: proves the frozen sidecar starts with `pypdf` bundled.
- `Privacy scan`: range mode over the commits and tree mode with the owner patterns (the local tree scan in [P6-T4] ran the generic rules only and found nothing).
- `quality-checks7 / Code Quality & Tests (3.13)`, including the integration-lane test `tests/storage/test_storage_postgres_integration.py` `test_postgres_migrations_apply_once` (run by `Postgres integration (Linux)`).
- `desktop / TypeScript toolchain`.

## 8. Packaging fix rule

When `Desktop packaging smoke` fails because the frozen sidecar lacks a module that `pypdf` imports lazily, the fix is one `--hidden-import <module>` argument in the `package:sidecar` script of `package.json`. No such need was recorded in this child, so `package.json` is unchanged.

## 9. Owner rules for the integration pull request

The integration pull request body and every commit carry no session link (owner rule), use the repository noreply identity, and hold only synthetic examples (no personal data, credential, or real order data).
