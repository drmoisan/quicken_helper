# Code Review: Target and Walmart Session Sync and Receipt Import (#69)

---

**Review Date:** 2026-12-06
**Reviewer:** feature-review agent
**Feature Folder:** `.dev/active/0069-target-walmart-sync-receipts`
**Base Branch:** `origin/epic/all-in-one-helper-integration` at merge base `337f4ebd77681bc6b1e7e9e1abd90e5378ebdb0c` (equal to the base tip)
**Head Branch:** `feature/target-walmart-sync-receipts-69-r4` at `3530b2d563c6cf5874592f98fb308f087875d41c`
**Review Type:** R4 re-audit (full feature review) after remediation cycle 2 (merge of sibling #68 into the feature branch); epic #62 child 7, fast mode, `child_ci: integration_only`, review mode concurrent; no pull request and no workflow run

---

## Executive Summary

`git diff 337f4eb..3530b2d` lists 292 files, 26290 insertions, and 521 deletions: 27 new and 4 modified Python production files, 24 new and 11 modified TypeScript production files (four type-only), 20 new contract JSON files, the `pypdf` dependency with its lock file, tests, evidence, and agent-memory notes. Because the merge base equals the base tip, the diff is exactly the #69 delta on top of the merged #65 and #68.

The #69 implementation passed review at `1056fe6` and, after the #65 merge, at `01b2fba` (`code-review.2026-12-06T01-35.md`). Between `01b2fba` and `3530b2d`, the source and test files of the branch that changed are the union files only: `dispatcher.py`, `context.py`, `catalog.py`, `useSidecarTask.ts`, `v1-methods.ts`, `jest.config.cjs`, and twelve test files. The reviewer read the full diff of each union file against the base tip. Every change against #65 and #68 is additive; the removed lines are literal counts, docstring or test-title lines, the base `system.`-only renderer filter (replaced by `MAIN_ONLY_METHODS`, a #69 change), and the categorize types moved to `v1-categorize.ts` (a #69 change reviewed at `1056fe6`). No #65 or #68 source or test path appears in the branch diff.

`MIGRATION_PROVIDERS` keeps the base-tip order and appends the adapters provider. `MigrationRegistry.ordered` computes run order from the package dependency graph with a `(not core, name)` tie-break (`quicken_helper/storage/migrations.py`, `_package_order`), so the tuple position of a provider has no effect on run order; the selection test asserts the resulting order (core, categorization, orders, orders.adapters, splits).

No Blocker. The Minor and Nit findings carried from the first review are unchanged because their files are byte-identical to the reviewed head; the advisory Warning on `v1-methods.ts` moves from 739 to 745 lines.

**Top 3 risks:**
1. Live-site correctness of the retailer profiles and payload key names is unverified (spec D5, risk K1).
2. The frozen sidecar has not been built with `pypdf` (risk K6), and neither the adapters nor the splits migration has run on PostgreSQL; both run on the integration pull request only.
3. `desktop/shared/protocol/v1-methods.ts` is at 745 lines; the next child that adds methods may approach the 800-line hard limit.

**PR readiness recommendation:** **Ready** — no blocking finding.

---

## Findings Table

| Severity | File | Location | Finding | Recommendation | Rationale | Evidence |
|---|---|---|---|---|---|---|
| Warning | `desktop/shared/protocol/v1-methods.ts` | whole file | 745 logical lines: at or above the 700-line advisory tier (739 before this merge; the increase is the #68 review entries auto-merged from the base). Non-blocking. | Move the remaining method map into per-family type modules (as done for `v1-order-sync.ts`, `v1-categorize.ts`, and `v1-review.ts`) before the next child adds methods. | The remaining epic children add methods to the same file. | reviewer logical line count (`splitlines`) |
| Minor | `desktop/main/index.ts` | `createRetailerSync`, `isFillOffered: () => true` | Carried from the first review (file unchanged). Every `login_required` status reports `fillOffered: true`; no value is inserted unless `orders.sync.login_secret` returns `enabled: true`. Non-blocking. | Derive `isFillOffered` from the last status result, or document the field as "a fill will be attempted". | The field name suggests a stored login exists. | `code-review.2026-12-06T00-39.md` |
| Minor | `quicken_helper/sidecar/order_sync_login.py` | `store_login` | Carried from the first review (file unchanged). The opt-in is written before the credential writes; a vault failure leaves `store_password` true with no stored login. Non-blocking. | Reset the opt-in on a vault failure, or state the outcome in the spec. | Panel state after a vault outage. | `code-review.2026-12-06T00-39.md` |
| Nit | `quicken_helper/orders/adapters/receipts/reconcile.py`, `receipts/parser.py` | uncovered arcs | 2 statements and 8 branch arcs uncovered (98.80% / 89.71% and 100% / 97.50%), above the thresholds. | Add cases when the receipt grammar is next extended (risk K9). | Completeness of the reconciliation branches. | `coverage-per-file.2026-12-06T01-58.md` |
| Info | `quicken_helper/storage/catalog.py` | `MIGRATION_PROVIDERS` | The tuple keeps the base-tip entries in place and appends `adapters_migrations.register`. Run order is derived by `MigrationRegistry.ordered` (topological, `(name != CORE_PACKAGE, name)` tie-break), so the planner's tuple reorder has no runtime effect. Both downstream packages depend only on core and have disjoint tables. | None. | Verifies the planner's claim that run order is independent of tuple order. | `quicken_helper/storage/migrations.py` lines 183-239; `test_storage_selection.py` order assertion |
| Info | `quicken_helper/sidecar/dispatcher.py` | handler table | Union order `ORDERS_HANDLERS`, `AMAZON_ORDER_HANDLERS`, `CATEGORY_HANDLERS`, `ORDER_SYNC_HANDLERS`, `RECEIPT_HANDLERS`, `CATEGORIZE_HANDLERS`, `REVIEW_HANDLERS`. Method names are disjoint, so no later mapping overrides an earlier one; the handshake test pins all 51 sorted names. | None. | Dict-merge order would matter only for duplicate keys. | `test_dispatcher_messages_validate`, `test_handshake_lists_sorted_d3_methods` |

No Blocker.

---

## Implementation Audit

### Python implementation audit

#### What changed well

- `context.py` keeps the #65 Amazon services and the #68 `default_review_repository` and `review_repository` field verbatim; #69 adds `default_credential_store`, `default_sync_history`, and two fields (0 removed lines against the base tip).
- `default_sync_history` builds the repository per request over `default_orders_database`, so no engine is cached past a `settings.update`.
- `catalog.py` imports `sync_history_migrations` directly; the adapters package `__init__.py` remains import-free, so the catalog does not load the adapters or `pypdf`.

#### Typing and API notes

- Pyright strict reports 0 errors on the merged tree. `SidecarServices` gains two keyword-default factory fields; existing callers, including the #65 and #68 tests, are unaffected.

#### Error handling and logging

- Unchanged from the first review.

### TypeScript implementation audit

#### What changed well

- `v1-methods.ts` keeps the #68 `ReviewMethodMap` extension and `REVIEW_METHOD_NAME_RECORD` spread; `methodNameRecord` is typed `Record<MethodName, true>`, so a missing or extra key fails `tsc`.
- `MAIN_ONLY_METHODS` is applied to the merged method list; the #68 `review.*` methods and `orders.amazon.import` stay renderer-callable, and the allowlist of 46 equals 51 minus the five main-only methods.
- `TaskMethod` holds `orders.receipts.import`, `orders.amazon.import`, and `review.splits.build`.

#### Type safety and maintainability

- No `any`, no suppression, no new npm dependency; ESLint, tsc, and dependency-cruiser report 0 findings on the merged tree.

---

## Test Quality Audit

### Reviewed test and QA artifacts

- Union test diffs against the base tip: `tests/sidecar/test_sidecar_contract.py`, `test_sidecar_context.py`, `test_sidecar_main.py`, `test_sidecar_dispatcher.py`, `sidecar_harness.py`, `tests/storage/test_storage_catalog.py`, `test_storage_selection.py`, `test_storage_postgres_integration.py`, `tests/desktop/contracts/protocol-v1.contract.test.ts`, `tests/desktop/shared/ipc/channels.test.ts`, `tests/desktop/shared/protocol/v1-methods.test.ts`, `tests/desktop/renderer/app.test.tsx`.
- `.dev/active/0069-target-walmart-sync-receipts/evidence/qa-gates/final-qc-python-static.2026-12-06T01-55.md`, `final-qc-typescript-static.2026-12-06T01-56.md`, `final-qc-pytest.2026-12-06T01-56.md`, `final-qc-jest.2026-12-06T01-57.md`, `coverage-per-file.2026-12-06T01-58.md`, `scope-check.2026-12-06T01-58.md`, `privacy-tree-scan.2026-12-06T02-01.md`, `self-review.2026-12-06T02-02.md`, `phase-gate.P1.2026-12-06T01-54.md`; `evidence/other/merge-staging.2026-12-06T01-59.md`; `evidence/remediation-baseline/merge-inventory.2026-12-06T01-45.md`.

### Quality assessment prompts

- **Determinism:** the contract `Session` uses `FIXED_TIME` for the sync-history clock and an in-memory credential store; no wall-clock wait, timer, or random source in the union lines.
- **Isolation:** `drive_all_methods` sends each of the 51 methods once through one in-memory session; the categorizer and reviewer drive steps run after the #69 and #65 methods.
- **Speed:** pytest 31.90 s for 3761 tests; Jest 6 s for 1067 tests.
- **Diagnostics:** the provider-tuple test and the ordered package list fail with the list difference when a provider is missing; the count tests name the expected value.
- **Gap noted:** none new. The vault-failure case of `set_login` remains untested (Minor, carried). The PostgreSQL leg of the five-provider migration run is pending integration CI.

---

## Security / Correctness Checks

| Check | Status | Evidence |
|---|---|---|
| No secrets in code | ✅ PASS | Fixtures use `synthetic-user` and `synthetic-password`; reviewer privacy range scan `337f4eb..3530b2d` and executor tree scan report PRV001-PRV012 all 0. |
| Stored-login secret confined to the main process | ✅ PASS | `orders.sync.login_secret` in `MAIN_ONLY_METHODS`; contract test pins the five main-only names. |
| No secret or content in logs | ✅ PASS | Log-capture tests unchanged and passing. |
| No unsafe subprocess or command construction | ✅ PASS | No `subprocess` use added. |
| Merge did not alter #65 or #68 behavior | ✅ PASS | No #65 or #68 path in the branch diff; their registrations, services, migrations, methods, and tests are present and pass in the merged suite. |
| Migration run order | ✅ PASS | Independent of tuple order (see Info finding). |
| Commit trailers | ✅ PASS | No `Claude-Session:` line in any of the 15 branch commits (OD-29). |

---

## Research Log

No external research was required. Evidence is the branch diff, the base-tip diff of each union file, `quicken_helper/storage/migrations.py`, and the final-QC artifacts of the merged tree.

---

## Verdict

The second merge resolution is a clean union: the #65, #68, and #69 registrations, services, migrations, methods, sources, and tests are all present; #65 and #68 code is unchanged; migration run order is independent of the provider tuple; and every other #69 file is identical to the head that passed the earlier reviews. The merged tree passes the full final QA with coverage at or above the Phase 0 figures and every changed production file at or above 85% / 75%. There is no Blocker; one advisory-tier Warning and the carried Minor items remain. The change is ready for the child's DONE.
