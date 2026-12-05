# Remediation Inputs: order-model-matcher (#64)

Review-Verdict: REMEDIATION_REQUIRED
Remediation-Path: full
Remediation-Mode: proportionate

- Base: `origin/epic/all-in-one-helper-integration` (merge base `e2066673b79942f9dc1fb5b0d5baf8a7da14205e`)
- Reviewed head: `cecc2f7a973bead9d7dc674a040168bc8f3f2fd7`
- Review artifacts:
  - `.dev/active/0064-order-model-matcher/policy-audit.2026-12-05T06-08.md`
  - `.dev/active/0064-order-model-matcher/code-review.2026-12-05T06-08.md`
  - `.dev/active/0064-order-model-matcher/feature-audit.2026-12-05T06-08.md`

One finding is autonomous and contained. The full path applies because the natural fix point is the `settings.update` handler or `FoundationServices.update_settings`, which are outside the branch diff.

## Blocking Findings

### Finding 1: orders-backend-stale-after-settings-update

- Severity: Blocker
- Files: `quicken_helper/sidecar/context.py` (`SidecarState.require_orders`, `default_orders_backend`), `quicken_helper/sidecar/handlers_settings.py` or `quicken_helper/sidecar/foundation_services.py` (`FoundationServices.update_settings`), tests under `tests/sidecar/`
- Description: `SidecarState.require_orders` builds the `OrdersBackend` on the first `orders.*` request and caches it for the sidecar process lifetime. The backend holds the `Database` returned by `default_foundation().selector().database()` at that time and the `sync_start` read from the settings at that time. Nothing resets `SidecarState.orders_backend` (its only assignment is in `require_orders`). When `settings.update` changes `storage.*`, `FoundationServices.update_settings` invalidates the selector, whose `Database.dispose` only closes pooled connections; SQLAlchemy reopens connections on the old engine on next use. The `orders.*` methods therefore keep reading and writing the previously selected database while `storage.status` reports the new one, which splits order data across two engines. A change of `orders.sync_start_date` is likewise not applied to `orders.list` status, `orders.match.run`, or `orders.match.pair` until the sidecar restarts, although spec rule 1 and OD8 bind exclusion to the setting. No test sends `settings.update` followed by an `orders.*` request.
- Resolution: discard the cached backend after every successful `settings.update` (or at least after one that changes `storage.*` or `orders.*`), for example by setting `context.state.orders_backend = None` in the `settings.update` handler, so the next `orders.*` request rebuilds it from the current selector and settings. Add sidecar tests: (a) after a `settings.update` that changes `storage.*`, the next `orders.*` call invokes the backend factory again; (b) after a `settings.update` that moves `orders.sync_start_date` past an order's date, `orders.list` reports that order `excluded` and `orders.match.pair` refuses it with `order_excluded`. Keep the existing behavior that a storage-not-ready build caches nothing.
Remediability: autonomous
Remediability-Evidence: The sidecar context, the settings handler, and the in-memory orders harness are all in the repository; the fix and its tests can be written and verified locally with the existing fakes, with no external service, owner decision, or CI run.
Finding-Scope: contained

## Non-Blocking Notes (not remediation items)

- `handlers_orders._manual_error` answers target refusals with an empty `data.param` (Minor).
- `handle_orders_get` reads the match and review tables twice per request (Nit).
- Pending integration CI, non-blocking under `child_ci: integration_only`: `Postgres integration (Linux)` for the orders migrations, the owner-pattern leg of `Privacy scan`, and the renderer build.
