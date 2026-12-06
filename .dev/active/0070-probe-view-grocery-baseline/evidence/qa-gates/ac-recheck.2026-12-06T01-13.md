# Acceptance-criteria re-check (P3-T6, remediation cycle 1)

Timestamp: 2026-12-06T01-13
Head: 11b877c7134393f2f8969738e69f1896b3809fa0
Gate runs: `final-qc-pytest.2026-12-06T01-07.md` (3572 passed, 0 failed) and `final-qc-jest.2026-12-06T01-07.md` (937 passed, 0 failed). Every test named below is part of the full pytest run and passed in it.

## Boxes changed from unchecked to checked

| Criterion | File | Closing tests |
|---|---|---|
| S-8 (list or judgment classification with its source tag) | `spec.md` | P1-T4: `test_fallback_line_is_judged_again_by_a_later_run`, `test_confident_judgment_line_is_reused`, `test_deposit_after_a_rejudged_item_inherits_the_new_class`. P1-T6: `test_eligibility_is_built_from_the_stored_result_without_a_loaded_transaction`, `test_foreign_mapping_value_counts_as_not_loaded`, `test_eligibility_is_none_for_a_stored_exclusion`, `test_eligibility_is_none_for_a_correction_without_a_stored_result`. P1-T7: `test_run_without_loaded_qif_sends_one_judgment_request`, `test_fallback_line_is_judged_after_a_key_is_stored`. |
| S-12 (baseline resolution order and recorded source) | `spec.md` | P1-T1: `test_cached_earlier_month_does_not_answer_a_later_published_month`, `test_unpublished_purchase_month_requests_once_inside_refresh_age`, `test_fresh_earlier_month_without_marker_is_requested`, `test_marker_without_cached_month_is_requested`, `test_failed_request_writes_no_marker`. |
| S-16 (bucket sum equals the subtotal; mismatch stored and returned) | `spec.md` | P1-T2: `test_delete_transactions_removes_summaries_and_rows`, `test_delete_transactions_with_no_key_writes_nothing`, and the replace tests of `store_transaction` in `tests/grocery/test_grocery_repository.py`. P1-T3: `test_item_leaving_the_set_removes_its_row_and_keeps_status_ok`, `test_repaired_order_moves_rows_and_removes_the_old_summary`, `test_unpaired_order_removes_rows_and_summary`, `test_bounded_run_keeps_stored_transactions_outside_the_range`. |
| U-13 (sum equals the subtotal for each transaction and for the report; a mismatch is an error) | `user-story.md` | The P1-T2 and P1-T3 tests listed for S-16. |

## Boxes left unchanged

- S-25 (`spec.md`, synthetic data and the CI `Privacy scan` job) stays unchecked: pending integration CI.

## Counts

- Exactly four boxes changed, three in `spec.md` and one in `user-story.md`. No criterion text changed.
- Unchecked boxes after this task: one in `spec.md` (S-25), none in `user-story.md`.
