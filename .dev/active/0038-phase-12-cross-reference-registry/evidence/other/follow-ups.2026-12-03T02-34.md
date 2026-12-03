# Follow-ups for the Orchestrator ([P4-T5])

Timestamp: 2026-12-03T02-34
Command: none (record compiled from spec `## Follow-ups` and the delivered change)
EXIT_CODE: 0
Output Summary: Five follow-up entries from spec `## Follow-ups`, none fixed in this feature, and the two statements the pull request body must carry (AC-26).

## Follow-ups

1. `merge_tab.py` recovers a transaction's position with `list.index`, which uses value equality; with two value-equal QIF transactions, selecting the second acts on the first.
   - Source: spec `## Follow-ups`; research for issue #38. Found by reading; not reproduced by a run.
   - Status: open, not fixed here (`quicken_helper/gui_viewers/merge_tab.py` is outside scope). The new `MatchSession.excel_index_for`, `bank_index_for`, `pair_indices`, and `pairing_snapshot` accessors give an index-based replacement path.
2. `map_group_to_excel_txn` drops the Excel group identifier `gid`, contrary to its docstring; the tab's `Excel[...]` labels render an empty identifier.
   - Source: spec `## Follow-ups`; research for issue #38.
   - Status: open, not fixed here. A fix is the prerequisite for reload-stable links.
3. Whether QIF parse order is stable for identical file content is unverified.
   - Source: spec `## Follow-ups`.
   - Status: open, unverified.
4. `CategoryMatchSession` has no production consumer.
   - Source: spec `## Follow-ups` and `## Scope Revisions`.
   - Status: open; the `mapping` property change in this feature therefore has no in-repository caller other than tests.
5. Reload preservation of links (deferred from the `issue.md` draft).
   - Source: spec `## Scope Revisions` and `## Follow-ups`.
   - Status: deferred to a later issue; needs a `merge_tab.py` change and the Excel `gid` carried onto each transaction.

## Pull Request Statements

The pull request body must carry both statements (AC-26):

- `CategoryMatchSession.mapping` is now a property with snapshot semantics: reading it returns a new `dict[str, str]`, item assignment into the returned dictionary no longer changes session state, and assigning a one-to-one mapping replaces the whole mapping (a many-to-one mapping raises `ValueError` and leaves the session unchanged).
- `CategoryMatchSession.auto_match` now evicts an existing entry that targets the same QIF name: each returned pair is linked in order without clearing first, so after `auto_match` no two Excel category names map to the same QIF category name.
