# Task check P1-T1

Timestamp: 2026-12-02T16-58
Command: black, ruff check --no-fix, pyright on tests/gui_viewers/test_convert_tab.py; launcher pytest over the same file
EXIT_CODE: 1
ExpectedExitCode: 1
Output Summary: Changed file: tests/gui_viewers/test_convert_tab.py. Selection rule: mirrored test file of the change (the task changes only the test file). Black reformatted the file once (exit 0), Ruff 0 findings (exit 0), Pyright 0 errors (exit 0). Launcher pytest: 17 failed, 5 passed (expect-fail by design; see regression-testing/fail-before artifact).
