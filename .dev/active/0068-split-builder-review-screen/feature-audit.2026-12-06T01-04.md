# Feature Audit: Split Builder and Review Screen (#68)

---

**Audit Date:** 2026-12-06
**Feature Folder:** `.dev/active/0068-split-builder-review-screen`
**Base Branch:** `origin/epic/all-in-one-helper-integration`
**Head Branch:** `feature/split-builder-review-screen-68-r2`
**Work Mode:** `full-feature`
**Audit Type:** Acceptance re-audit at the exit of remediation cycle 1 (integration-tip sync with #65; epic #62 child 6, fast mode, `child_ci: integration_only`)

---

## Scope and Baseline

- **Base branch:** `origin/epic/all-in-one-helper-integration` at `03a3d8f185e430ecda62ae00d2297733219efd87`
- **Head branch/commit:** `feature/split-builder-review-screen-68-r2` (commit `fc7234a0cf6896a84fc918626b28f24e81d15b5c`; no pull request and no workflow run)
- **Merge base:** `03a3d8f185e430ecda62ae00d2297733219efd87`
- **Evidence sources:**
  - Primary: `artifacts/pr_context.summary.txt` (generated 2026-12-06 01:03:38 UTC for head `fc7234a`; current) and `git diff 03a3d8f..fc7234a` (173 files)
  - Secondary baseline diff: `artifacts/pr_context.appendix.txt`
  - Feature evidence: `evidence/baseline/pytest-baseline.2026-12-05T13-46.md`, `jest-baseline.2026-12-05T13-46.md`; `evidence/qa-gates/final-qc-python-static.2026-12-06T01-00.md`, `final-qc-pytest.2026-12-06T01-00.md`, `final-qc-typescript-static.2026-12-06T01-00.md`, `final-qc-jest.2026-12-06T01-00.md`, `privacy-scan.2026-12-06T01-00.md`, `coverage-comparison.2026-12-06T01-00.md`; `evidence/other/task-check.L-T1.2026-12-06T00-55.md`, `task-check.L-T2.2026-12-06T00-57.md`, `task-check.L-T3.2026-12-06T01-01.md`, `review-inputs.2026-12-06T00-30.md`
  - Additional evidence: reviewer merge-preservation checks (`git show --cc 4b341e2`, patch hash and per-hunk comparison); reviewer re-read of both coverage files; reviewer privacy range scan; reviewer commit-trailer check; the previous acceptance audit `feature-audit.2026-12-06T00-39.md` (its test-level evidence stands because `git diff 6ded938 fc7234a` leaves `quicken_helper/splits/`, `handlers_review.py`, `payloads_review.py`, `desktop/renderer/review/`, and `v1-review.ts` unchanged)
- **Feature folder used:** `.dev/active/0068-split-builder-review-screen`
- **Requirements source:** `spec.md` `## Acceptance Criteria` (S-1 to S-22, numbered in source order) and `user-story.md` `## Acceptance Criteria` (U-1 to U-11)
- **Work mode resolution note:** `issue.md` states `- Work Mode: full-feature`, so `spec.md` and `user-story.md` are the authoritative sources.
- **Scope note:** S-22 depends on CI and is marked `(pending integration CI)`; no workflow run exists for this child, so it is pending integration CI and non-blocking under `child_ci: integration_only`. The reviewer did not re-run format, lint, type checks, or the test suites, as the delegation directs; results are read from the confirmation artifacts at merge head `4b341e2`, which `git diff --name-only 4b341e2 fc7234a` (ten Markdown files) ties to the reviewed head.

---

## Acceptance Criteria Inventory

**Authoritative AC source files for this run:**
- `.dev/active/0068-split-builder-review-screen/spec.md` — S-1 to S-22
- `.dev/active/0068-split-builder-review-screen/user-story.md` — U-1 to U-11

### From spec.md

1. S-1: Hypothesis properties: exact signed sum; identical output for identical inputs and any item permutation.
2. S-2: `allocate_cents` exact sum, one-cent quota bound, tie order, zero-weight fallback, sign (SB1, SB3).
3. S-3: item tax, residual tax fallback chain, negative residual rule, fees and discounts, shipping (SB4 to SB7).
4. S-4: deposits, absent fee kinds, tip rules (SB8 to SB10).
5. S-5: no-split reason codes; no splits; approving returns -32002.
6. S-6: multi-charge rules (SB13).
7. S-7: refund splits (SB14).
8. S-8: grouping modes and zero splits (SB15).
9. S-9: memo rule and `SPLIT_MEMO_MAX_LENGTH` (SB16).
10. S-10: category field length flag; tag character rejection (SB17, SB20).
11. S-11: tag precedence and tag edits; no learned rule (SB19).
12. S-12: repository on in-memory SQLite: tables, `Decimal` read-back, cascade replacement, tag overrides, `splits.mode` default.
13. S-13: SB21 transitions, unchanged fingerprint, approve-all-unflagged, SB24 order, injected clock.
14. S-14: `review.items.set_category` calls the record-correction API and rebuilds.
15. S-15: method schemas, examples, Python and TypeScript contract tests, handshake.
16. S-16: pre-existing schemas and `$defs/split` unchanged; protocol `1.0`.
17. S-17: -32602, -32002, -32007, cancelled build keeps earlier transactions.
18. S-18: jsdom component tests of the review view.
19. S-19: review source-scan test; Merge source-scan still passes.
20. S-20: per-file coverage thresholds; no exclusion.
21. S-21: synthetic data; privacy scan passes.
22. S-22: toolchains clean including `lint:arch`, and CI reports every required check green (pending integration CI).

### From user-story.md

1. U-1: exact signed sum and order independence, by Hypothesis.
2. U-2: per (category, tag) splits with memos; `per_item` mode.
3. U-3: SB4 to SB10 allocation and SB1 tie order, each with a named test.
4. U-4: unreconcilable order flagged without splits and not approvable; uncertain order split and flagged.
5. U-5: refund split into returned items' categories, exact sum.
6. U-6: persistence through the child's migration, `Decimal` read-back, approved rows kept on unchanged rebuild.
7. U-7: review view list, expand, approve, approve all, category edit, tag edit, by jsdom tests.
8. U-8: category edit records a correction and rebuilds; tag edit rebuilds and creates no learned rule.
9. U-9: schemas, examples, contract tests; pre-existing methods unchanged; protocol `1.0`.
10. U-10: per-file coverage thresholds.
11. U-11: synthetic fixtures; privacy scan green.

---

## Acceptance Criteria Evaluation

| # | Criterion | Status | Evidence | Verification command(s) | Notes |
|---|-----------|--------|----------|--------------------------|-------|
| S-1 | Hypothesis sum and permutation | PASS | `tests/splits/test_builder_properties.py` (unchanged since `6ded938`) | `final-qc-pytest.2026-12-06T01-00.md` (3459 passed) | |
| S-2 | `allocate_cents` | PASS | `tests/splits/test_allocation.py` | same | |
| S-3 | SB4 to SB7 | PASS | `tests/splits/test_components.py` | same | |
| S-4 | SB8 to SB10 | PASS | deposit, fee-kind, and tip tests in `tests/splits/` | same | |
| S-5 | No-split reasons; approve -32002 | PASS | `tests/splits/test_reconcile.py`, `test_builder.py`, service approve tests | same | |
| S-6 | Multi-charge SB13 | PASS | linked and unlinked charge tests | same | |
| S-7 | Refund SB14 | PASS | `test_refund_splits_positive_and_exact`, `test_refund_scope_uses_returned_items` | same | |
| S-8 | Grouping and zero splits SB15 | PASS | `tests/splits/test_builder.py` | same | |
| S-9 | Memo rule SB16 | PASS | `tests/splits/test_memo.py` | same | |
| S-10 | Category field; tag characters | PASS | `test_category_field_too_long_flagged_untruncated`; handler -32602 tests | same | |
| S-11 | Tag precedence; no learned rule | PASS | `test_set_tag_creates_no_learned_rule` | same | |
| S-12 | Repository on in-memory SQLite | PASS | `test_splits_migrations.py`, `test_splits_repository.py` | same | |
| S-13 | SB21, SB22, SB24, clock | PASS | fingerprint, approve, and clock tests | same | |
| S-14 | Category edit via record-correction API | PASS | `test_set_category_records_correction_then_rebuilds` and the handler variant | same | |
| S-15 | Schemas, examples, contract tests, handshake | PASS | 7 method schemas, `review.schema.json`, 15 examples incl. `review.splits.build.finished.json`; `test_contract_completeness` passes with 51 schema files on the merged tree; `protocol-v1-review.contract.test.ts` | `final-qc-pytest`, `final-qc-jest.2026-12-06T01-00.md` (841 passed) | Merged handshake lists both `orders.amazon.import` and the `review.*` methods |
| S-16 | Pre-existing contracts unchanged; protocol `1.0` | PASS | `git diff --name-status 03a3d8f..HEAD -- contracts`: 23 files, all `A`, so no schema of the new base (including #65's) changes; `test_preexisting_method_schemas_unchanged`, `test_common_split_definition_unchanged` pass; `PROTOCOL_VERSION = "1.0"` | `git diff --name-status 03a3d8f..HEAD -- contracts` | |
| S-17 | -32602, -32002, -32007, cancellation | PASS | `test_review_methods_busy_during_build_task`, `test_cancelled_build_keeps_earlier_transactions_committed` | `final-qc-pytest` | |
| S-18 | jsdom component tests | PASS | `tests/desktop/renderer/review/` | `final-qc-jest` | |
| S-19 | Review source scan | PASS | `reviewSourceScan.test.ts`; Merge source-scan test in the passing suite | same | |
| S-20 | Per-file coverage; no exclusion | PASS | 21 Python and 10 TypeScript changed production files meet 85% / 75%; conflict-resolved `context.py` 141/141 and 12/12, `dispatcher.py` 99/99 and 24/24, `useSidecarTask.ts` 100% / 100%; lowest `components.py` branch 95.00% | `coverage-comparison.2026-12-06T01-00.md`; reviewer re-read | |
| S-21 | Synthetic data; privacy scan | PASS | Tree-mode scan exit 0, PRV001-PRV012 all 0 (`privacy-scan.2026-12-06T01-00.md`); reviewer range scan reports 0 file-content findings | reviewer range scan (policy audit section 7) | Range scan PRV006 on the commit messages of `607b4e2` and `632a174` only (AD-1, owner-accepted); CI hand-off in the policy audit section 8 |
| S-22 | Toolchains clean and CI green | UNVERIFIED | Local part verified: Python and TypeScript toolchains clean in one confirmation pass on the merge head including `npm run lint:arch` and `npm run build:renderer`. No CI run exists | `final-qc-python-static`, `final-qc-typescript-static` (`2026-12-06T01-00`) | Pending integration CI; non-blocking under `child_ci: integration_only`; stays unchecked |
| U-1 | Exact sum; order independence | PASS | S-1 | `final-qc-pytest` | |
| U-2 | Grouping and memo; `per_item` | PASS | S-8, S-9 | same | |
| U-3 | SB4 to SB10, SB1 tie order | PASS | S-2, S-3, S-4 | same | |
| U-4 | Unreconcilable flagged; uncertain split and flagged | PASS | S-5 | same | |
| U-5 | Refund | PASS | S-7 | same | |
| U-6 | Persistence; approved kept | PASS | S-12, S-13 | same | |
| U-7 | Review view | PASS | S-18 | `final-qc-jest` | |
| U-8 | Category and tag edits | PASS | S-11, S-14 | `final-qc-pytest` | |
| U-9 | Contracts; protocol `1.0` | PASS | S-15, S-16 | `final-qc-pytest`, `final-qc-jest` | |
| U-10 | Per-file coverage | PASS | S-20 | `coverage-comparison.2026-12-06T01-00.md` | |
| U-11 | Synthetic data; privacy scan green | PASS | S-21 | `privacy-scan.2026-12-06T01-00.md` | Same note as S-21 |

---

## Summary

**Overall Feature Readiness:** READY

**Criteria summary:**
- **PASS:** 32 criteria
- **PARTIAL:** 0 criteria
- **UNVERIFIED:** 1 criterion (S-22; the CI part is pending integration CI and non-blocking under `child_ci: integration_only`; the local part is verified)
- **FAIL:** 0 criteria

The integration-tip merge preserves the behavior of both #65 and #68 (policy audit, Executive Summary), so no criterion regressed.

**Top gaps preventing PASS:**

1. S-22: no CI run exists for this child; the required checks run on the integration pull request into `main`.

**Recommended follow-up verification steps:**

1. On the integration pull request, confirm every required check including `Postgres integration (Linux)`, `Desktop packaging smoke`, `Privacy scan`, and `CI Required Gate`; then check off S-22 and the Definition of Done item "Behavior matches acceptance criteria on Windows CI".
2. Decide how the CI `Privacy scan` range-mode PRV006 findings on the four owner-accepted trailer commits (`607b4e2`, `632a174`, `2c0cb0c`, `4699bab`) are handled before that pull request.

---

## Acceptance Criteria Check-off

Per the acceptance-criteria tracking rules:
- Criteria evaluated as **PASS** are checked off in the authoritative source files.
- Criteria evaluated as **UNVERIFIED** stay unchecked with the reason recorded above.

No item is newly checked off by this review. The 32 items evaluated as PASS were already checked and are confirmed at `fc7234a`. S-22 is unchecked in `spec.md` and stays unchecked. No source file was edited by this review.

The Definition of Done and Seeded Test Conditions checkboxes of `spec.md` are outside `## Acceptance Criteria`. One Definition of Done item is unchecked: "Behavior matches acceptance criteria on Windows CI (pending integration CI)". The other six Definition of Done items and the four Seeded Test Conditions are checked and consistent with the evidence.

### AC Status Summary

- Source: `.dev/active/0068-split-builder-review-screen/spec.md`, `.dev/active/0068-split-builder-review-screen/user-story.md`
- Total AC items: 33 (`## Acceptance Criteria` sections); 44 including the `spec.md` Definition of Done (7) and Seeded Test Conditions (4)
- Checked off (delivered): 32 (42 including Definition of Done and Seeded Test Conditions)
- Remaining (unchecked): 1 (2 including Definition of Done)
- Items remaining: S-22 "The Python and TypeScript toolchains of `CLAUDE.md` pass in one clean pass, including `npm run lint:arch`, and CI reports every required check green. (pending integration CI)"; Definition of Done "Behavior matches acceptance criteria on Windows CI (pending integration CI)"

| Source File | Total AC | Checked (PASS) | Unchecked | Notes |
|-------------|----------|----------------|-----------|-------|
| `.dev/active/0068-split-builder-review-screen/spec.md` | 22 | 21 | 1 | Checkbox-backed; S-22 pending integration CI |
| `.dev/active/0068-split-builder-review-screen/user-story.md` | 11 | 11 | 0 | Checkbox-backed; confirmed at `fc7234a` |
