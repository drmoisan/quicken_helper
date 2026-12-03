---
name: legacy-modified-file-findings
description: Legacy quicken_helper modules trigger modified-file coverage and 800-line findings when a branch touches them; status after issue #30 remediation and the owner-approved file-size baseline
metadata:
  type: project
---

The agent rules apply the modified-file coverage threshold (85% line / 75% branch from `CLAUDE.md` since issue #32, head eacf2eb; was 64% / 44% before) and the file-size baseline check to every modified file, even when a branch only deletes lines.

Status as of 2026-12-02 (issue #30, branch head c68ee24, not yet merged to `main` at review time):
- Issue #30 remediation raised `controllers/data_session.py`, `qif_parsers_emitters/qif_file_parser_emitter.py`, `gui_viewers/merge_tab.py`, and `gui_viewers/probe_tab.py` above the thresholds with new tests (shared headless Tk helper `tests/gui_viewers/headless_tk.py`).
- The repository owner chose a baseline entry (not a split) for the two files above 800 lines; `config/file-size-baseline.json` lists `quicken_helper/gui_viewers/merge_tab.py` 993 and `tests/gui_viewers/test_merge_tab.py` 1201. These are the only covered files above 800 lines in the repository.
- The re-audit accepted the added entries as an Approved Exception on the committed owner decision record, and the verdict was PASS.

After issue #32 (2026-12-02), the unchanged production files below 85% / 75% were `gui_viewers/scaling.py`, `gui_viewers/utils.py`, `gui_viewers/convert_tab.py`, and `gui_viewers/app.py` (branch 1/2). Issue #34 (PR #35, head ee143fa, reviewed 2026-12-03) deletes `gui_viewers/utils.py` and stubs the DPI probe in `test_app.py`, so `scaling.py` drops to 28/124 lines, 3/34 branches. A branch that modifies `scaling.py`, `convert_tab.py`, or `app.py` gets a blocking modified-file coverage finding unless it adds tests.

**Why:** The first #30 review raised these as five blocking findings; the baseline addition is blocking unless owner-authorized.
**How to apply:** On a branch that touches these files, verify the per-file figures from the gate run and that each baseline entry equals the current logical line count (a shrunk file needs its entry tightened). Other legacy modules not listed here may still be below the thresholds. Related: [[review-validator-format]].
