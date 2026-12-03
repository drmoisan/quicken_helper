# Headless Helper Control (Pass-Before / Pass-After)

Timestamp: 2026-12-03T05-31
Command: sh SCRATCH/issue-42-taskcheck.sh none "tests/gui_viewers/headless_tk.py" tests/gui_viewers/test_merge_tab_actions.py tests/gui_viewers/test_merge_tab_previews.py tests/gui_viewers/test_probe_tab.py (before the edit); the same command plus tests/test_import_side_effects.py (after the edit); git diff BASE -- tests/gui_viewers/headless_tk.py; git status --porcelain -- tests/gui_viewers/
EXIT_CODE: 0
Output Summary: pass-before 58 passed (exit 0) against the unedited helper; pass-after 58 passed for the three modules plus 1 for `tests/test_import_side_effects.py` = 59 passed (exit 0); Black, Ruff `--no-fix`, and Pyright ("0 errors") clean on the helper in both runs; the three modules are unedited (`git status --porcelain -- tests/gui_viewers/` lists only ` M tests/gui_viewers/headless_tk.py`); helper length 327 lines.

`BASE` = `git merge-base origin/main HEAD` = `5d3556497d5d8f0f99818ed6a211a2f968269ecc`.

## Runs

| Run | Time (UTC) | Modules | Result |
|---|---|---|---|
| Pass-before | 2026-12-03T05-30 | `test_merge_tab_actions.py`, `test_merge_tab_previews.py`, `test_probe_tab.py` | 58 passed, exit 0 |
| Pass-after | 2026-12-03T05-31 | the same three, plus `tests/test_import_side_effects.py` | 59 passed (58 + 1), exit 0 |

## Diff Summary (`git diff BASE -- tests/gui_viewers/headless_tk.py`)

Added members:
- `VarStub.traces` (initialized in `__init__`).
- `VarStub.trace_add(mode, callback)`, which appends `(mode, callback)` to `traces` and does not change `set`.
- `WidgetStub.master`, stored from the first positional argument, or `None` when there is none.
- `WidgetStub.destroy` and `WidgetStub.update_idletasks`, which accept the call and ignore it.
- `TextStub.see`.
- `Radiobutton` and `Combobox` in `ttk_names`.

Every new member has a docstring. `traces` is listed in the `VarStub` class docstring, and `master` in the `WidgetStub` class docstring.

The diff removes only these lines; no member is removed:
- The `ttk_names` line, replaced by the eight-name tuple.
- The one-line `VarStub` class docstring, replaced by a docstring with an `Attributes:` section.
- The `WidgetStub` class docstring line `Geometry and configuration calls are accepted and ignored.`, replaced by the two-line sentence that also names `destroy` and `update_idletasks`.
- The `WidgetStub.__init__` docstring line, replaced by a line that states `master` is recorded.

All other changes are additions.
