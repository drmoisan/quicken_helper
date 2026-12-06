# Code Review: Target and Walmart Session Sync and Receipt Import (#69)

---

**Review Date:** 2026-12-06
**Reviewer:** feature-review agent
**Feature Folder:** `.dev/active/0069-target-walmart-sync-receipts`
**Base Branch:** `origin/epic/all-in-one-helper-integration` at merge base `03a3d8f185e430ecda62ae00d2297733219efd87` (equal to the base tip)
**Head Branch:** `feature/target-walmart-sync-receipts-69-r4` at `01b2fba4d4b0ad605cbc5c9c57a71c9c7cc73ca1`
**Review Type:** R4 re-audit (full feature review) after remediation cycle 1 (merge of sibling #65 into the feature branch); epic #62 child 7, fast mode, `child_ci: integration_only`, review mode concurrent; no pull request and no workflow run

---

## Executive Summary

`git diff 03a3d8f..01b2fba` lists 264 files, 24804 insertions, and 522 deletions: 27 new and 4 modified Python production files, 24 new and 11 modified TypeScript production files (four type-only), 20 new contract JSON files, the `pypdf` dependency with its lock file, tests, evidence, and agent-memory notes. Because the merge base equals the base tip, the diff is exactly the #69 delta on top of the merged #65.

The #69 implementation passed review at `1056fe6` (`code-review.2026-12-06T00-39.md`). The reviewer established that, of the #69 files, only the 15 union files differ from the reviewed head, and read the full diff of each union file against the base tip: `dispatcher.py`, `context.py`, `orders/adapters/__init__.py`, `sources.ts`, `useSidecarTask.ts`, `v1-methods.ts`, `channels.ts`, the agent-memory note, and the seven test files. Every change against #65 is additive; the removed lines are literal counts, docstring or test-title lines, and the #65 one-entry registry assertion, which is replaced by a stricter ordered four-source assertion. `OrdersView.test.tsx` resolved to the #65 version, which already contains the #69 change. The count pins equal the tree.

No Blocker. The findings carried from the first review (two Minor, one Nit, Info items) are unchanged because their files are byte-identical to the reviewed head; the advisory Warning on `v1-methods.ts` moves from 734 to 739 lines.

**Top 3 risks:**
1. Live-site correctness of the retailer profiles and payload key names is unverified (spec D5, risk K1).
2. The frozen sidecar has not been built with `pypdf` (risk K6); `Desktop packaging smoke` runs on the integration pull request only.
3. `desktop/shared/protocol/v1-methods.ts` is at 739 lines; the next child that adds methods may approach the 800-line hard limit.

**PR readiness recommendation:** **Ready** — no blocking finding.

---

## Findings Table

| Severity | File | Location | Finding | Recommendation | Rationale | Evidence |
|---|---|---|---|---|---|---|
| Warning | `desktop/shared/protocol/v1-methods.ts` | whole file | 739 logical lines: at or above the 700-line advisory tier (734 before the merge; the merge adds no line to it beyond the auto-merged #65 entries). Non-blocking. | Split the remaining method map into per-family type modules (as done for `v1-order-sync.ts` and `v1-categorize.ts`) before the next child adds methods. | The remaining epic children add methods to the same file. | reviewer logical line count (`splitlines`) |
| Minor | `desktop/main/index.ts` | `createRetailerSync`, `isFillOffered: () => true` | Carried from the first review (file unchanged since `1056fe6`). Every `login_required` status reports `fillOffered: true`; no value is inserted unless `orders.sync.login_secret` returns `enabled: true`. Non-blocking. | Derive `isFillOffered` from the last status result, or document the field as "a fill will be attempted". | The field name suggests a stored login exists. | `code-review.2026-12-06T00-39.md` |
| Minor | `quicken_helper/sidecar/order_sync_login.py` | `store_login` | Carried from the first review (file unchanged). The opt-in is written before the credential writes; a vault failure leaves `store_password` true with no stored login, and no fill happens. Non-blocking. | Reset the opt-in on a vault failure, or state the outcome in the spec. | Panel state after a vault outage. | `code-review.2026-12-06T00-39.md` |
| Nit | `quicken_helper/orders/adapters/receipts/reconcile.py`, `receipts/parser.py` | uncovered arcs | 2 statements and 8 branch arcs uncovered (98.80% / 89.71% and 100% / 97.50%), above the thresholds. | Add cases when the receipt grammar is next extended (risk K9). | Completeness of the reconciliation branches. | `coverage-per-file.2026-12-06T01-15.md` |
| Info | `tests/sidecar/test_sidecar_dispatcher.py` | `test_handshake_lists_sorted_d3_methods` docstring | Executor-recorded deviation: one docstring line changed ("the sorted names" to "the 44 sorted names") in a file of the plan's feature-only list, as [P1-T4] directs; no assertion changed. | None. | Keeps the docstring consistent with the 44-name pin; the two plan conditions could not both hold. | `scope-check.2026-12-06T01-16.md` |
| Info | `quicken_helper/sidecar/dispatcher.py` | handler table | Union order is `ORDERS_HANDLERS`, `AMAZON_ORDER_HANDLERS`, `CATEGORY_HANDLERS`, `ORDER_SYNC_HANDLERS`, `RECEIPT_HANDLERS`, `CATEGORIZE_HANDLERS`. The method names are disjoint, so no later mapping overrides an earlier one; the handshake test pins all 44 sorted names. | None. | Dict-merge order would matter only for duplicate keys. | `test_dispatcher_messages_validate`, `test_handshake_lists_sorted_d3_methods` |
| Info | `tests/desktop/renderer/orders/sources.test.ts` | registry tests | The #65 test `ORDER_SOURCES ships one entry, the Amazon source` is replaced by an exact ordered assertion of four ids and a new test that `validateOrderSources(ORDER_SOURCES)` returns the same array. | None. | The replacement is stricter than the test it replaces. | diff against `03a3d8f` |

No Blocker.

---

## Implementation Audit

### Python implementation audit

#### What changed well

- The merge keeps the #65 Amazon surface intact: `AMAZON_ORDER_HANDLERS`, `amazon_export_source`, `default_import_amazon_export`, and the `import_amazon_export` field of `SidecarServices` are present and unchanged; #69 adds `default_credential_store`, `default_sync_history`, and the two service fields beside them (40 added lines, 0 removed in `context.py`).
- `default_sync_history` builds the repository per request over the same `default_orders_database` accessor that the orders backend uses, so no engine is cached past a `settings.update` (the class of defect found in the #64 review). `default_credential_store` returns the foundation's store, which is built on first use.
- The adapters package `__init__.py` remains import-free after the docstring union, so importing `storage/catalog.py` (which imports `sync_history_migrations`) loads neither the adapters nor `pypdf`.
- Report and skip (OD-25), the strict readers, and the stored-login handling are unchanged from the reviewed head.

#### Typing and API notes

- Pyright strict reports 0 errors on the merged tree. `SidecarServices` gains two keyword-default factory fields; existing callers, including the #65 tests, are unaffected.

#### Error handling and logging

- Unchanged from the first review: -32602 with `param` and `reason`, -32004 for unknown shapes and PDF failures, -32002 when storage or the vault is unavailable; no broad `except` added.

### TypeScript implementation audit

#### What changed well

- `ORDER_SOURCES` lists Amazon first and then the three #69 sources, and the list passes `validateOrderSources` at module load (unique ids, non-empty labels).
- `TaskMethod` in `useSidecarTask.ts` holds both `orders.amazon.import` and `orders.receipts.import`; the type is a union literal, so no runtime path changes.
- `MAIN_ONLY_METHODS` (every `system.` method, `orders.sync.submit`, `orders.sync.login_secret`) is applied to the merged method list; `orders.amazon.import` remains renderer-callable, and the allowlist of 39 equals 44 minus the five main-only methods.

#### Type safety and maintainability

- No `any`, no suppression, no new npm dependency; ESLint, tsc, and dependency-cruiser report 0 findings on the merged tree.

#### Error handling and logging

- Unchanged from the first review: main-process log records hold retailer identifiers, state names, counts, and outcome codes only.

---

## Test Quality Audit

### Reviewed test and QA artifacts

- Union test diffs: `tests/sidecar/test_sidecar_contract.py`, `test_sidecar_main.py`, `test_sidecar_dispatcher.py`, `sidecar_harness.py`, `tests/desktop/contracts/protocol-v1.contract.test.ts`, `tests/desktop/shared/ipc/channels.test.ts`, `tests/desktop/shared/protocol/v1-methods.test.ts`, `tests/desktop/renderer/orders/sources.test.ts`, `OrdersView.test.tsx`.
- `.dev/active/0069-target-walmart-sync-receipts/evidence/qa-gates/final-qc-python-static.2026-12-06T01-12.md`, `final-qc-typescript-static.2026-12-06T01-14.md`, `final-qc-pytest.2026-12-06T01-15.md`, `final-qc-jest.2026-12-06T01-15.md`, `coverage-per-file.2026-12-06T01-15.md`, `scope-check.2026-12-06T01-16.md`, `privacy-tree-scan.2026-12-06T01-19.md`, `self-review.2026-12-06T01-20.md`, `phase-gate.P1.2026-12-06T01-11.md`; `evidence/other/merge-staging.2026-12-06T01-17.md`; `evidence/remediation-baseline/merge-inventory.2026-12-06T01-04.md`.

### Quality assessment prompts

- **Determinism:** the contract `Session` uses `FIXED_TIME` for the sync-history clock and an in-memory credential store; no wall-clock wait, timer, or random source in the added lines.
- **Isolation:** `drive_all_methods` sends each of the 44 methods once through one in-memory session; the #65 Amazon import and the #69 order sync and receipt methods share it without interaction beyond the shared order store.
- **Speed:** pytest 37.22 s for 3475 tests; Jest 6 s for 996 tests.
- **Diagnostics:** the four-source registry test fails with the list difference on a missing or reordered entry; the count tests name the expected value.
- **Gap noted:** none new. The vault-failure case of `set_login` remains untested (Minor, carried).

---

## Security / Correctness Checks

| Check | Status | Evidence |
|---|---|---|
| No secrets in code | ✅ PASS | Fixtures use `synthetic-user` and `synthetic-password`; reviewer privacy range scan `03a3d8f..01b2fba` and executor tree scan report PRV001-PRV012 all 0. |
| Stored-login secret confined to the main process | ✅ PASS | `orders.sync.login_secret` in `MAIN_ONLY_METHODS`; contract test pins the five main-only names. |
| No secret or content in logs | ✅ PASS | Log-capture tests unchanged and passing in `final-qc-pytest` and `final-qc-jest`. |
| No unsafe subprocess or command construction | ✅ PASS | No `subprocess` use added. |
| Input validation at boundaries | ✅ PASS | Unchanged from the first review. |
| Merge did not alter #65 behavior | ✅ PASS | No #65 production line removed; `orders.amazon.import` registered, allowlisted, and in `TaskMethod`; #65 tests pass in the merged suite. |
| Commit trailers | ✅ PASS | No `Claude-Session:` line in any of the 12 branch commits (OD-29). |

---

## Research Log

No external research was required. Evidence is the branch diff, the base-tip diff of each union file, and the final-QC artifacts of the merged tree.

---

## Verdict

The merge resolution is a clean union: both features' registrations, services, sources, and tests are present, #65 code is unchanged beyond literal counts and the replaced single-entry assertion, and every other #69 file is identical to the head that passed the first review. The merged tree passes the full final QA with coverage at or above the Phase 0 figures and every changed production file at or above 85% / 75%. There is no Blocker; one advisory-tier Warning and the carried Minor items remain. The change is ready for the child's DONE.
