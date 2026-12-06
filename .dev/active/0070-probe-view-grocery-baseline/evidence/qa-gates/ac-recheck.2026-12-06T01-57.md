# Acceptance-criteria re-check on the merged head (P2-T6, remediation cycle 2)

Timestamp: 2026-12-06T01-57
Head: 1767361e4758b4af70a43ab3e8ae92c3ec20f037 (merged head; code tree of cfa66ea5143a2ffc487374c0f0ec989364c89d37)
Command: sh SCRATCH/issue-70-r2-ac-names.sh ; grep -c of checked and unchecked boxes in spec.md and user-story.md ; git diff --stat of the two files between the pre-merge head and HEAD
EXIT_CODE: 0
Output Summary: the four criteria of the earlier re-check keep their closing tests, all of which are defined once on the merged head and are part of the full pytest run of P2-T2 (4041 passed, 0 failed). No checkbox and no criterion text changed against the pre-merge head. S-25 stays unchecked (pending integration CI).

Gate runs: `final-qc-pytest.2026-12-06T01-52.md` (4041 passed, 0 failed) and `final-qc-jest.2026-12-06T01-52.md` (1039 passed, 0 failed). The launcher output of the full run lists no test names; the result of each closing test follows from its single definition in a collected test file and from the zero failures of the full run. The files that hold the closing tests are unchanged since the pre-merge head (the one file of `tests/grocery` that changed, `test_grocery_migrations.py`, holds none of them).

## Criteria of the earlier re-check (`ac-recheck.2026-12-06T01-13.md`)

| Criterion | File | Closing tests | Result on the merged head |
|---|---|---|---|
| S-8 (list or judgment classification with its source tag) | `spec.md` | `test_fallback_line_is_judged_again_by_a_later_run`, `test_confident_judgment_line_is_reused`, `test_deposit_after_a_rejudged_item_inherits_the_new_class`, `test_eligibility_is_built_from_the_stored_result_without_a_loaded_transaction`, `test_foreign_mapping_value_counts_as_not_loaded`, `test_eligibility_is_none_for_a_stored_exclusion`, `test_eligibility_is_none_for_a_correction_without_a_stored_result`, `test_run_without_loaded_qif_sends_one_judgment_request`, `test_fallback_line_is_judged_after_a_key_is_stored` | passed (9 of 9 defined; full run 0 failed) |
| S-12 (baseline resolution order and recorded source) | `spec.md` | `test_cached_earlier_month_does_not_answer_a_later_published_month`, `test_unpublished_purchase_month_requests_once_inside_refresh_age`, `test_fresh_earlier_month_without_marker_is_requested`, `test_marker_without_cached_month_is_requested`, `test_failed_request_writes_no_marker` | passed (5 of 5 defined; full run 0 failed) |
| S-16 (bucket sum equals the subtotal; mismatch stored and returned) | `spec.md` | `test_delete_transactions_removes_summaries_and_rows`, `test_delete_transactions_with_no_key_writes_nothing`, the replace tests of `store_transaction` in `tests/grocery/test_grocery_repository.py`, `test_item_leaving_the_set_removes_its_row_and_keeps_status_ok`, `test_repaired_order_moves_rows_and_removes_the_old_summary`, `test_unpaired_order_removes_rows_and_summary`, `test_bounded_run_keeps_stored_transactions_outside_the_range` | passed (6 named tests defined; `tests/grocery/test_grocery_repository.py` unchanged; full run 0 failed) |
| U-13 (sum equals the subtotal for each transaction and for the report; a mismatch is an error) | `user-story.md` | the tests listed for S-16 | passed |

## Checkbox counts

| File | Checked | Unchecked | Change against the pre-merge head |
|---|---|---|---|
| `spec.md` | 32 | 1 (S-25) | none |
| `user-story.md` | 18 | 0 | none |

`git diff --stat` of the two files between the pre-merge head cfd0462 and `HEAD` lists no file.

## Boxes left unchanged

- S-25 (`spec.md`, synthetic data and the CI `Privacy scan` job) stays unchecked: pending integration CI.
