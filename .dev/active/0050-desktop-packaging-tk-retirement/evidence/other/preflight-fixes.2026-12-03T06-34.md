# Preflight Fixes

Timestamp: 2026-12-03T06-34
Plan: .dev/active/0050-desktop-packaging-tk-retirement/plan.2026-12-03T01-04.md

## Fix 1 - [P1-T2]

- Defect class: stale or incomplete symbol citation.
- Finding: the copied test content of `tests/gui_viewers/test_helpers.py` uses the module constant `PAYEE_TXNS` in four of the six named tests, and the task listed only `payees` and `CountingPayeeFilter` as the copied helpers.
- Change: added `PAYEE_TXNS` to the list of names the new `tests/controllers/test_transaction_filters.py` holds. The asserted behavior is unchanged.

## Fix 2 - [P1-T3]

- Defect class: literal-formatting defect that does not change what is asserted.
- Finding: `quicken_helper/gui_viewers/csv_profiles.py` begins with the path comment `# quicken_helper/gui_viewers/csv_profiles.py`. An unchanged copy would make the [P1-T5] and [P3-T3] `git grep -n -E "gui_viewers|tkinter" -- quicken_helper ...` searches match the new file, so those acceptance conditions could not pass.
- Change: the task now copies the module unchanged except that its first-line path comment names the new path. The module's code and behavior are unchanged, and the asserted searches are unchanged.
