# Task Check P6-T4

Timestamp: 2026-12-02T22-37
Command: sh SCRATCH/issue-32-taskcheck.sh quicken_helper.gui_viewers.category_popout,quicken_helper.gui_viewers tests/gui_viewers/test_category_popout.py tests/gui_viewers/test_gui_viewers_package.py
EXIT_CODE: 0
Output Summary: Black 0 (2 files would be left unchanged); Ruff 0 (All checks passed!); Pyright 0 (0 errors); pytest 0 (9 passed). For this selection: `quicken_helper/gui_viewers/__init__.py` 10/10 lines and 2/2 branches; category_popout.py 46/46 lines and 15/16 branches (`104->116` belongs to `open_normalize_modal`, outside this task). The `--cov=quicken_helper.gui_viewers` package argument also listed the other gui_viewers modules at low figures because this selection does not exercise them; the figure is informational only.

- Changed files: `tests/gui_viewers/test_category_popout.py` (extended; `test_compute_category_sets_coerces_dicts_to_dict_objects_and_splits` parametrized over dict, `to_dict`, attribute, and bare-object inputs, and `test_compute_category_sets_without_excel_module`), `tests/gui_viewers/test_gui_viewers_package.py` (new; `test_lazy_app_attribute_returns_app_class`, `test_unknown_attribute_raises_attribute_error`).
- Selection: S22 (the two files). Rule: a new or extended test file selects itself; no production file changed.
- `mex` is replaced through `monkeypatch.setattr` with a recording namespace; the application module is replaced through `monkeypatch.setitem(sys.modules, ...)` with a stub module, so no Tk window is created and `detect_system_font_scale` is not called (F11).
- The extension uses `cast("MatchSession", ...)` instead of new suppressions.
