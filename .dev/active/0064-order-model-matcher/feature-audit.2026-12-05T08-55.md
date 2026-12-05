# Feature Audit: Order Model and Matcher (#64)

---

**Audit Date:** 2026-12-05
**Feature Folder:** `.dev/active/0064-order-model-matcher`
**Base Branch:** `origin/epic/all-in-one-helper-integration`
**Head Branch:** `feature/order-model-matcher-64-r2`
**Work Mode:** `full-feature`
**Audit Type:** Post-remediation acceptance re-review, cycle 2 exit (fan-in merge of the integration tip carrying #67; epic #62 child, fast mode, `child_ci: integration_only`); prior full audit `feature-audit.2026-12-05T07-35.md` at `f429bfa`

---

## Scope and Baseline

- **Base branch:** `origin/epic/all-in-one-helper-integration` at `8145e0421efb369615de4185337fcf3aadf2d78f` (merge base of the reviewed head and the integration tip, which is the second parent of `69299ad`)
- **Head branch/commit:** `feature/order-model-matcher-64-r2` (commit `0e1d09f0c90a77fc287f00e8629d2e78ddb327e7`; no pull request and no workflow run)
- **Merge base:** `8145e0421efb369615de4185337fcf3aadf2d78f`
- **Evidence sources:**
  - Primary: `git diff 8145e04...0e1d09f` (218 files) and the merge resolution `git diff 797251f 69299ad` / `git diff 8145e04 69299ad`. `artifacts/pr_context.summary.txt` is stale (generated for an earlier head) and the repository has no collector to regenerate it, so the git diff replaces it.
  - Secondary baseline diff: `artifacts/pr_context.appendix.txt` (stale), read together with the git diffs above
  - Feature evidence: `evidence/baseline/*`; cycle-2 sync check `phase-gate.P1.2026-12-05T08-32.md`; final QC `final-qc-python-static.2026-12-05T08-33.md`, `final-qc-pytest.2026-12-05T08-37.md`, `final-qc-typescript-static.2026-12-05T08-37.md`, `final-qc-jest.2026-12-05T08-42.md`; `coverage-per-file.2026-12-05T08-42.md`; `privacy-scan.2026-12-05T08-42.md`; `self-review.2026-12-05T08-45.md`; `local-final-qc.2026-12-05T08-46.md`; `evidence/other/merge-start.2026-12-05T07-59.md`, `merge-commit.2026-12-05T08-11.md`
  - Additional evidence: reviewer range-mode privacy scan `8145e04` to `0e1d09f` (EXIT 0, all rules 0); reviewer `$defs` union and duplicate-key check of `common.schema.json`; reviewer re-read of both coverage files; direct inspection of the resolved files
- **Feature folder used:** `.dev/active/0064-order-model-matcher`
- **Requirements source:** `spec.md` `## Acceptance Criteria` (S-1 to S-41) and `user-story.md` acceptance criteria (U-1 to U-15)
- **Work mode resolution note:** `issue.md` states `- Work Mode: full-feature`, so `spec.md` and `user-story.md` are the authoritative sources.
- **Scope note:** The PostgreSQL apply of the orders migrations runs only in the integration lane and is not an acceptance criterion of this child (approved deviation). The owner-pattern leg of the CI `Privacy scan` job runs on the integration pull request; S-40 names the local `range` and `tree` modes, which both pass. Every criterion was re-evaluated on the merged tree, where the count-based criteria (S-31, S-33) now hold at the merged values (31 methods, 28 allowlist entries, 36 schema files, 15 sidecar modules).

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
| S-1 | Model types and fields | PASS | `tests/orders/test_model.py` | `final-qc-pytest.2026-12-05T08-37.md` (2649 passed on the merged tree) | `quicken_helper/orders/` not touched by the merge |
| S-2 | Non-Decimal amounts raise `TypeError` | PASS | `test_invariants.py::test_non_decimal_amount_raises_type_error` | same | |
| S-3 | Each check passes, raises, lists unverified | PASS | `test_check_passes`, `test_check_violation_raises`, `test_check_unverified_when_omitted` | same | |
| S-4 | Zero tolerance | PASS | `test_zero_tolerance_cent_difference_raises` | same | |
| S-5 | Hypothesis consistency and perturbation | PASS | `test_model_properties.py` | same | |
| S-6 | `charges_total` only when complete | PASS | `test_partially_paid_order_lists_charges_total` | same | |
| S-7 | Protocols and fakes under Pyright strict | PASS | `test_fake_adapter_and_source_satisfy_protocols`; Pyright 0 errors | `final-qc-python-static.2026-12-05T08-33.md` | |
| S-8 | `transaction_key` | PASS | `tests/orders/test_transactions.py` | `final-qc-pytest` | |
| S-9 | `from_path` mapping; sentinel date | PASS | `test_qif_source.py` | same | |
| S-10 | `no_account_block`; parser unchanged | PASS | `test_no_account_block_reported`; QIF parser not in `git diff 8145e04...0e1d09f` | same | |
| S-11 | Migrations registered; tables created | PASS | `test_migrations.py`, `tests/storage/test_storage_catalog.py` | same | `storage/catalog.py` not in conflict |
| S-12 | Upsert outcomes; Decimal round trip | PASS | `test_orders_repository.py` | same | |
| S-13 | Repeat import unchanged; pre-start skipped | PASS | `test_import_service.py` | same | |
| S-14 | Update rules for matches | PASS | `test_update_deletes_auto_matches_and_reviews` and the two `manual` tests | same | |
| S-15 | `charge_sign_amount` | PASS | `test_targets.py::test_charge_sign_amount` | same | |
| S-16 | Charge window | PASS | `test_charge_window_bounds` | same | |
| S-17 | Refund window and undated refund | PASS | `test_refund_window_bounds`, `test_refund_without_date_is_refund_date_unknown`, `test_refund_does_not_pair_negative_transaction` | same | |
| S-18 | Non-candidates | PASS | `test_non_candidates` | same | |
| S-19 | Several charges; equal-amount ambiguity | PASS | `test_several_charges_pair_distinct_transactions`, `test_equal_amount_charges_of_one_order_are_ambiguous` | same | |
| S-20 | Shared transaction; `no_candidate` | PASS | `test_shared_transaction_across_orders_is_ambiguous`, `test_target_without_edge_is_no_candidate` | same | |
| S-21 | Implied target | PASS | `test_implied_target_for_positive_total`, `test_implied_target_pairs_by_charge_rules` | same | |
| S-22 | Pre-start exclusion; default 2025-01-01 | PASS | `test_order_before_sync_start_is_excluded`, `test_orders_backend_uses_default_sync_start`, cycle-1 refresh tests | same | `drop_orders_backend` call in `handle_settings_update` unchanged by the merge |
| S-23 | Matcher properties | PASS | `test_match_properties.py` | same | |
| S-24 | Run persistence, manual kept, cancel writes nothing | PASS | `test_orders_match_service.py` | same | |
| S-25 | Manual pair and unpair rules | PASS | `test_pair_outside_window_with_exact_amount`, `test_pair_rejects`, `test_unpair_records_rejection_and_next_run_skips_pair` | same | |
| S-26 | `orders.list` | PASS | handler tests; contract tests on both sides | `final-qc-pytest`, `final-qc-jest.2026-12-05T08-42.md` | |
| S-27 | `orders.get` | PASS | `test_orders_get_returns_detail`, `test_orders_get_unknown_order` | same | |
| S-28 | `orders.match.run` | PASS | `test_match_run_finishes_with_counts` and the three error-path tests | same | |
| S-29 | `orders.match.list` | PASS | `test_match_list_returns_matches_reviews_candidates`, `test_match_list_candidates_empty_without_qif` | same | |
| S-30 | `orders.match.pair` and `unpair` | PASS | `test_match_pair_reasons`, `test_match_unpair_reasons` | same | `data.param` empty for target reasons (carried Minor) |
| S-31 | Handshake; protocol `1.0`; contracts unchanged | PASS | `test_handshake_lists_sorted_d3_methods` against the 31-name `D3_METHODS`; reviewer check: every `$defs` entry of the #67 side and of the #64 side equal after the merge; no method schema or example of either side changed by the resolution | `final-qc-pytest`; reviewer schema script | Re-verified at the merged count |
| S-32 | Decimal pattern | PASS | `test_decimal_serialization_has_no_exponent`, `test_orders_amount_fields_reference_decimal` | `final-qc-pytest` | |
| S-33 | Count-pinning tests updated | PASS | merged values: `D3_METHODS` 31, `expectedCount = 31`, allowlist 28, schema files 36, sidecar modules 15; each equals the merged tree | `final-qc-pytest`, `final-qc-jest`; reviewer counts (`ls` of `methods/`, `quicken_helper/sidecar/`) | Re-verified after the fan-in |
| S-34 | `OrdersView` behaviors | PASS | `OrdersView.test.tsx`, `OrdersView.pairing.test.tsx` | `final-qc-jest.2026-12-05T08-42.md` | |
| S-35 | `App` renders `OrdersView`; listener count | PASS | `app.test.tsx`, `app.settings.test.tsx`; `app.tsx` renders `OrdersView` inside `MergeApiProvider` and `SettingsViewHost` outside it | same | Merge-resolved file, 100% / 100% |
| S-36 | Source registry | PASS | `sources.test.ts` | same | |
| S-37 | `lint:arch` | PASS | 0 violations (69 modules, 200 dependencies) | `final-qc-typescript-static.2026-12-05T08-37.md` | |
| S-38 | Per-file coverage; no exclusion | PASS | every changed production file 100% / 100%; `jest.config.cjs` spreads `ordersProductionFiles`, no exclusion | reviewer re-read of both coverage files | |
| S-39 | No runtime dependency | PASS | `pyproject.toml`, `poetry.lock`, `package.json`, `package-lock.json` not in `git diff 8145e04...0e1d09f` | `git diff --name-only` | `package.json` changed only on the #67 side |
| S-40 | Privacy scan range and tree; no data files | PASS | reviewer range scan `8145e04` to `0e1d09f` EXIT 0, all rules 0; executor tree and staged scans 0 unbaselined; no `.qif`, `.csv`, `.db`, `.sqlite` in the diff | `env -u VIRTUAL_ENV poetry run python -m scripts.privacy.check_private_data --mode range --base 8145e0421efb369615de4185337fcf3aadf2d78f --head 0e1d09f0c90a77fc287f00e8629d2e78ddb327e7` | Owner-pattern leg runs in the integration `Privacy scan` job |
| S-41 | No temp file, sleep, timer, network, subprocess | PASS | the merge adds no test; contract `Session` injects both lazily built services | `self-review.2026-12-05T08-45.md` | |
| U-1 | Cent-exact acceptance | PASS | S-1 to S-6 | `final-qc-pytest` | |
| U-2 | Repeat import unchanged | PASS | S-12 to S-14 | same | |
| U-3 | Pre-start orders skipped, reported, never matched | PASS | S-13, S-22 | same | |
| U-4 | Exact debit, window, unique fit | PASS | S-16, S-19, S-20 | same | |
| U-5 | Several shipments | PASS | S-19 | same | |
| U-6 | Refund window; undated reviewed | PASS | S-17 | same | |
| U-7 | Uncertain targets reviewed with reason and candidates | PASS | S-17 to S-20 | same | |
| U-8 | Never paired twice | PASS | `test_no_key_used_twice_with_pinned` | same | |
| U-9 | Deterministic | PASS | `test_result_invariant_under_permutation` | same | |
| U-10 | Manual pair outside window; refusals | PASS | S-25, S-30 | same | |
| U-11 | Unpair prevents re-pairing; manual kept | PASS | `test_unpair_records_rejection_and_next_run_skips_pair`, `test_run_keeps_manual_matches` | same | |
| U-12 | Missing QIF or account block reported first | PASS | `test_match_run_without_qif_is_invalid_state`, `test_match_run_no_account_block_starts_no_task` | same | |
| U-13 | Orders view list, detail, run with progress and cancel | PASS | S-34, S-35 tests | `final-qc-jest` | The Orders view still renders in the merged `App` |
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

1. None. The fan-in merge keeps the #64 surface intact, and the count-based criteria hold at the merged values.

**Recommended follow-up verification steps:**

1. On the integration pull request, confirm `Postgres integration (Linux)` (orders migrations on PostgreSQL), `Privacy scan` with owner patterns, `desktop / TypeScript toolchain`, and `CI Required Gate`. These are non-blocking pending-integration-CI items under `child_ci: integration_only`.
2. Consider the carried non-blocking Minor in the code review: a suite-level guard that keeps tests away from the host data directory.

---

## Acceptance Criteria Check-off

Per the acceptance-criteria tracking rules:
- Criteria evaluated as **PASS** are checked off in the authoritative source files.
- No criterion is PARTIAL, FAIL, or UNVERIFIED.

No item is newly checked off by this review. All 56 items were already checked and are confirmed PASS at `0e1d09f`. No source file was edited by this review.

### AC Status Summary

- Source: `.dev/active/0064-order-model-matcher/spec.md`, `.dev/active/0064-order-model-matcher/user-story.md`
- Total AC items: 56
- Checked off (delivered): 56
- Remaining (unchecked): 0
- Items remaining: None.

| Source File | Total AC | Checked (PASS) | Unchecked | Notes |
|-------------|----------|----------------|-----------|-------|
| `.dev/active/0064-order-model-matcher/spec.md` | 41 | 41 | 0 | Checkbox-backed; re-verified at `0e1d09f` |
| `.dev/active/0064-order-model-matcher/user-story.md` | 15 | 15 | 0 | Checkbox-backed; re-verified at `0e1d09f` |
