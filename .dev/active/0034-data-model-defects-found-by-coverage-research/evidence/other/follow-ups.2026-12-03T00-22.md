# Follow-ups for the Orchestrator ([P5-T5])

Timestamp: 2026-12-03T00-22
Command: none (record compiled from spec `## Declined Items and Follow-ups`, the [P2-T2] deviation record, and a Grep of `.claude/agent-memory/` for `utils.py`)
EXIT_CODE: 0
Output Summary: this record holds the four spec entries, each with its decision and reason. It also holds one entry from the F3 round-trip deviation and one entry for the two agent memory files that cite the deleted `quicken_helper/gui_viewers/utils.py`. The executor created no `.dev/potential/` entry or issue; recording them is left to the orchestrator.

## Spec entries

| Item | Decision | Reason (spec `## Declined Items and Follow-ups`) |
|---|---|---|
| F9-eq: dataclass-generated `ExcelTransaction.__eq__` | Declined | The field-wise comparison applies only between two `ExcelTransaction` objects; the only production use (`excel_txns.index(e)` in `merge_tab.py`) is not harmed. No defect is demonstrated. |
| N4: ISO dates in QIF output written by `legacy_write` | Declined; follow-up | Behavior is unchanged by this issue and outside F1 to F6; Quicken QIF readers typically expect `m/d'yy`. |
| Zero-amount transactions rejected by `is_valid` | Declined; follow-up | One parsed zero-amount transaction makes the Convert QIF run fail; outside the issue's scope. |
| `$` inside `!Type:Invst` always read as `transfer_amount` | Not changed; noted | Known parser limit recorded by the research; no reported impact. |

## Additional entry from execution

| Item | Decision | Reason |
|---|---|---|
| F3 round trip with `emit_qif(with_account=True, with_type=True)` | Follow-up (AC-9 left unchecked) | Re-parsing that output returns no transaction. `QAccount.qif_entry` writes a `D` line, but the account-list detection `_is_account_list` expects `!Type:` at a fixed offset after `!Account`. Both causes are outside F3. The regression test re-parses the transaction-only emission under the input header. See `deviation.F3-round-trip.2026-12-03T00-02.md`. |

## Agent memory files that cite `quicken_helper/gui_viewers/utils.py` (for their owning agents)

`utils.py` was deleted in [P4-T3] (D1). The executor did not edit these files, because each belongs to another agent:

- `.claude/agent-memory/feature-review/project_legacy_modified_file_findings.md`, line 15, lists `gui_viewers/utils.py` among the unchanged production files below 85% / 75%. Owner: `feature-review`.
- `.claude/agent-memory/task-researcher/project_coverage_branch_margin.md`, line 8, lists `utils.py` among the low-coverage files. Owner: `task-researcher`.

The same two lists name `gui_viewers/scaling.py`. After F11, `scaling.py` measures 28/124 lines and 3/34 branches in the final run (Phase 0: 36/124 and 5/34).
