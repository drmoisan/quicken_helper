# Acceptance Criteria Verification — Issue #64

Timestamp: 2026-12-05T05-58
Command: per-criterion review of the named tests and artifacts; the tests ran in the final pytest gate (2316 passed, `final-qc-pytest.2026-12-05T05-57.md`) and the final Jest gate (624 passed, `final-qc-jest.2026-12-05T05-57.md`)
EXIT_CODE: 0
Output Summary: 56 criteria (S-1 to S-41 from `spec.md`, U-1 to U-15 from `user-story.md`). 55 PASS and checked in their source file; S-40 is PARTIAL (staged and tree privacy legs pass; the range-mode leg needs the commit and is owned by the committing orchestrator, with the integration `Privacy scan` job pending integration CI) and stays unchecked. No FAIL.

## spec.md

| AC | Status | Evidence |
|---|---|---|
| S-1 model types and fields | PASS | `tests/orders/test_model.py::test_order_fields_and_types`, `test_types_are_frozen_and_keyword_only`, `test_charges_complete_is_required` |
| S-2 non-Decimal amounts raise `TypeError` | PASS | `tests/orders/test_invariants.py::test_non_decimal_amount_raises_type_error` (twelve operands across item, charge, refund, order; four types) |
| S-3 each check passes, raises, and lists unverified | PASS | `test_check_passes`, `test_check_violation_raises`, `test_check_unverified_when_omitted` |
| S-4 zero tolerance | PASS | `test_zero_tolerance_cent_difference_raises` |
| S-5 Hypothesis consistency and one-cent perturbation | PASS | `tests/orders/test_model_properties.py::test_consistent_order_constructs_verified`, `test_single_cent_perturbation_raises`, `test_perturbation_table_covers_every_amount_operand` (interpretation in the plan `## Open Questions / Notes`) |
| S-6 `charges_total` only when complete | PASS | `test_partially_paid_order_lists_charges_total`, `test_charges_total_empty_charges_sum_to_zero` |
| S-7 adapter and source protocols | PASS | `tests/orders/test_orders_adapter.py::test_fake_adapter_and_source_satisfy_protocols`; Pyright strict 0 errors |
| S-8 `transaction_key` | PASS | `tests/orders/test_transactions.py` (six tests) |
| S-9 `QifTransactionSource.from_path` mapping and sentinel date | PASS | `tests/orders/test_qif_source.py::test_from_path_maps_fields`, `test_sentinel_date_maps_to_none`, `test_transfer_flag_from_bracketed_category` |
| S-10 `no_account_block` and parser unchanged | PASS | `test_no_account_block_reported`, `test_from_transactions_uses_lines_read`; parser diff from `BASE` empty (`scope-check.2026-12-05T05-57.md`) |
| S-11 migrations registered and tables created | PASS | `tests/orders/test_migrations.py` (four tests, including `test_child3_migrations_are_in_build_registry`); `tests/storage/test_storage_catalog.py` |
| S-12 upsert outcomes and Decimal round trip | PASS | `tests/orders/test_orders_repository.py::test_upsert_inserts_new_order`, `test_upsert_identical_content_is_unchanged_without_write`, `test_upsert_changed_content_replaces_children`, `test_money_round_trips_as_decimal` |
| S-13 repeat import unchanged; pre-start skipped | PASS | `tests/orders/test_import_service.py::test_second_import_is_all_unchanged`, `test_orders_before_sync_start_are_skipped` |
| S-14 update rules for matches | PASS | `test_update_deletes_auto_matches_and_reviews`, `test_update_keeps_manual_match_with_unchanged_target`, `test_update_drops_manual_match_of_removed_target` |
| S-15 `charge_sign_amount` | PASS | `tests/orders/matching/test_targets.py::test_charge_sign_amount` |
| S-16 charge window | PASS | `tests/orders/matching/test_assign.py::test_charge_window_bounds` |
| S-17 refund window, undated refund, negative transaction | PASS | `test_refund_window_bounds`, `test_refund_without_date_is_refund_date_unknown`, `test_refund_does_not_pair_negative_transaction` |
| S-18 non-candidates | PASS | `test_non_candidates` |
| S-19 several charges; equal-amount ambiguity | PASS | `test_several_charges_pair_distinct_transactions`, `test_equal_amount_charges_of_one_order_are_ambiguous` |
| S-20 shared transaction ambiguity; `no_candidate` | PASS | `test_shared_transaction_across_orders_is_ambiguous`, `test_target_without_edge_is_no_candidate` |
| S-21 implied target | PASS | `test_implied_target_for_positive_total`, `test_implied_target_pairs_by_charge_rules` |
| S-22 pre-start exclusion and default 2025-01-01 | PASS | `test_order_before_sync_start_is_excluded`, `test_order_dated_sync_start_is_matched`, `tests/sidecar/test_sidecar_handlers_orders.py::test_orders_backend_uses_default_sync_start` |
| S-23 matcher properties | PASS | `tests/orders/matching/test_match_properties.py` (six properties) |
| S-24 run persistence, manual kept, cancel writes nothing | PASS | `tests/orders/matching/test_orders_match_service.py::test_run_persists_auto_pairs_and_reviews`, `test_run_keeps_manual_matches`, `test_run_cancelled_before_persist_writes_nothing` |
| S-25 manual pair and unpair rules | PASS | `test_pair_outside_window_with_exact_amount`, `test_pair_rejects`, `test_pair_rejects_opposite_sign`, `test_unpair_records_rejection_and_next_run_skips_pair` |
| S-26 `orders.list` | PASS | `test_orders_list_returns_summaries_with_status`, `test_orders_list_filters_by_match_status`; contract tests on both sides |
| S-27 `orders.get` | PASS | `test_orders_get_returns_detail`, `test_orders_get_unknown_order`; contract tests |
| S-28 `orders.match.run` | PASS | `test_match_run_finishes_with_counts`, `test_match_run_without_qif_is_invalid_state`, `test_match_run_no_account_block_starts_no_task`, `test_match_run_cancel_mid_run`; contract tests |
| S-29 `orders.match.list` | PASS | `tests/sidecar/test_sidecar_handlers_orders_match.py::test_match_list_returns_matches_reviews_candidates`, `test_match_list_candidates_empty_without_qif`; contract tests |
| S-30 `orders.match.pair` and `orders.match.unpair` | PASS | `test_match_pair_reasons`, `test_match_pair_without_qif`, `test_match_unpair_reasons`, `test_match_unpair_returns_matches`; contract tests |
| S-31 handshake, protocol version, pre-existing contracts unchanged | PASS | `test_handshake_lists_sorted_d3_methods`; `common.schema.json` diff removes no line and no pre-existing method or example file changes (`scope-check.2026-12-05T05-31.md`) |
| S-32 decimal pattern including exponent form | PASS | `tests/sidecar/test_sidecar_payloads_orders.py::test_decimal_serialization_has_no_exponent`; `tests/sidecar/test_sidecar_orders_schema.py::test_orders_amount_fields_reference_decimal` |
| S-33 count-pinning tests updated | PASS | `test_contract_completeness`, `test_handshake_lists_sorted_d3_methods`, `test_sidecar_modules_import_no_network_or_schema_module`, `v1-methods.test.ts`, `channels.test.ts` pass |
| S-34 OrdersView behaviors | PASS | `tests/desktop/renderer/orders/OrdersView.test.tsx` and `OrdersView.pairing.test.tsx` (test double note in the plan `## Open Questions / Notes`) |
| S-35 App renders OrdersView in MergeApiProvider | PASS | `tests/desktop/renderer/app.test.tsx` `renders the Orders view inside the Merge provider` (`statusListeners.size` 2); `jest.config.cjs` per-file thresholds |
| S-36 source registry | PASS | `tests/desktop/renderer/orders/sources.test.ts`; `renders one panel per injected source and refreshes on onImported`, `renders the empty-registry text for the shipped list` |
| S-37 `npm run lint:arch` | PASS | 0 violations (`final-qc-typescript-static.2026-12-05T05-57.md`, `phase-gate.P5.2026-12-05T04-39.md`) |
| S-38 per-file coverage thresholds, no exclusion | PASS | `coverage-per-file.2026-12-05T05-57.md`; `final-qc-jest.2026-12-05T05-57.md` (every file 100/100) |
| S-39 no runtime dependency added | PASS | `pyproject.toml`, `poetry.lock`, `package.json`, `package-lock.json` diff from `BASE` empty |
| S-40 privacy scan range and tree; no data files | PARTIAL | Tree and staged modes exit 0 with 0 findings; no `.qif`, `.csv`, `.db`, `.sqlite` added (`scope-check.2026-12-05T05-57.md`). Range mode needs the commit: owned by the committing orchestrator; integration `Privacy scan` pending integration CI. Left unchecked. |
| S-41 no temp file, sleep, timer, network, subprocess | PASS | Forbidden-token search: only denylist literals in `test_matching_purity.py`; Jest tests use fake timers |

