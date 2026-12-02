# Owner decision: file-size baseline (Finding 5)

Timestamp: 2026-12-02T21-10

- Finding: `modified-file-over-hard-limit-without-baseline` in `.dev/active/0030-import-time-logging-configuration/remediation-inputs.2026-12-02T19-12.md` (Finding 5, human decision required).
- Question put to the repository owner: resolve by a baseline entry, a split of `quicken_helper/gui_viewers/merge_tab.py`, or a baseline entry with a follow-up split.
- Owner answer (2026-12-02, interactive prompt in the orchestrating session): baseline entry.
- Action: created `config/file-size-baseline.json` (schemaVersion 1, hardLimit 800) with `quicken_helper/gui_viewers/merge_tab.py` at 993 lines and `tests/gui_viewers/test_merge_tab.py` at 1201 lines. These are the only two files under `quicken_helper/` and `tests/` above 800 lines (line-count scan of `*.py`).
- Effect: the listed files may shrink (with the entry tightened) or stay the same size; they may not grow.
