# Code Review: Order Model and Matcher (#64)

---

**Review Date:** 2026-12-05
**Reviewer:** feature-review agent
**Feature Folder:** `.dev/active/0064-order-model-matcher`
**Base Branch:** `origin/epic/all-in-one-helper-integration` (merge base `e2066673b79942f9dc1fb5b0d5baf8a7da14205e`)
**Head Branch:** `feature/order-model-matcher-64-r1` at `cecc2f7a973bead9d7dc674a040168bc8f3f2fd7`
**Review Type:** Initial review

---

## Executive Summary

The branch adds epic #62 child 3: the order model with construction-time invariants, idempotent order import and persistence registered through the storage catalog, a pure bipartite-component matcher with manual pair and unpair, six `orders.*` sidecar methods with JSON schemas and examples, and an Orders view in the renderer. The diff is 155 files (13197 insertions, 127 deletions), of which 22 Python and 7 TypeScript files are production code. Evidence reviewed: the final-QC artifacts at 2026-12-05T05-57, the per-file coverage table, the scope check, the self-review, the AC verification, the range-mode privacy scan, and direct inspection of the matching, service, handler, and context modules.

Implementation quality is high: the matcher is pure and small, the sign convention is applied in one function, amounts are exact `Decimal` values throughout, and every changed production file measures 100% line and branch coverage. One correctness defect was found in the sidecar wiring that the unit tests do not exercise: the cached `OrdersBackend` is not invalidated by a `settings.update`.

**What changed:**
`quicken_helper/orders/` (model, invariants, adapter and transaction-source protocols, QIF source, schema, migrations, order and match repositories, import service), `quicken_helper/orders/matching/` (targets, candidates, assign, service), `quicken_helper/sidecar/` (`handlers_orders.py`, `payloads_orders.py`, `OrdersBackend` and `require_orders` in `context.py`, dispatcher table), `quicken_helper/storage/catalog.py` (one migration provider appended), 19 contract files plus additive `common.schema.json` `$defs`, `desktop/renderer/orders/` (view, reducer, format, source registry), `app.tsx`, `v1-methods.ts`, `useSidecarTask.ts`, and `jest.config.cjs` per-file thresholds.

**Top 3 risks:**
1. The cached orders backend keeps the old database and `sync_start` after a `settings.update` (blocking finding below).
2. The orders migrations have not run on PostgreSQL; `test_postgres_migrations_apply_once` runs in the integration lane only (pending integration CI).
3. The `CCard` sign convention (OD1) is not verified against a real export (recorded residual risk in the spec).

**PR readiness recommendation:** **Needs Revision** — one blocking, autonomous, contained correctness finding in the sidecar orders wiring; everything else is ready.

---

## Findings Table

