# merge-tab-value-based-transaction-lookup (Potential Bug)

- Date captured: 2026-12-03
- Author: repository owner
- Status: Draft
- Source: `.dev/active/0038-phase-12-cross-reference-registry/evidence/other/follow-ups.2026-12-03T02-34.md` and the research file in the same feature folder

## Problem / Why

Findings from code reading during issue #38; none was reproduced by a run.

- `quicken_helper/gui_viewers/merge_tab.py` recovers the position of a selected transaction with `list.index`, which compares by value. With two value-equal QIF transactions, selecting the second acts on the first (match, unmatch, and reason lookups).
- `map_group_to_excel_txn` drops the Excel group identifier (`TxnID`), so the tab's labels show an empty identifier and pairings cannot be re-established after a reload.
- Pairings do not survive a reload of the same files, because the tab builds a new `MatchSession` on every load.
- The order in which the QIF parser returns transactions for the same file has not been verified as stable.
- `CategoryMatchSession` has no production consumer.

## Expected Behavior

- Selection in the merge view acts on the selected row, including when rows are value-equal.
- The Excel group identifier is carried on each Excel transaction.
- Whether pairings persist across a reload is decided with the interface replacement.

## Acceptance Criteria (early draft)

- [ ] A regression test with two value-equal transactions shows the second selection acts on the second transaction; it fails before the fix and passes after it.
- [ ] The Excel group identifier is present on the mapped Excel transaction, with a unit test.
- [ ] Changed files meet the coverage thresholds stated in `CLAUDE.md`.

## Constraints & Risks

- `quicken_helper/gui_viewers/merge_tab.py` is listed in `config/file-size-baseline.json` and may not grow; `tests/gui_viewers/test_merge_tab.py` is also listed.
- The Tk interface is planned for replacement. The index-based accessors added to `MatchSession` by issue #38 (`excel_index_for`, `bank_index_for`, `pair_indices`, `pairing_snapshot`) give the replacement interface a path that avoids value lookups, so the Tk fix may be declined in favor of the replacement.

## Next Step

- [ ] Promote to GitHub issue (bug report template), or decline when the Tk interface is retired
