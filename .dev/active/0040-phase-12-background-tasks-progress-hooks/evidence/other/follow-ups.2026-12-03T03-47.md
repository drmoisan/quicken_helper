# Follow-ups — Issue #40 [P6-T5]

Timestamp: 2026-12-03T03-47
Source: spec `## Follow-ups (for the orchestrator)` and `## Scope Revisions`.
Output Summary: seven follow-up entries for the orchestrator, plus the three statements the pull request body must carry (AC-28). This execution created or edited no `.dev/potential/` entry; recording each item there is the orchestrator's decision.

## Follow-ups

1. **Sidecar wiring.** Connect `TaskRunner`, `ProgressReporter`, and `CancellationToken` to the Python sidecar of the replacement GUI. This includes marshaling reporter calls and outcomes onto the sidecar's request loop and enforcing one in-flight task per session. `TaskRunner` has no production caller until then.
2. **Export hooks.** Add progress and cancellation to `io_service.write_qif` and `write_csv` (`quicken_helper/legacy/qif_writer.py`). This needs a write-to-temporary-and-replace design so that cancellation leaves no partial destination file.
3. **Conversion hooks.** Add progress and cancellation to the load, filter, and write steps behind `ConvertTab.run_conversion`, after moving those steps out of the Tk tab.
4. **Apply-and-save hooks.** Add progress and cancellation to `apply_excel_splits` and to the write in `MergeTab._m_apply_and_save`. This needs a copy design, because bank transactions are mutated before the write.
5. **Category matching hooks.** Apply the same keyword-only `progress` and `cancellation` parameters to `CategoryMatchSession.auto_match` and `fuzzy_autopairs`.
6. **Duplicate QIF file read.** `parse_qif_unified_protocol` and `load_transactions_with_stats` in `quicken_helper/controllers/qif_loader.py` read the file twice (research `### 3.5`). Remove the second read.
7. **Optional `DataSession` compute-and-commit split.** Split `DataSession` loads into a pure compute step and a commit step that a request loop applies (research `### 4.6`).

## Pull Request Statements

The pull request body must carry these statements (AC-28):

1. The Tk interface is unchanged, and its operations still block the Tk thread; no file under `quicken_helper/gui_viewers/` is modified.
2. `TaskRunner` (`quicken_helper/controllers/task_runner.py`) has no production caller until the Python sidecar of the replacement GUI exists.
3. Excluded operations (spec `## Scope Revisions`): export, conversion, apply-and-save, and category matching receive no progress or cancellation hooks in this change.