| Severity | File | Location | Finding | Recommendation | Rationale | Evidence |
|---|---|---|---|---|---|---|
| Blocker | `quicken_helper/sidecar/context.py` | `SidecarState.require_orders`, `default_orders_backend` (lines 209-239, 330-348) | `orders-backend-stale-after-settings-update`: `require_orders` builds the `OrdersBackend` once (database from `default_foundation().selector().database()`, `sync_start` from the settings at that moment) and caches it in `SidecarState.orders_backend` for the process lifetime. No code resets the field (search for `orders_backend` assignments: only `require_orders`). `FoundationServices.update_settings` invalidates the selector on a `storage.*` change, which disposes the old engine's pool, but SQLAlchemy reconnects a disposed engine on next use, so `orders.*` keep reading and writing the previously selected database while `storage.status` reports the new one. A change of `orders.sync_start_date` through `settings.update` is not applied to `orders.list` status, `orders.match.run`, or `orders.match.pair` until the sidecar restarts. | Drop the cached backend whenever `settings.update` succeeds (or whenever the selector is invalidated), for example by clearing `state.orders_backend` in the `settings.update` handler after a successful update, or by keying the cache on the selector's current `Database` and `sync_start`. Add sidecar tests: after `settings.update` changing `storage.*`, the next `orders.*` call builds a new backend; after changing `orders.sync_start_date`, `orders.list` reports `excluded` for an order dated before the new start. | Orders and matches can be split across two storage engines without notice, which the epic storage design rules out, and spec OD8 and rule 1 bind matching to the sync-start setting. | `quicken_helper/sidecar/context.py` 330-348; `quicken_helper/sidecar/foundation_services.py` 157-188 (`update_settings`, `self._selector.invalidate()`); `quicken_helper/storage/database.py` 67-73 (`dispose` closes pooled connections only); Grep for `orders_backend` in `quicken_helper/` and `tests/` |
| Minor | `quicken_helper/sidecar/handlers_orders.py` | `_manual_error` (lines 92-95) | Refusals that concern the target (`unknown_target`, `order_excluded`, `target_already_matched`, `target_not_matched`) are answered with `data.param` set to the empty string. | Name a parameter (for example `target_position` or `order_id`) so that `data.param` is always a request field, as in other `ParamReader` errors. | The spec states -32602 failures carry `{param, reason}` in the existing form; an empty name gives the client nothing to highlight. | Inspection; spec `## Protocol surface` |
| Nit | `quicken_helper/sidecar/handlers_orders.py` | `handle_orders_get` (lines 136-168) | `list_matches()` and `list_reviews()` are each read twice per request (once in `_matched_and_reviewed`, once for the per-order filter), and `_review_rows` loads every order through `targets_by_ref`. | Read each list once and reuse it. | Each call opens a connection and reads whole tables; cost grows with the order history. | Inspection |
| Info | `quicken_helper/storage/catalog.py` | `MIGRATION_PROVIDERS` | The storage foundation now imports `quicken_helper.orders.migrations`, so the lower layer names a feature package. | None for this child; it is the registration point the plan chose (`project_storage_catalog_registration.md`). Later children add one entry each. | Recorded so later children follow the same pattern. | Diff of `catalog.py`; `test_migrations_module_imports_only_storage_primitives` |
| Info | `quicken_helper/sidecar/handlers_orders.py` | `handle_match_run` | The loaded QIF is read twice per run (once synchronously for the -32004 check, once inside the task). | None required; the read is in memory. | The double read keeps the -32004 check before the task starts as the spec requires. | Inspection |

One Blocker. No Major findings. No file at or above 700 logical lines (largest changed covered file 555), so there is no file-size Warning row.

---

## Implementation Audit

### Python implementation audit

#### What changed well

- `match_orders` builds the candidate graph and assigns only components of exactly one target and one key, using a union-find in `_components`; results are sorted, so the property tests for permutation invariance and single use hold by construction.
- `charge_sign_amount` is the only place the sign is applied (OD1), and `in_window` is inclusive at both ends as specified.
- `OrderMatchService.run` checks cancellation immediately before `replace_auto_results`, so a cancelled run writes nothing, and `progress.finish()` runs on every exit path.
- `pair` checks the refusal reasons in the order the protocol lists them and skips the date window only, as OD6 states.
- Pure modules import no storage, sidecar, or I/O module, enforced by `test_matching_purity.py`.

#### Typing and API notes

- Frozen, ordered dataclasses for `TargetRef`, `MatchPair`, `ReviewItem`, `PinnedPair`, `Rejection`; `Literal` aliases for kinds, reasons, and statuses; no `Any`, `cast`, or suppression in the inspected production modules.
- New public surface: the `orders` package, `OrdersBackend`, `SidecarServices.orders_backend`, `SidecarState.require_orders`, and six protocol methods. Pre-existing method schemas are unchanged.

#### Error handling and logging

- Domain errors (`OrderInvariantError`, `OrderSourceError`, `ManualMatchError`) map to -32602, -32004, and -32002 with tests. `StorageUnavailableError` in `require_orders` maps to -32002 and leaves nothing cached, so a later call retries. The gap is the opposite case: a successful build is never discarded (Blocker above).

### TypeScript implementation audit

#### What changed well

