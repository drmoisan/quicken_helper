# Task Check P6-T2

Timestamp: 2026-12-02T22-35
Command: sh SCRATCH/issue-32-taskcheck.sh quicken_helper.gui_viewers.tk_protocols tests/gui_viewers/test_tk_protocols.py
EXIT_CODE: 0
Output Summary: Black 0 (1 file would be left unchanged); Ruff 0 (All checks passed!); Pyright 0 (0 errors); pytest 0 (21 passed). tk_protocols.py 71/71 lines and 34/34 branches for this selection alone.

- Changed files: `tests/gui_viewers/test_tk_protocols.py` (new).
- Selection: S20 (the file itself). Rule: a new test file selects itself; no production file changed.
- Both tests are parametrized per option plus the empty call and one combined call, and assert the recorded keyword arguments of a stub widget; no Tk window is created.
