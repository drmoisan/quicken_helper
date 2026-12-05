# Feature Audit: Order Model and Matcher (#64)

---

**Audit Date:** 2026-12-05
**Feature Folder:** `.dev/active/0064-order-model-matcher`
**Base Branch:** `origin/epic/all-in-one-helper-integration`
**Head Branch:** `feature/order-model-matcher-64-r1`
**Work Mode:** `full-feature`
**Audit Type:** Post-remediation acceptance re-review, cycle 1 exit (epic #62 child, fast mode, `child_ci: integration_only`); prior audit `feature-audit.2026-12-05T06-08.md` at `cecc2f7`

---

## Scope and Baseline

- **Base branch:** `origin/epic/all-in-one-helper-integration` (merge base `e2066673b79942f9dc1fb5b0d5baf8a7da14205e`)
- **Head branch/commit:** `feature/order-model-matcher-64-r1` (commit `f429bfa9a0dd54cca96eb1d70b1a5f848d3e7adf`; no pull request and no workflow run)
- **Merge base:** `e2066673b79942f9dc1fb5b0d5baf8a7da14205e`
- **Evidence sources:**
  - Primary: `git diff e2066673b79942f9dc1fb5b0d5baf8a7da14205e HEAD` at `f429bfa` (183 files). `artifacts/pr_context.summary.txt` is stale (generated 2026-12-05 06:04:09 UTC for head `cecc2f7`) and the repository has no collector to regenerate it, so the git diff replaces it; the cycle delta is `git diff f18467e..f429bfa`.
  - Secondary baseline diff: `artifacts/pr_context.appendix.txt` (head `cecc2f7`), read together with the cycle delta
  - Feature evidence: `evidence/baseline/*`, task checks, phase gates P1-P5 and the cycle-1 remediation gate `phase-gate.P1.2026-12-05T07-19.md`, final-QC artifacts at 2026-12-05T05-57 (TypeScript) and 2026-12-05T07-19/07-20 (Python, cycle 1), `coverage-per-file.2026-12-05T07-20.md`, `scope-check.2026-12-05T07-20.md`, `self-review.2026-12-05T07-21.md`, `evidence/other/ac-verification.2026-12-05T05-58.md`, `evidence/other/execution-stop.2026-12-05T06-55.md`, `privacy-range-scan.2026-12-05T06-03.md`, `deviation-postgres-variant.2026-12-04T23-48.md`
  - Additional evidence: reviewer range-mode privacy scan from the merge base to `f429bfa` and tree scan (both EXIT 0, all rules 0); reviewer re-read of `artifacts/python/coverage.json` (cycle-1 full run); reviewer run of `tests/sidecar` and `tests/orders` with `QUICKEN_HELPER_DATA_DIR` set to an empty scratch directory (737 passed; directory still empty); direct inspection of the cycle-1 diff of `quicken_helper/sidecar/context.py`, `quicken_helper/sidecar/handlers_settings.py`, and the sidecar tests
- **Feature folder used:** `.dev/active/0064-order-model-matcher`
- **Requirements source:** `spec.md` `## Acceptance Criteria` (S-1 to S-41) and `user-story.md` acceptance criteria (U-1 to U-15)
- **Work mode resolution note:** `issue.md` states `- Work Mode: full-feature`, so `spec.md` and `user-story.md` are the authoritative sources.
- **Scope note:** The PostgreSQL apply of the orders migrations runs only in the integration lane (`test_postgres_migrations_apply_once`) and is not an acceptance criterion of this child (approved deviation). The owner-pattern leg of the CI `Privacy scan` job runs on the integration pull request; S-40 names the local `range` and `tree` modes, which both pass.

---

## Acceptance Criteria Inventory

**Authoritative AC source files for this run:**
- `.dev/active/0064-order-model-matcher/spec.md` — S-1 to S-41 (numbered in source order)
- `.dev/active/0064-order-model-matcher/user-story.md` — U-1 to U-15 (numbered in source order)

### From spec.md

1. S-1: model dataclasses with the Behavior-table fields, `discounts`, `charges_complete`, `unverified_checks`.
2. S-2: `float`, `int`, `str`, `bool` amounts raise `TypeError` for each amount kind.
3. S-3: each named check passes, raises with its name, or is listed unverified.
4. S-4: zero tolerance at `Decimal("0.01")`.
5. S-5: Hypothesis consistency and single-amount perturbation.
6. S-6: `charges_total` evaluated only when complete and total known.
7. S-7: adapter and source protocols with fakes under Pyright strict.
8. S-8: `transaction_key` purity, normalization, distinctness, ordinals, format.
9. S-9: `QifTransactionSource.from_path` mapping; sentinel date to `None`.
10. S-10: `no_account_block`; QIF parser unchanged.
11. S-11: migrations registered; tables and unique constraints created.
12. S-12: `OrderRepository.upsert` outcomes; `Decimal` round trip.
13. S-13: repeat import unchanged; pre-start orders skipped and counted.
14. S-14: update drops `auto` matches and reviews, keeps or drops `manual` matches.
15. S-15: `charge_sign_amount` for `Bank` and `CCard`.
16. S-16: charge window bounds.
17. S-17: refund window, undated refund, negative transaction.
18. S-18: non-candidates (0.01 off, transfer, sentinel date, rejected).
19. S-19: several charges paired; equal-amount charges ambiguous.
20. S-20: shared transaction ambiguous; `no_candidate`.
21. S-21: implied target.
22. S-22: pre-start exclusion and default 2025-01-01 through settings.
23. S-23: six matcher Hypothesis properties.
24. S-24: `OrderMatchService.run` persistence, manual kept, cancel writes nothing.
25. S-25: manual pair outside window; refusals; unpair rejection.
26. S-26: `orders.list`.
27. S-27: `orders.get`.
28. S-28: `orders.match.run`.
29. S-29: `orders.match.list`.
30. S-30: `orders.match.pair` and `orders.match.unpair`.
31. S-31: handshake lists the methods; protocol `1.0`; pre-existing contracts unchanged.
32. S-32: amounts match the `decimal` pattern including exponent-form values.
33. S-33: count-pinning tests and lists updated.
34. S-34: `OrdersView` behaviors with the fake API.
35. S-35: `App` renders `OrdersView` inside `MergeApiProvider`; listener count unchanged.
36. S-36: `ORDER_SOURCES` empty; `validateOrderSources`; panels per entry.
37. S-37: `npm run lint:arch` passes.
38. S-38: per-file coverage thresholds; no exclusion.
39. S-39: no runtime dependency added.
40. S-40: privacy scan passes in `range` and `tree` modes; no data file added.
41. S-41: no temp file, sleep, real timer, network, or subprocess in tests.

### From user-story.md

1. U-1: cent-exact acceptance; unverified checks shown.
2. U-2: repeat import unchanged; nothing duplicated or lost.
3. U-3: pre-start orders skipped, reported, never matched.
4. U-4: exact debit within 0 to 5 days and unique fit.
5. U-5: several shipments paired.
6. U-6: refund credit window; undated refund reviewed.
7. U-7: uncertain targets reviewed with reason and candidates.
8. U-8: a transaction is never paired twice.
9. U-9: deterministic regardless of load order.
10. U-10: manual pair outside window; refusals with reason.
11. U-11: unpair prevents re-pairing; manual pairs kept.
12. U-12: missing QIF or account block reported before work.
13. U-13: Orders view list, detail, Run matching with progress and cancellation.
14. U-14: Sources area with the empty-registry text.
15. U-15: synthetic data; privacy scan passes.

---

## Acceptance Criteria Evaluation

| # | Criterion | Status | Evidence | Verification command(s) | Notes |
|---|-----------|--------|----------|--------------------------|-------|
| S-1 | Model types and fields | PASS | `tests/orders/test_model.py` (`test_order_fields_and_types`, `test_types_are_frozen_and_keyword_only`) | `final-qc-pytest.2026-12-05T05-57.md` | |
| S-2 | Non-Decimal amounts raise `TypeError` | PASS | `test_invariants.py::test_non_decimal_amount_raises_type_error` | same | |
| S-3 | Each check passes, raises, lists unverified | PASS | `test_check_passes`, `test_check_violation_raises`, `test_check_unverified_when_omitted` | same | |
| S-4 | Zero tolerance | PASS | `test_zero_tolerance_cent_difference_raises` | same | |
| S-5 | Hypothesis consistency and perturbation | PASS | `test_model_properties.py` (three tests) | same | |
| S-6 | `charges_total` only when complete | PASS | `test_partially_paid_order_lists_charges_total` | same | |
| S-7 | Protocols and fakes under Pyright strict | PASS | `test_fake_adapter_and_source_satisfy_protocols`; Pyright 0 errors | `final-qc-python-static.2026-12-05T05-57.md` | |
| S-8 | `transaction_key` | PASS | `tests/orders/test_transactions.py` | `final-qc-pytest` | |
| S-9 | `from_path` mapping; sentinel date | PASS | `test_qif_source.py` | same | |
| S-10 | `no_account_block`; parser unchanged | PASS | `test_no_account_block_reported`; parser diff from base empty | `scope-check.2026-12-05T05-57.md` | |
| S-11 | Migrations registered; tables created | PASS | `test_migrations.py`, `tests/storage/test_storage_catalog.py`; `catalog.py` appends `orders_migrations.register` | diff inspection | |
| S-12 | Upsert outcomes; Decimal round trip | PASS | `test_orders_repository.py` | `final-qc-pytest` | |
| S-13 | Repeat import unchanged; pre-start skipped | PASS | `test_import_service.py` | same | |
| S-14 | Update rules for matches | PASS | `test_update_deletes_auto_matches_and_reviews` and two `manual` tests | same | |
| S-15 | `charge_sign_amount` | PASS | `test_targets.py::test_charge_sign_amount`; `targets.py` 74-89 inspected | same | |
| S-16 | Charge window | PASS | `test_charge_window_bounds`; `in_window` inclusive at both ends | same | |
| S-17 | Refund window and undated refund | PASS | `test_refund_window_bounds`, `test_refund_without_date_is_refund_date_unknown`, `test_refund_does_not_pair_negative_transaction` | same | |
| S-18 | Non-candidates | PASS | `test_non_candidates`; `is_candidate` inspected | same | |
| S-19 | Several charges; equal-amount ambiguity | PASS | `test_several_charges_pair_distinct_transactions`, `test_equal_amount_charges_of_one_order_are_ambiguous` | same | |
| S-20 | Shared transaction; `no_candidate` | PASS | `test_shared_transaction_across_orders_is_ambiguous`, `test_target_without_edge_is_no_candidate` | same | |
| S-21 | Implied target | PASS | `test_implied_target_for_positive_total`, `test_implied_target_pairs_by_charge_rules` | same | |
| S-22 | Pre-start exclusion; default 2025-01-01 | PASS | `test_order_before_sync_start_is_excluded`, `test_orders_backend_uses_default_sync_start` | same | Cycle 1: a later `settings.update` of `orders.sync_start_date` now applies to the next `orders.*` request (`test_settings_update_sync_start_excludes_order_in_list`, `test_settings_update_sync_start_refuses_pair_with_order_excluded`; `final-qc-pytest.2026-12-05T07-20.md`). |
| S-23 | Matcher properties | PASS | `test_match_properties.py` (six properties) | same | |
| S-24 | Run persistence, manual kept, cancel writes nothing | PASS | `test_orders_match_service.py`; `service.py` 163-181 inspected | same | |
| S-25 | Manual pair and unpair rules | PASS | `test_pair_outside_window_with_exact_amount`, `test_pair_rejects`, `test_unpair_records_rejection_and_next_run_skips_pair` | same | |
| S-26 | `orders.list` | PASS | handler tests and contract tests on both sides | `final-qc-pytest`, `final-qc-jest` | |
| S-27 | `orders.get` | PASS | `test_orders_get_returns_detail`, `test_orders_get_unknown_order` | same | |
| S-28 | `orders.match.run` | PASS | `test_match_run_finishes_with_counts`, `test_match_run_without_qif_is_invalid_state`, `test_match_run_no_account_block_starts_no_task`, `test_match_run_cancel_mid_run` | same | |
| S-29 | `orders.match.list` | PASS | `test_match_list_returns_matches_reviews_candidates`, `test_match_list_candidates_empty_without_qif` | same | |
| S-30 | `orders.match.pair` and `unpair` | PASS | `test_match_pair_reasons`, `test_match_unpair_reasons` | same | `data.param` is empty for target reasons (code-review Minor). |
| S-31 | Handshake; protocol `1.0`; contracts unchanged | PASS | `test_handshake_lists_sorted_d3_methods`; `common.schema.json` diff removes no line | `git diff --name-status e2066673..HEAD` | |
| S-32 | Decimal pattern | PASS | `test_decimal_serialization_has_no_exponent`, `test_orders_amount_fields_reference_decimal` | `final-qc-pytest` | |
| S-33 | Count-pinning tests updated | PASS | contract, handshake, import, `v1-methods.test.ts`, `channels.test.ts` | `final-qc-pytest`, `final-qc-jest` | |
| S-34 | `OrdersView` behaviors | PASS | `OrdersView.test.tsx`, `OrdersView.pairing.test.tsx` | `final-qc-jest.2026-12-05T05-57.md` | |
| S-35 | `App` renders `OrdersView`; listener count | PASS | `app.test.tsx`; `app.tsx` diff | same | |
| S-36 | Source registry | PASS | `sources.test.ts`; `ORDER_SOURCES` empty | same | |
| S-37 | `lint:arch` | PASS | 0 violations | `final-qc-typescript-static.2026-12-05T05-57.md` | |
| S-38 | Per-file coverage; no exclusion | PASS | every changed production file 100% / 100%; `jest.config.cjs` adds thresholds, no exclusion | reviewer re-read of both coverage files | |
| S-39 | No runtime dependency | PASS | `pyproject.toml`, `poetry.lock`, `package.json`, `package-lock.json` not in the diff | `git diff --name-status e2066673..HEAD` | |
| S-40 | Privacy scan range and tree; no data files | PASS | `privacy-range-scan.2026-12-05T06-03.md` (range to `ff53c57`, tree); reviewer range scan to `f429bfa` and tree scan EXIT 0, all rules 0; no `.qif`, `.csv`, `.db`, `.sqlite` in the diff | `env -u VIRTUAL_ENV poetry run python -m scripts.privacy.check_private_data --mode range --base e2066673b79942f9dc1fb5b0d5baf8a7da14205e --head f429bfa`; `... --mode tree` | Checked off by the prior review; re-verified at `f429bfa`. Owner-pattern leg runs in the integration `Privacy scan` job. |
| S-41 | No temp file, sleep, timer, network, subprocess | PASS | forbidden-token search: three denylist literals only; cycle-1 tests use an in-memory settings fake and in-memory databases, and the reviewer data-directory isolation run shows no default-storage access | `scope-check.2026-12-05T05-57.md`, `self-review.2026-12-05T07-21.md` | |
| U-1 | Cent-exact acceptance | PASS | S-1 to S-6 | `final-qc-pytest` | |
| U-2 | Repeat import unchanged | PASS | S-12 to S-14 | same | |
| U-3 | Pre-start orders skipped, reported, never matched | PASS | S-13, S-22 | same | Holds after a sync-start change without a restart (cycle 1 tests named under S-22). |
| U-4 | Exact debit, window, unique fit | PASS | S-16, S-19, S-20 | same | |
| U-5 | Several shipments | PASS | S-19 | same | |
| U-6 | Refund window; undated reviewed | PASS | S-17 | same | |
| U-7 | Uncertain targets reviewed with reason and candidates | PASS | S-17 to S-20; `test_result_sorted_with_sorted_candidate_keys` | same | |
| U-8 | Never paired twice | PASS | `test_no_key_used_twice_with_pinned`; `transaction_in_use` refusal | same | |
| U-9 | Deterministic | PASS | `test_result_invariant_under_permutation` | same | |
| U-10 | Manual pair outside window; refusals | PASS | S-25, S-30 | same | |
| U-11 | Unpair prevents re-pairing; manual kept | PASS | `test_unpair_records_rejection_and_next_run_skips_pair`, `test_run_keeps_manual_matches` | same | |
| U-12 | Missing QIF or account block reported first | PASS | `test_match_run_without_qif_is_invalid_state`, `test_match_run_no_account_block_starts_no_task` | same | |
| U-13 | Orders view list, detail, run with progress and cancel | PASS | S-34 tests; `test_match_run_emits_progress_notifications` | `final-qc-jest` | |
| U-14 | Sources area empty-registry text | PASS | `renders the empty-registry text for the shipped list` | same | |
| U-15 | Synthetic data; privacy scan passes | PASS | fixtures and examples synthetic; S-40 | reviewer range scan | |

---

## Summary

**Overall Feature Readiness:** READY

**Criteria summary:**
- **PASS:** 56 criteria
- **PARTIAL:** 0 criteria
- **UNVERIFIED:** 0 criteria
- **FAIL:** 0 criteria

**Top gaps preventing PASS:**

1. None. The prior blocking finding `orders-backend-stale-after-settings-update` is resolved in `f429bfa` (`code-review.2026-12-05T07-35.md`, `## Prior Finding Disposition`): a successful `settings.update` drops the cached orders backend, so a storage change and a sync-start change both apply to the next `orders.*` request, with tests for each.

**Recommended follow-up verification steps:**

1. On the integration pull request, confirm `Postgres integration (Linux)` (orders migrations on PostgreSQL), `Privacy scan` with owner patterns, and the renderer build in `desktop / TypeScript toolchain`. These are non-blocking pending-integration-CI items under `child_ci: integration_only`.
2. Consider the non-blocking Minor in the code review: a suite-level guard that keeps tests away from the host data directory.

---

## Acceptance Criteria Check-off

Per the acceptance-criteria tracking rules:
- Criteria evaluated as **PASS** are checked off in the authoritative source files.
- No criterion is PARTIAL, FAIL, or UNVERIFIED.

No item is newly checked off by this review. All 56 items were already checked (55 by the executor, S-40 by the prior review) and are confirmed PASS at `f429bfa`. No source file was edited by this review.

### AC Status Summary

- Source: `.dev/active/0064-order-model-matcher/spec.md`, `.dev/active/0064-order-model-matcher/user-story.md`
- Total AC items: 56
- Checked off (delivered): 56
- Remaining (unchecked): 0
- Items remaining: None.

| Source File | Total AC | Checked (PASS) | Unchecked | Notes |
|-------------|----------|----------------|-----------|-------|
| `.dev/active/0064-order-model-matcher/spec.md` | 41 | 41 | 0 | Checkbox-backed; re-verified at `f429bfa` |
| `.dev/active/0064-order-model-matcher/user-story.md` | 15 | 15 | 0 | Checkbox-backed; re-verified at `f429bfa` |
