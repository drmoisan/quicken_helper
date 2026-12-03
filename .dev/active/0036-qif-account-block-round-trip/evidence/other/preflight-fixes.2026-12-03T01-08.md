# Preflight Fixes (Issue #36)

Timestamp: 2026-12-03T01-08
Plan: `.dev/active/0036-qif-account-block-round-trip/plan.2026-12-02T19-44.md`
Command: single-pass preflight read of the plan against the tree; in-place edits to task text only
EXIT_CODE: 0
Output Summary: 5 trivial fixes applied in task text; no task added, removed, or reordered; no substantive defect found.

## Fixes

1. [P1-T2] `test_bank_round_trip_through_account_block` (AC-2) — unsatisfiable fixture. With `LFood/Trip` and splits, `QTransaction.emit_category` writes `L--Split--/Trip`, so the re-parsed category is `--Split--` and `reparsed[0] == first` fails after the parser fix. The fixture category line is changed to `L--Split--/Trip`; the transaction still carries the tag `Trip` and two splits, and the asserted outcome (one transaction, `reparsed[0] == first`) is unchanged.
2. [P1-T2] `test_account_list_stays_account` (AC-5) — exception type. For the offset-4 `!Type:Cat` row the pre-fix sections hold no `"Account"` key, so indexing raises `KeyError`, not the stated `AssertionError`. Each row now first asserts `"Account" in sections`.
3. [P1-T2] `test_account_list_stays_account` (AC-5) — control row shape. The block with no `^` before `!Type:Bank` is pinned to field lines `N,T`; with three field lines `!Type:` sits at offset 4 and the row would not pass before the fix.
4. [P3-T1] `test_legacy_write_tags_survive_reparse` (AC-9) — fixture completeness. The record carries `account` `Checking` (the parser's transaction pattern requires the `!Account` block) and the split carries an `amount` (a split without `$` raises `ValueError` in the parser), so the pre-fix failure is the stated `AssertionError` and the post-fix run can pass.
5. `## Size Justification` — factual correction. The plan has 175 lines, not more than 250; the sentence now states 25 canonical tasks above the 20-task guideline.
