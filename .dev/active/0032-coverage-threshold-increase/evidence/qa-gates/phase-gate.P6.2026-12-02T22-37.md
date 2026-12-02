# Phase Gate P6

Timestamp: 2026-12-02T22-37
Command: sh SCRATCH/issue-32-phasegate.sh tests/gui_viewers/test_helpers.py tests/gui_viewers/test_tk_protocols.py tests/gui_viewers/test_csv_profiles.py tests/gui_viewers/test_category_popout.py tests/gui_viewers/test_gui_viewers_package.py
EXIT_CODE: 0
Output Summary: Black `--check .` exit 0 (152 files would be left unchanged); Ruff `check --no-fix` exit 0 (All checks passed!); Pyright exit 0 (0 errors, 0 warnings); launcher pytest over the union S19 to S22 exit 0 (67 passed, 0 failed).

- Form: the [P1-T6] form (repo-wide format, lint, and type check, then the unit stage over the union of the phase's task selections).
- Union: S19 `tests/gui_viewers/test_helpers.py`; S20 `tests/gui_viewers/test_tk_protocols.py`; S21 `tests/gui_viewers/test_csv_profiles.py`; S22 `tests/gui_viewers/test_category_popout.py`, `tests/gui_viewers/test_gui_viewers_package.py`.
- Integration stage: runs in CI for phase gates.