## user-story.md

| AC | Status | Evidence |
|---|---|---|
| U-1 cent-exact acceptance; unverified checks shown | PASS | S-1 to S-6 evidence |
| U-2 repeat import unchanged, nothing duplicated or lost | PASS | `test_second_import_is_all_unchanged`, `test_upsert_identical_content_is_unchanged_without_write`, `test_update_keeps_manual_match_with_unchanged_target` |
| U-3 pre-start orders skipped, reported, never matched | PASS | `test_orders_before_sync_start_are_skipped`, `test_summary_counts`, `test_order_before_sync_start_is_excluded` |
| U-4 exact debit within 0 to 5 days and unique fit | PASS | S-16, S-19, S-20 evidence |
| U-5 several shipments paired | PASS | `test_several_charges_pair_distinct_transactions` |
| U-6 refund credit window; undated refund reviewed | PASS | S-17 evidence |
| U-7 uncertain targets reviewed with reason and candidates | PASS | S-17 to S-20 evidence; `test_result_sorted_with_sorted_candidate_keys` |
| U-8 transaction never paired twice | PASS | `test_no_key_used_twice_with_pinned`; `test_transaction_key_unique` |
| U-9 deterministic regardless of load order | PASS | `test_result_invariant_under_permutation` |
| U-10 manual pair outside window; refusals with reason | PASS | S-25 and S-30 evidence |
| U-11 unpair prevents re-pairing; manual pairs kept | PASS | `test_unpair_records_rejection_and_next_run_skips_pair`, `test_run_keeps_manual_matches` |
| U-12 missing QIF or account block reported before work | PASS | `test_match_run_without_qif_is_invalid_state`, `test_match_run_no_account_block_starts_no_task` |
| U-13 Orders view list, detail, Run matching with progress and cancellation | PASS | `lists orders with match status on mount`, `shows the detail pane from orders.get for the selected row`, `run matching shows task progress and its message`, `cancel during run matching sends task.cancel and shows Cancelled.`, `test_match_run_emits_progress_notifications` |
| U-14 Sources area with empty-registry text | PASS | `renders the empty-registry text for the shipped list` |
| U-15 synthetic data; privacy scan passes | PASS | All fixtures use `example-retailer`, `SYN-ORDER-` identifiers, and synthetic accounts and payees; repository (tree) and staged scans exit 0 with 0 findings |

## AC Status Summary

- Source: `.dev/active/0064-order-model-matcher/spec.md`, `.dev/active/0064-order-model-matcher/user-story.md`
- Total AC items: 56 (41 + 15)
- Checked off (delivered): 55
- Remaining (unchecked): 1
- Items remaining: S-40, "The privacy scan (`python -m scripts.privacy.check_private_data`) passes in `range` and `tree` modes on the branch, and no `.qif`, `.csv`, `.db`, or `.sqlite` file is added." (pending the range-mode run after the commit)
