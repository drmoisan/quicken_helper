# Task Check P3-T3

Timestamp: 2026-12-05T22-21
Task: [P3-T3] grocery item source over stored orders, matches, and categories

## Changed files

- `quicken_helper/grocery/item_source.py` (written by the previous run and committed with P3-T1 and P3-T2; re-verified against the task text in this run, no edit needed; 229 lines)
- `tests/grocery/test_grocery_item_source.py` (new; 414 lines)
- `tests/grocery/grocery_item_source_support.py` (new test helper, not a test file; 230 lines)

## Re-verification of `item_source.py` against the task text

| Rule of the task | Finding |
|---|---|
| Constructed with accessors of the three repositories and a `definition_version` callable | `OrdersGroceryItemSource.__init__` takes four keyword-only callables and calls none |
| Reads `list_orders`, `list_matches`, `item_results(definition_version)`, `corrections` | the four reads at the start of `grocery_items` |
| Items and transaction key from `matched_items(orders, matches)` | the loop over `matched_items`; `transaction_key` is `matched.transaction_id` |
| Join to results in Python on `item_ref` | `stored` is keyed by `ItemResult.item_ref` |
| Effective category is the correction when one exists, otherwise the stored result | `corrections.get(reference, stored.get(reference))` |
| Returned when the effective category is `Food: Groceries` and the order date is in the inclusive range | `GROCERY_CATEGORY` comparison and `_in_range` |
| Refund references ignored | `candidate.is_refund` entries are skipped |
| Field mapping, `unit_price` and `line_total` passed through including `None` | the `GroceryItem` construction |
| Frozen `GroceryEligibility` (`item`, `purchase_date`) | defined in the module |
| `classify_item` with the candidate, the loaded transaction, and the empty income set; `None` otherwise | `_eligibility`; the transaction comes only from the loaded-transactions mapping |
| Constructs no transaction and edits no upstream module | no transaction constructor is imported; no upstream file is changed by this task |

## Selection and rule

Rule: the mirrored test file of the changed production file, plus every test file that imports the module. Selection: `tests/grocery/test_grocery_item_source.py` (no other test file imports `quicken_helper.grocery.item_source`; the support module is imported only by that test file).

## Commands

Command: `env -u VIRTUAL_ENV poetry run black quicken_helper/grocery/item_source.py tests/grocery/test_grocery_item_source.py tests/grocery/grocery_item_source_support.py`
EXIT_CODE: 0
Output Summary: the first run reformatted the new test file; the run after the helper split left 3 files unchanged.

Command: `env -u VIRTUAL_ENV poetry run ruff check --no-fix <the 3 files>`
EXIT_CODE: 0 (All checks passed)

Command: `env -u VIRTUAL_ENV poetry run pyright <the 3 files>`
EXIT_CODE: 0 (0 errors, 0 warnings)

Command: `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/grocery/test_grocery_item_source.py -q -p no:cacheprovider`
EXIT_CODE: 0
Output Summary: 18 passed, 0 failed (16 test functions; one is parametrized over two cases).

## Acceptance

The named tests exist and pass: `test_item_source_returns_only_grocery_items_in_range_in_sequence`, `test_item_source_maps_every_field`, `test_item_source_date_boundaries_are_inclusive`, `test_unmatched_order_yields_no_item`, `test_items_carry_transaction_of_lowest_position_charge_target`, `test_user_correction_overrides_stored_category` (parametrized, both directions), `test_refund_references_are_ignored`, `test_results_of_another_definition_version_are_ignored` (also asserts the version callable was called), `test_item_with_none_amounts_is_passed_through`, `test_eligibility_is_built_by_classify_item_for_a_loaded_transaction`, `test_eligibility_is_none_without_a_loaded_transaction`, and `test_eligibility_is_none_when_classify_item_excludes`. Every test uses `create_memory_database(build_registry())` through `make_repository` of `tests/categorization/categorization_storage_support.py`, with the real `OrderRepository`, `MatchRepository`, and `CategorizationRepository`.

Five further tests cover an unbounded range, a correction without a stored result, an order whose only match is a refund target, a mapping value that is no transaction, and construction that calls no accessor.

## Notes

- The test file was 616 lines with its harness inline. The harness (`Storage`, `make_storage`, `make_item`, `make_order`, and the constants) was moved to `tests/grocery/grocery_item_source_support.py`, so both files stay under the 500-line convention of the plan. The plan names one test file; the helper module holds no test.
