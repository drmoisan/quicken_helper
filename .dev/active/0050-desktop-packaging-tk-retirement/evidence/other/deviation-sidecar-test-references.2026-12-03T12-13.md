# Deviation: Sidecar Test References to the Deleted Package

Timestamp: 2026-12-03T12-13
Command: git grep -n -E "gui_viewers|tkinter" -- quicken_helper tests pyproject.toml config (before the edits)
EXIT_CODE: 0
Output Summary: Two upstream sidecar test files, merged after the plan was written and not named in [P1-T5], contained `gui_viewers` or `tkinter`. The [P1-T5] acceptance (and AC-1/AC-7) requires the search over `tests` to return no match, so both files received the minimal edit below. No production file under `quicken_helper/sidecar/` was edited.

| File | Before | After | Reason |
|---|---|---|---|
| `tests/sidecar/test_sidecar_convert_parity.py` | Module docstring cited `tests/gui_viewers/test_convert_tab_pipeline_parity.py` as the source of its I/O seams | The citation is removed; the seam description is unchanged | The cited file is deleted by DPK-2. |
| `tests/sidecar/test_sidecar_main.py` | `DENIED_MODULES` held `tkinter`; `test_sidecar_modules_import_no_network_or_gui_module` also rejected imports starting with `quicken_helper.gui_viewers` | `tkinter` and the `gui_viewers` clause removed; test renamed `test_sidecar_modules_import_no_network_or_schema_module` with its docstring adjusted | Both names refer to modules that no longer exist in the repository. The absence of `tkinter` from every module under `quicken_helper/` is asserted repository-wide by the AC-1 and AC-7 searches in [P1-T5] and [P3-T3]. |

Both files pass in the [P1-T5] task check (424 passed).
