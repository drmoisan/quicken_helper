# GUI-Only Coverage [P1-T4]

Timestamp: 2026-12-03T12-11
Command: poetry run python SCRATCH/issue-50-coverage.py --gui-only (recorded in evidence/baseline/pytest-coverage-baseline.2026-12-03T12-04.md); poetry run python SCRATCH/issue-50-ctx-check.py
EXIT_CODE: 0
Output Summary: The list is empty. The [P0-T2] `--gui-only` output is `GUI_ONLY_COUNT 0` (not `NO_CONTEXTS`): the Phase 0 `.coverage` data holds 1490 named test contexts, 285 of them under `tests/gui_viewers/`, and no line of a file outside `quicken_helper/gui_viewers/` has every named covering context under `tests/gui_viewers/` (cross-check script: `GUI_ONLY_NAMED 0`). No test is added and no file changes.

## Listed Lines

None.

## Limitation

A line executed only at import time carries the empty context and is not attributed to any test file by this check. [P3-T3] `--compare-all phase0` is the backstop for such lines.