- `ordersReducer.ts` and `ordersFormat.ts` are pure; `OrdersView` reuses `useSidecarTask`, `TaskStatusBar`, and the Merge port, so `App` adds no status listener (`app.test.tsx` asserts the listener count).
- `MethodMap` entries mirror the new `$defs`; `METHOD_NAMES` derives the allowlist, so main and preload need no edit.

#### Type safety and maintainability

- Readonly types for every payload; no `any`, `as unknown as`, `Date`, `Math.random`, or timers in `desktop/renderer/orders/`; dependency-cruiser 0 violations.

#### Error handling and logging

- Failed calls render an alert through `describeTaskError`; cancellation sends `task.cancel` and shows the cancelled state (tested with fake timers).

---

## Test Quality Audit

The unit evidence is complete for the specified behavior: 2316 pytest tests and 624 Jest tests pass, Hypothesis properties cover the model (S-5) and the matcher (S-23), and every changed production file is at 100% line and branch coverage. The gap is behavioral rather than coverage-related: no test sends `settings.update` and then an `orders.*` request, so the stale-backend defect is not exercised.

### Reviewed test and QA artifacts

- `tests/orders/matching/test_assign.py`, `test_match_properties.py` — window bounds, ambiguity, implied targets, and six matcher properties.
- `tests/orders/matching/test_orders_match_service.py` — run persistence, manual pair reasons, unpair rejection, cancellation.
- `tests/sidecar/test_sidecar_handlers_orders.py`, `test_sidecar_handlers_orders_match.py` — protocol behavior, -32002/-32004/-32006/-32007 paths, backend caching and storage-not-ready retry.
- `tests/desktop/renderer/orders/OrdersView.test.tsx`, `OrdersView.pairing.test.tsx` — list, detail, run with progress and cancel, pair and unpair.
- `.dev/active/0064-order-model-matcher/evidence/qa-gates/final-qc-pytest.2026-12-05T05-57.md`, `final-qc-jest.2026-12-05T05-57.md`, `coverage-per-file.2026-12-05T05-57.md` — full-suite pass and per-file coverage.
- `.dev/active/0064-order-model-matcher/evidence/qa-gates/privacy-range-scan.2026-12-05T06-03.md` — range and tree privacy scans exit 0.

### Quality assessment prompts

- **Determinism:** derandomized Hypothesis, injected clocks, Jest fake timers.
- **Isolation:** a new in-memory database per test; fakes at protocol boundaries only.
- **Speed:** full pytest run 26 s; full Jest run 76 s.
- **Diagnostics:** assertions compare complete structures.

---

## Security / Correctness Checks

| Check | Status | Evidence |
|---|---|---|
| No secrets in code | ✅ PASS | Range-mode privacy scan to `cecc2f7` (reviewer run) and tree scan: PRV001-PRV012 all 0. |
| No unsafe subprocess or command construction | ✅ PASS | No subprocess use in the change. |
| Input validation at boundaries | ✅ PASS | Params readers reject unknown keys and invalid values; `validateOrderSources` validates the registry. |
| Error handling remains explicit | ✅ PASS | Domain errors mapped to JSON-RPC codes with tests; no broad `except`. |
| Configuration / path handling is safe | ❌ FAIL | The orders backend ignores storage and sync-start setting changes after its first use (Blocker). |
| Synthetic data only | ✅ PASS | Fixtures and examples use `example-retailer`, `SYN-ORDER-` identifiers, and letter-only keys; no `.qif`, `.csv`, `.db`, or `.sqlite` file added. |

---

## Research Log

No external research was required. The SQLAlchemy behavior that a disposed engine opens new connections on next use is standard `Engine.dispose()` behavior; the repository's `Database.dispose` only calls `engine.dispose()`.

---

## Verdict

The order model, matcher, persistence, protocol surface, and Orders view meet the spec and the repository policies, with clean toolchain runs and full coverage. The change is not ready for the child's DONE because the cached orders backend survives `settings.update`: after a storage change the `orders.*` methods keep using the old database, and a new sync start date is ignored until restart. The fix is small and local to the sidecar wiring, plus two sidecar tests; a re-review of that delta is sufficient afterwards.
