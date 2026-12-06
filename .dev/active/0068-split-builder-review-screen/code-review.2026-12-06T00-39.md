# Code Review: Split Builder and Review Screen (#68)

---

**Review Date:** 2026-12-06
**Reviewer:** feature-review agent
**Feature Folder:** `.dev/active/0068-split-builder-review-screen`
**Base Branch:** `origin/epic/all-in-one-helper-integration` at merge base `31e0ea028d6401993e8132d82cf971756691e0bc`
**Head Branch:** `feature/split-builder-review-screen-68-r2` at `6ded9385437657705a1d644c12ea582d0212b9bf`
**Review Type:** First full review (epic #62 child 6, fast mode, `child_ci: integration_only`, `review_mode: concurrent`; no pull request and no workflow run)

---

## Executive Summary

The branch adds epic #62 child 6. `git diff 31e0ea0..6ded938` lists 154 files, 14663 insertions, and 147 deletions: 18 new and 3 modified Python production files, 7 new and 3 modified TypeScript production files, 24 new contract JSON files, `jest.config.cjs`, and tests, evidence, and agent-memory notes.

The reviewer read in full `quicken_helper/splits/service.py`, `builder.py`, `allocation.py`, `quicken_helper/sidecar/handlers_review.py`, `desktop/renderer/review/ReviewView.tsx`, and `ReviewRow.tsx`, and the diffs of `sidecar/context.py`, `sidecar/dispatcher.py`, `storage/catalog.py`, `app.tsx`, `useSidecarTask.ts`, and `jest.config.cjs`. The allocator is exact integer arithmetic with a deterministic tie order; the builder is pure; the repository is built per request, so no cached backend outlives a `settings.update`. The reviewer checked this path specifically because the #64 review found a stale cached backend.

No Blocker. The findings are Minor, Nit, Info, and one advisory Warning.

**Top 3 risks:**
1. The CI `Privacy scan` job runs range mode over the integration pull request's commits and will report PRV006 for the two accepted trailer commits of this branch (and the two of #63); the handling is an epic decision (policy audit section 8).
2. The four split tables have not been created on PostgreSQL; the integration lane runs in CI only.
3. One unexpected `ReviewStateError` during a build task ends the whole task instead of flagging that transaction (Minor finding below).

**PR readiness recommendation:** **Ready** — no blocking finding.

---

## Findings Table

| Severity | File | Location | Finding | Recommendation | Rationale | Evidence |
|---|---|---|---|---|---|---|
| Minor | `quicken_helper/sidecar/handlers_review.py` | `handle_build`, `operation` loop | Non-blocking. Each transaction is built inside `_mapped_errors()`. A `ReviewStateError` for one transaction (for example "The matched target is not part of the order." from `ReviewService._build_input`) becomes an `RpcError` that ends the task; later transactions are not built. Earlier transactions stay committed, as the spec requires for cancellation. The precondition check before the task already removes unmatched keys, so the path needs inconsistent stored data. | Count such a transaction as skipped (or store a flagged build) and continue, or document that one inconsistent match stops the run. | Owner rule: no prompt blocks processing; one bad record should not stop the batch. | `handlers_review.py` lines 221-229; `service.py` lines 186-198 |
| Minor | `desktop/renderer/review/ReviewRow.tsx` | `Approve` button; `ItemEntry` | Non-blocking. The Approve button is enabled for a flagged row without splits (the sidecar answers -32002 and the view shows the error) and for an approved row (no change). The category editor is shown for refund items, which the sidecar rejects with -32602 `refund_item`. Behavior is correct; the controls invite requests that cannot succeed. | Disable Approve when `review_state` is `flagged` and `splits` is empty; hide or disable the category editor for refund items (the row would need a refund marker in `review_item`). | Fewer error round trips in the review flow. | `ReviewRow.tsx` lines 173-181, 129-137; `service.py` lines 288-293, 342-345 |
| Minor | `desktop/renderer/review/reviewReducer.ts` | `rowUpdated` | Non-blocking. After approve, a category edit, or a tag edit, the row is replaced in place; the list keeps its previous order until the next `review.rows.list`, so an approved row can stay above flagged rows. | Re-request the list after a row update, or re-sort with the SB24 key (the key needs the transaction date, which the row has). | The view states it shows flagged, then pending, then approved. | `reviewReducer.ts` lines 169-170; `ReviewView.tsx` lines 109-152 |
| Minor | `quicken_helper/splits/service.py` | `set_category` | Non-blocking. The manual correction is recorded before the rebuild. If the rebuild then fails (storage error), the correction stays and the row keeps its previous splits until the next build. A correction to the category the item already has leaves the fingerprint unchanged, so an approved row stays approved; SB21 says "rebuild, then pending or flagged". | Accept the ordering (the correction is the user's intent) and note that a no-op edit keeps the state, or reset the state explicitly on every edit. | The SB21 table row "edit item category: any to pending or flagged" assumes the inputs change. | `service.py` lines 354-359; `spec.md` SB21 |
| Minor | `CLAUDE.md` | `## Architecture` | Non-blocking, epic level. The package list does not name `splits` (nor `categorization` and `categories` from children 5 and 2). This child's plan and Definition of Done hold no documentation item. | Add the package entries on the integration branch in one change. | `CLAUDE.md` is the architecture description agents read first. | `CLAUDE.md` `## Architecture`; carried from the #66 review |
| Nit | `quicken_helper/sidecar/handlers_review.py` | `handle_set_split_mode` | `review.settings.set_split_mode` calls `update_settings` directly rather than through the `settings.update` handler, so the handler's post-update steps (orders backend reset) do not run. Only `splits.mode` changes, which no cached backend reads, so there is no effect today. | Keep the method limited to `splits.mode`; if it ever writes another key, route through the shared settings path. | Avoids a repeat of the #64 stale-backend defect class. | `handlers_review.py` lines 308-323 |
| Nit | `.claude/agent-memory/atomic-executor/project_record_lookup_lint_and_session_trailer.md` | third bullet | The note says "Phase 0 to 3 commits of issue #68 carried it"; only `607b4e2` and `632a174` (P3) carry the trailer. | Correct the wording at the next memory update. | Memory notes guide later runs. | `git log --format='%h %(trailers:key=Claude-Session,valueonly)' 31e0ea0..HEAD` |
| Info | commits `607b4e2`, `632a174` | message trailers | `Claude-Session` trailers; owner-accepted non-blocking deviation AD-1 (OD-27, OD-29). No other commit in the range carries the trailer; `6ded938` names the key in prose only. | None on this branch; see the privacy-scan hand-off in the policy audit. | Accepted by the owner. | `evidence/other/review-inputs.2026-12-06T00-30.md` |
| Info | `quicken_helper/splits/builder.py` | `build_splits`, `_finish` | Two `assert` statements are internal sanity checks (non-null order on the purchase path; per-item magnitudes sum to the transaction magnitude). Under `python -O` they are removed; the sum invariant is also proven by the Hypothesis property tests. | None. | Permitted use of `assert`. | `builder.py` lines 371, 412 |
| Warning | `desktop/shared/protocol/v1-methods.ts` | whole file | 757 logical lines (750 at the merge base): at or above the 700-line advisory tier. | Split the method map by method family (for example one type module per `review.*`, `categorize.*`, `orders.*`, `categories.*` group re-exported from `v1-methods.ts`) before the next child adds methods. | The next children add methods to the same file and would pass 800 lines. | reviewer logical line count |

No Blocker and no Major finding.

---

## Implementation Audit

### Python implementation audit

#### What changed well

- `allocate_cents` works only on integers: floors and remainders by `//` and `%`, leftover cents to the largest remainders with the order key as tie-breaker, the equal-weight fallback for an all-zero vector, and the sign applied last. Input validation rejects empty or mismatched sequences, negative weights, and duplicate keys.
- `to_cents` and `from_cents` work from the `Decimal` digit tuple, so they are exact and independent of the `decimal` context; a sub-cent input is reported, never rounded.
- `build_splits` is pure and ordered: sub-cent and missing-category checks, reconciliation, components, tags, tip, unlinked-charge allocation, sign, grouping with zero splits dropped, memos, and the category-field check. Every no-split reason returns an empty split list.
- `SidecarServices.review_repository` builds a new repository per request over `default_orders_database()`, so a `settings.update` that changes the storage engine applies on the next request.
- `_mapped_errors` maps errors by type and reports `type(error).__name__` for file failures, so no host path reaches a response.
- Flag reasons are logged with the transaction key and codes only.

#### Typing and API notes

- Pyright strict reports 0 errors. `allocate_cents` constrains its key type parameter to the two tuple forms it is called with.
- The seven methods are added through `REVIEW_HANDLERS` with one dispatcher entry; no existing method or schema changes.

#### Error handling and logging

- -32602 for malformed params and validation reasons (with the param name), -32002 for unknown keys, positions, and approving a flagged row without splits, -32002 `storage` for an outage, -32003 for database, settings, and definition failures.

### TypeScript implementation audit

#### What changed well

- The view reuses the Merge port, task hook, and action runner; the only change in `desktop/renderer/merge/` is the `TaskMethod` union member, as SB28 states.
- Rows are keyed by `transaction_key`, splits by `position`, items by `item_key`; editors are keyed by the stored value so they reset after a rebuild.
- Amounts are rendered as received strings; `reviewSourceScan.test.ts` enforces this.
- The region name `Split review` avoids a duplicate landmark name with the Orders view.

#### Type safety and maintainability

- No `any`, no suppression, no new dependency; ESLint strict-type-checked and tsc report 0 findings.

#### Error handling and logging

- A failed call is shown in the status alert; a cancelled or failed build still reloads the rows.

---

## Test Quality Audit

### Reviewed test and QA artifacts

- Test names and structure in `tests/splits/` (146 test functions across 12 modules) and `tests/sidecar/test_sidecar_handlers_review.py`, `test_sidecar_contract_review.py`; named acceptance tests located by `grep` (for example `test_build_invariant_under_item_permutation`, `test_large_negative_residual_flags_tax_inconsistent`, `test_unlinked_charge_splits_sum_to_charge`, `test_refund_splits_positive_and_exact`, `test_set_tag_creates_no_learned_rule`, `test_cancelled_build_keeps_earlier_transactions_committed`, `test_review_methods_busy_during_build_task`, `test_preexisting_method_schemas_unchanged`, `test_common_split_definition_unchanged`).
- `.dev/active/0068-split-builder-review-screen/evidence/qa-gates/final-qc-python-static.2026-12-06T00-36.md`, `final-qc-pytest.2026-12-06T00-36.md`, `final-qc-typescript-static.2026-12-06T00-36.md`, `final-qc-jest.2026-12-06T00-36.md`, `privacy-scan.2026-12-06T00-36.md`, `coverage-comparison.2026-12-06T00-36.md`, `self-review.2026-12-06T00-26.md`; `evidence/other/review-inputs.2026-12-06T00-30.md`.

### Quality assessment prompts

- **Determinism:** injected clock; Hypothesis with `derandomize=True, database=None, deadline=None`; no wait or random source.
- **Isolation:** in-memory SQLite per test, fake upstream sources, fake renderer port; no temporary file.
- **Speed:** pytest 79.73 s for 3276 tests; Jest 7 s for 810 tests.
- **Diagnostics:** value assertions on named fields.
- **Gap noted:** no test builds a batch in which one transaction raises `ReviewStateError` mid-task (Minor finding above).

---

## Security / Correctness Checks

| Check | Status | Evidence |
|---|---|---|
| No secrets in code | ✅ PASS | No credential handling in the diff; privacy range scan reports 0 file-content findings. |
| No unsafe subprocess or command construction | ✅ PASS | No `subprocess` in the production diff. |
| Input validation at boundaries | ✅ PASS | Param readers in `payloads_review.py`; tag validation (`/`, `:`, control characters) and category validation in `service.py`. |
| Error handling remains explicit | ✅ PASS | One mapping context manager by exception type; no broad `except`. |
| Configuration / path handling is safe | ✅ PASS | Split mode written through `update_settings`; no file path handling. |
| Money never in binary floating point | ✅ PASS | Integer cents in the builder, `Decimal` at the edges, money columns through the child 1 type, `format(value, "f")` serialization, no numeric conversion in the renderer. |
| Synthetic data only | ✅ PASS | `Example Store`, `txn-0001`, `-42.10`; no data file in the diff. |

---

## Research Log

No external research was required.

---

## Verdict

The implementation is pure where the spec requires it, uses exact integer arithmetic for every allocation, and is tested at 100% line coverage per changed production file (one partial branch in `components.py`). There is no Blocker or Major finding. The Minor findings concern batch robustness and review-view control states, and the Warning concerns `v1-methods.ts` size. The change is ready for the child's DONE.
