# Fail-Before: CategoryMatchSession Mapping and auto_match ([P3-T2])

Timestamp: 2026-12-03T02-29
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/controllers/test_category_match_session.py tests/gui_viewers/test_merge_tab.py tests/test_import_side_effects.py --cov=quicken_helper.controllers.category_match_session --cov-branch --cov-report=term-missing (via SCRATCH/issue-38-taskcheck.sh)
EXIT_CODE: 1
ExpectedExitCode: 1
Output Summary: 4 failed, 25 passed against the unmodified quicken_helper/controllers/category_match_session.py. The four failures are exactly the tests named as failing, each with the named exception; the four labeled controls and every existing test pass. Black, Ruff, and Pyright on the test file are clean (exit 0 each).

## Failing Node IDs

| Node ID | Exception | Observed |
|---|---|---|
| tests/controllers/test_category_match_session.py::test_auto_match_evicts_entry_with_same_qif_name | AssertionError | `{'E1': 'Q', 'E2': 'Q'} == {'E2': 'Q'}` (the mapping holds both keys) |
| tests/controllers/test_category_match_session.py::test_auto_match_applies_pairs_in_returned_order | AssertionError | `{'E1': 'Q', 'E2': 'Q'} == {'E2': 'Q'}` (the mapping holds both keys) |
| tests/controllers/test_category_match_session.py::test_mapping_getter_returns_isolated_copy | AssertionError | `{'a': 'A', 'b': 'B'} == {'a': 'A'}` (the attribute is the live dictionary) |
| tests/controllers/test_category_match_session.py::test_mapping_setter_rejects_many_to_one | Failed | `DID NOT RAISE <class 'ValueError'>` |

## Pass-Before Controls (passed in the same run)

- test_auto_match_keeps_unrelated_entries
- test_mapping_getter_preserves_link_order
- test_mapping_setter_replaces_whole_mapping
- test_apply_to_excel_leaves_unmapped_empty_key (the existing `test_apply_to_excel_maps_missing_and_numeric_cells` asserts only a mapped `""` key, so this unmapped case was added)

AC-19 fail-before record: `test_auto_match_evicts_entry_with_same_qif_name` failing against the unmodified module, as above.
