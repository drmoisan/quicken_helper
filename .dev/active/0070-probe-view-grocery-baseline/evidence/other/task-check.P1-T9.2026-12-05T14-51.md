# Task Check P1-T9

Timestamp: 2026-12-05T14-51
Task: [P1-T9] `analysis.py` and `report.py`

## Changed files

- `quicken_helper/grocery/analysis.py` (new, 366 lines)
- `quicken_helper/grocery/line_analysis.py` (new, 352 lines; split from `analysis.py`, see below)
- `quicken_helper/grocery/report.py` (new, 224 lines)
- `tests/grocery/test_grocery_analysis.py` (new, 419 lines)
- `tests/grocery/test_grocery_analysis_classification.py` (new, 341 lines)
- `tests/grocery/test_grocery_analysis_operations.py` (new, 112 lines)
- `tests/grocery/test_grocery_report.py` (new, 191 lines)
- `tests/grocery/grocery_analysis_support.py` (new test support module, 168 lines)

## Selection

`tests/grocery/` and `tests/test_import_side_effects.py` (rule: mirrored test files of the changed production files, plus every test file that imports a changed module).

## Commands

Command: `env -u VIRTUAL_ENV poetry run black -q quicken_helper/grocery tests/grocery`, then `env -u VIRTUAL_ENV poetry run black --check quicken_helper/grocery tests/grocery`
EXIT_CODE: 0 (34 files would be left unchanged)

Command: `env -u VIRTUAL_ENV poetry run ruff check --no-fix quicken_helper/grocery tests/grocery`
EXIT_CODE: 0 (All checks passed)

Command: `env -u VIRTUAL_ENV poetry run pyright quicken_helper/grocery tests/grocery`
EXIT_CODE: 0 (0 errors, 0 warnings)

Command: `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/grocery tests/test_import_side_effects.py --cov=quicken_helper.grocery --cov-branch --cov-report=term-missing`
EXIT_CODE: 0 (330 passed; informational: every module under `quicken_helper/grocery/` at 100% line and branch)

The loop was restarted from formatting after each split described below; the results above are from the last pass.

## File splits (500-line guidance)

- The first version of `analysis.py` had 654 lines. The per-order part (classification by deposit pattern, list, and judgment; deposit inheritance; baseline pricing; line building; grouping of items by order) was moved to `line_analysis.py` as `OrderAnalyzer` and `orders_of`. `analysis.py` keeps `GroceryAnalysisService`, the result types, the transaction loop, and the `report`, `lists`, `correct`, and `overrides_status` operations. The split was made with the one-off script `SCRATCH/issue-70-split-analysis.py`. `line_analysis.py` is a pure module (ports only, no I/O import); the pure-module import test of P3-T6 can include it.
- The first version of `test_grocery_analysis.py` had 513 lines. The tests are divided by subject: run-level tests and every test the plan binds to `tests/grocery/test_grocery_analysis.py` by name stay there; classification and baseline tests are in `test_grocery_analysis_classification.py`; the `correct`, `lists`, `overrides_status`, and `report` operation tests are in `test_grocery_analysis_operations.py`. The move was made with `SCRATCH/issue-70-split-analysis-tests.py`; the four imports it left unused were removed with one scoped `ruff check --fix --select F401` on that file.

## Acceptance

All named tests exist and pass:

- `test_grocery_analysis.py`: `test_analysis_disabled_makes_no_judgment_or_price_lookup`, `test_analysis_excludes_returned_items`, `test_analysis_orders_items_by_sequence_before_inheritance`, `test_analysis_run_passes_date_range_to_item_source` (two cases), `test_analysis_run_passes_loaded_transactions_to_item_source`, `test_item_without_line_total_is_not_analyzed_and_is_counted`, `test_judge_receives_only_judgment_requests`, `test_judge_receives_item_eligibility_handle`, `test_analysis_stores_items_and_summary_of_a_transaction_in_one_repository_call`, `test_incremental_skips_items_stored_for_current_version`, `test_reanalyze_recomputes_stored_items`, `test_repeated_run_upserts_identical_rows`, `test_forced_mismatch_counts_and_reports`, `test_cancellation_stops_the_run`, `test_invalid_list_reported_in_result_flags`, and `test_run_logs_counts_at_info_and_estimated_fallback_at_warning` (the `caplog` test).
- `test_grocery_analysis_classification.py`: `test_deposit_detection_precedes_list_match`, `test_list_match_precedes_judgment`, `test_unlisted_item_is_judged_and_tagged_judgment`, `test_judgment_cache_hit_makes_no_judge_call`, `test_judgment_cache_misses_on_merchant_or_list_version_change` (two cases), `test_judgment_generic_name_maps_to_list_entry`, `test_low_confidence_judgment_sets_review_flag`, `test_unit_fallback_line_is_estimated_flagged_with_reason` (three reasons, four assertions each), `test_inherited_necessary_deposit_is_valued_at_price_paid`, and `test_orphan_deposit_is_flagged_necessary_at_price_paid`.
- `test_grocery_analysis_operations.py`: `test_correct_saves_list_and_records_correction`, `test_correction_then_run_tags_list`.
- `test_grocery_report.py`: `test_report_includes_only_transactions_in_date_range`, `test_report_without_dates_includes_all_transactions`, `test_report_with_one_end_is_unbounded_on_the_other`.

No suppression was added in this task.

## Design notes

- `GroceryAnalysisService(*, item_source, judge, repository, list_store, resolver, enabled, overrides_status)`; `run(*, date_from=None, date_to=None, reanalyze=False, transactions=<empty mapping>, progress, check_cancelled)` returns `AnalysisResult(status, items_analyzed, transactions_analyzed, flagged_count, mismatch_count, flags)`. `check_cancelled` is a callable that raises to stop the run; it is called before each transaction is stored. `progress` receives (transactions stored, transactions to store).
- Result flags are `ResultFlag(reason, count, detail)` with reasons `list_invalid` (detail: the validation error) and `line_total_missing`.
- Incremental mode reuses a stored line of the current list version per item. A transaction whose lines are all reused is not stored again; a transaction with at least one new line is stored with its reused and new lines in one call. `items_analyzed`, `flagged_count`, and `mismatch_count` count the work of the run, so an incremental run with nothing new reports zeros.
- A low-confidence judgment is not written to the judgment cache. A generic name that maps to a list entry gives the entry's class and canonical name; the source tag stays `Judgment`.
- A necessary line with no price from any source is `estimated` without a review flag; a unit fallback is `estimated` with the review flag and the reason code. A necessary deposit records baseline source `estimated`.
- `report()` returns `GroceryReport(totals, transactions)`; each row re-checks its stored item rows against its stored summary and reports `mismatch` when they differ or when the summary was stored as a mismatch.
- `lists()` returns `ListsView(lists, version, error)`; `correct(*, description, classification, canonical=None)` returns `CorrectionOutcome(version, applied)` and lets `CorrectionError` propagate.
