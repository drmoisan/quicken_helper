# Code Review: Split Builder and Review Screen (#68)

---

**Review Date:** 2026-12-06
**Reviewer:** feature-review agent
**Feature Folder:** `.dev/active/0068-split-builder-review-screen`
**Base Branch:** `origin/epic/all-in-one-helper-integration` at merge base `03a3d8f185e430ecda62ae00d2297733219efd87` (integration tip, holds #65)
**Head Branch:** `feature/split-builder-review-screen-68-r2` at `fc7234a0cf6896a84fc918626b28f24e81d15b5c`
**Review Type:** Re-audit at the exit of remediation cycle 1 (light; integration-tip sync), full #68 diff against the new base (epic #62 child 6, fast mode, `child_ci: integration_only`, `review_mode: concurrent`; no pull request and no workflow run)

---

## Executive Summary

`git diff 03a3d8f..fc7234a` lists 173 files, 15750 insertions, and 150 deletions: 18 new and 3 modified Python production files, 7 new and 3 modified TypeScript production files, 23 new contract JSON files, `jest.config.cjs`, tests, evidence, and agent-memory notes. The production content of #68 is unchanged since the previous full review at `6ded938` apart from the merge resolutions.

The reviewer focused on merge commit `4b341e2` (`git show --cc`) and the ten conflicted files:

- `quicken_helper/sidecar/context.py`: `default_review_repository` (#68) is followed by `amazon_export_source` and `default_import_amazon_export` (#65); `SidecarServices` holds both `import_amazon_export` and `review_repository`, each documented in the class docstring. Both are built per call, so neither caches a backend across `settings.update` (the defect class found in #64).
- `quicken_helper/sidecar/dispatcher.py`: both `AMAZON_ORDER_HANDLERS` and `REVIEW_HANDLERS` are imported and spread into the method table; the module docstring names `orders.amazon.import` and `review.*`.
- `desktop/renderer/merge/useSidecarTask.ts`: `TaskMethod` holds `orders.amazon.import` and `review.splits.build`.
- Count pins: `channels.test.ts` 42, `v1-methods.test.ts` 45, `test_sidecar_contract.py` 51 schema files, `test_sidecar_main.py` 20 modules; each equals the merge-base value plus both increments, and both full suites pass at the merge head. `test_sidecar_contract.py` also keeps `orders.amazon.import` in `LONG_RUNNING`, the `import_amazon_export=amazon_import` wiring, and the `orders.amazon.import` drive line next to the #68 lines.
- Agent memory: both features' notes are kept in `feedback_plan_design_traps.md` and `project_all_in_one_epic_review_checks.md`; the index line names both.

The reviewer confirmed mechanically that no behavior was dropped: excluding the 13 files both features change, the #65 patch and the merge-introduced patch are byte-identical, and in the shared code files each feature's hunks are unchanged except for adjacency lines (policy audit, Executive Summary).

No Blocker and no Major finding. The findings carried from the previous review are unchanged; one Nit is added.

**Top 3 risks:**
1. The CI `Privacy scan` job runs range mode over the integration pull request's commits and will report PRV006 for the two accepted trailer commits of this branch (and the two of #63); the handling is an epic decision.
2. The four split tables have not been created on PostgreSQL; the integration lane runs in CI only.
3. `v1-methods.ts` is at 762 lines after the merge; the next child that adds methods can pass 800.

**PR readiness recommendation:** **Ready** — no blocking finding.

---

## Findings Table

| Severity | File | Location | Finding | Recommendation | Rationale | Evidence |
|---|---|---|---|---|---|---|
| Minor | `quicken_helper/sidecar/handlers_review.py` | `handle_build`, `operation` loop | Non-blocking, carried. A `ReviewStateError` for one transaction ends the build task; later transactions are not built. Earlier transactions stay committed. The pre-task check removes unmatched keys, so the path needs inconsistent stored data. | Count such a transaction as skipped (or store a flagged build) and continue, or document that one inconsistent match stops the run. | Owner rule: no prompt blocks processing. | `handlers_review.py` `handle_build`; `service.py` `_build_input` |
| Minor | `desktop/renderer/review/ReviewRow.tsx` | `Approve` button; `ItemEntry` | Non-blocking, carried. Approve is enabled for a flagged row without splits and for an approved row; the category editor is shown for refund items, which the sidecar rejects. | Disable Approve for flagged rows without splits; hide or disable the category editor for refund items. | Fewer error round trips. | `ReviewRow.tsx`; `service.py` `approve`, `set_category` |
| Minor | `desktop/renderer/review/reviewReducer.ts` | `rowUpdated` | Non-blocking, carried. A row update replaces the row in place; the list keeps its order until the next `review.rows.list`. | Re-request the list or re-sort with the SB24 key after a row update. | The view states it shows flagged, then pending, then approved. | `reviewReducer.ts` `rowUpdated` |
| Minor | `quicken_helper/splits/service.py` | `set_category` | Non-blocking, carried. The correction is recorded before the rebuild; a no-op category edit leaves the fingerprint and an approved state unchanged. | Accept and document, or reset the state on every edit. | SB21 row "edit item category" assumes the inputs change. | `service.py` `set_category`; `spec.md` SB21 |
| Minor | `CLAUDE.md` | `## Architecture` | Non-blocking, epic level, carried. The package list does not name `splits` (nor `categorization` and `categories`). | Add the package entries on the integration branch in one change. | Agents read this section first. | `CLAUDE.md` |
| Nit | `quicken_helper/sidecar/context.py` | module docstring | New in this review. The module docstring lists `default_import_amazon_export` (#65) and `default_categorization_service` but not `default_review_repository`, which the class docstring documents. The omission predates the merge. | Add one bullet for `default_review_repository` at the next change to the module. | Keeps the module overview complete. | `context.py` lines 1-26 |
| Nit | `quicken_helper/sidecar/handlers_review.py` | `handle_set_split_mode` | Carried. Calls `update_settings` directly, so the `settings.update` post-steps (orders backend reset) do not run; only `splits.mode` changes, which no cached backend reads. | Keep the method limited to `splits.mode`. | Avoids the #64 stale-backend defect class. | `handlers_review.py` `handle_set_split_mode` |
| Nit | `.claude/agent-memory/atomic-executor/project_record_lookup_lint_and_session_trailer.md` | third bullet | Carried. The note says Phase 0 to 3 commits carried the trailer; only `607b4e2` and `632a174` do. | Correct at the next memory update. | Memory notes guide later runs. | `git log` trailer check |
| Info | `.dev/active/0068-split-builder-review-screen/policy-audit.2026-12-06T00-39.md` | Coverage Metrics table | The previous audit counted 24 contract files (16 examples); `git diff --name-only -- contracts` lists 23 (15 examples) at both the old and new base. Recorded correctly in this review. | None. | Record accuracy. | `git diff --name-only 03a3d8f HEAD -- contracts` |
| Info | commits `607b4e2`, `632a174` | message trailers | `Claude-Session` trailers; owner-accepted non-blocking deviation AD-1 (OD-27, OD-29). The cycle 1 commits `e1ab8d5`, `4b341e2`, `fc7234a` carry none. | None on this branch. | Accepted by the owner. | `evidence/other/review-inputs.2026-12-06T00-30.md` |
| Warning | `desktop/shared/protocol/v1-methods.ts` | whole file | 762 logical lines (757 before the merge; the #65 method adds 5): at or above the 700-line advisory tier. | Split the method map by method family before the next child adds methods. | The next children add methods to the same file and would pass 800 lines. | reviewer logical line count |

No Blocker and no Major finding.

---

## Implementation Audit

### Python implementation audit

#### What changed well

- The conflict resolutions in `context.py` and `dispatcher.py` are additive and keep the surrounding ordering: the import block stays alphabetical, the handler spread lists `AMAZON_ORDER_HANDLERS` after `ORDERS_HANDLERS` and `REVIEW_HANDLERS` last, and the `SidecarServices` fields keep their documented order.
- `default_review_repository` and `default_import_amazon_export` each build their repository over `default_orders_database()` per call, so a storage change applies on the next request.
- The merged dispatcher docstring was rewrapped to the line length and lists every served method family.
- The core #68 modules (`allocation.py`, `builder.py`, `service.py`, `handlers_review.py`) are byte-identical to the previous reviewed head; the previous assessment stands.

#### Typing and API notes

- Pyright strict reports 0 errors on the merged tree. The `import_amazon_export` field carries the full `Callable[[str, ProgressReporter, CancellationToken], AmazonImportResult]` signature.

#### Error handling and logging

- Unchanged: -32602, -32002, -32002 `storage`, -32003 mappings in `handlers_review.py`.

### TypeScript implementation audit

#### What changed well

- `TaskMethod` keeps both long-running methods; `useSidecarTask.ts` stays at 100% line and branch coverage.
- The method map and the renderer allowlist hold both the #65 and #68 entries, pinned by tests whose expected counts are derived from the merge base.

#### Type safety and maintainability

- No `any`, no suppression, no new dependency; ESLint and tsc report 0 findings on the merged tree.

#### Error handling and logging

- Unchanged.

---

## Test Quality Audit

### Reviewed test and QA artifacts

- `git show --cc 4b341e2` for `tests/desktop/shared/ipc/channels.test.ts`, `tests/desktop/shared/protocol/v1-methods.test.ts`, `tests/sidecar/test_sidecar_contract.py`, `tests/sidecar/test_sidecar_main.py`.
- `.dev/active/0068-split-builder-review-screen/evidence/qa-gates/final-qc-python-static.2026-12-06T01-00.md`, `final-qc-pytest.2026-12-06T01-00.md`, `final-qc-typescript-static.2026-12-06T01-00.md`, `final-qc-jest.2026-12-06T01-00.md`, `privacy-scan.2026-12-06T01-00.md`, `coverage-comparison.2026-12-06T01-00.md`; `evidence/other/task-check.L-T1.2026-12-06T00-55.md`, `task-check.L-T2.2026-12-06T00-57.md`, `task-check.L-T3.2026-12-06T01-01.md`.

### Quality assessment prompts

- **Determinism:** unchanged; injected clock and derandomized Hypothesis.
- **Isolation:** the contract `Session` injects both the Amazon import fake and the review fake; no test reaches host storage through a production default.
- **Speed:** pytest 32.56 s for 3459 tests; Jest 5 s for 841 tests.
- **Diagnostics:** count pins assert exact values derived from the merged tree.
- **Gap noted:** carried; no test builds a batch in which one transaction raises `ReviewStateError` mid-task.

---

## Security / Correctness Checks

| Check | Status | Evidence |
|---|---|---|
| No secrets in code | ✅ PASS | Privacy range scan reports 0 file-content findings. |
| No unsafe subprocess or command construction | ✅ PASS | No `subprocess` in the #68 production diff. |
| Input validation at boundaries | ✅ PASS | Param readers in `payloads_review.py`; tag and category validation in `service.py`. |
| Error handling remains explicit | ✅ PASS | No broad `except` added by the merge. |
| Configuration / path handling is safe | ✅ PASS | The merged `amazon_export_source` (from #65) selects the source by suffix only; unchanged from #65. |
| Money never in binary floating point | ✅ PASS | Integer cents and `Decimal`; no numeric conversion in the renderer. |
| Synthetic data only | ✅ PASS | Tree scan 0 findings; examples synthetic. |
| No behavior dropped by the merge | ✅ PASS | Byte-identical non-overlap patches; per-feature hunks preserved in shared files; both full suites pass at the merge head. |

---

## Research Log

No external research was required.

---

## Verdict

The integration-tip merge keeps every #65 and #68 registration, the count pins are derived correctly, and the merged tree passes every local gate with 100% line coverage in each changed production file (one partial branch in `components.py`). There is no Blocker or Major finding. The change is ready for the child's DONE.
