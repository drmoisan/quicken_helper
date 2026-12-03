# Preflight Fixes

Timestamp: 2026-12-03T06-52
Plan: .dev/active/0050-desktop-packaging-tk-retirement/plan.2026-12-03T01-04.md

Confirming preflight after the owner-directive OD-1 planner revision. No task was added, removed, or reordered.

## Fix 1 - [P1-T2], [P1-T3], [P1-T6]

- Defect class: literal-formatting defect that does not change what is asserted (coverage command without a terminal reporter).
- Finding: the per-module coverage acceptance commands (`--cov=quicken_helper.controllers.transaction_filters`, `--cov=quicken_helper.utilities.csv_profiles`, `--cov=quicken_helper.sidecar.__main__`) assert "no missing line or branch" but named neither `--cov-branch` nor `--cov-report=term-missing`. The project `addopts` supplies JSON and LCOV reporters only, so no missing-line table is printed and branch data is not collected without `--cov-branch`.
- Change: each command now carries `--cov-branch --cov-report=term-missing`. The asserted condition is unchanged.

## Fix 2 - [P2-T3]

- Defect class: unsatisfiable literal whose correction keeps the assertion's meaning (validator-blind task-ordering interaction).
- Finding: `git diff BASE -- pyproject.toml` was required to add "only" the `packaging` group and the conditional `openpyxl` line, but [P1-T5] already rewords the `[tool.pyright]` comment (an added line) and removes the `probe_tab.py` per-file ignore in the same file relative to `BASE`. In addition, `pyproject.toml` declares `requires-python = ">=3.12"` with no upper bound, so `poetry add` of `pyinstaller` can require a `python` marker on the entry.
- Change: the condition now excludes the [P1-T5] changes and permits a `python` marker on the `pyinstaller` entry. The asserted intent (no other dependency, no console script, no changed locked version) is unchanged.

## Fix 3 - [P2-T5]

- Defect class: missing assertion added without changing what the task implements (design check, DPK-15).
- Finding: DPK-15 requires the Tk content of `docs/README.md` to be rewritten. The case-sensitive `gui_viewers|tkinter` search does not match the remaining Tk lines (the introduction "lightweight Tk GUI", the "Tkinter must be available" prerequisite, the "stubbed Tk" test note, and the "Ensure Tkinter is available" troubleshooting entry), so no check failed when those lines were left in place.
- Change: added `git grep -n -w -E "Tk|Tkinter" -- docs/README.md docs/developer-tooling.md` returning no match. The task's file set and implemented change are unchanged.
