# Task Check [P1-T5]

Timestamp: 2026-12-03T12-13
Command: black --check on the changed Python files; ruff check --no-fix (repository); pyright (repository, because pyproject.toml changed); poetry check --lock; env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/test_import_side_effects.py tests/controllers tests/utilities/test_csv_profiles.py tests/sidecar/test_sidecar_main.py tests/sidecar/test_sidecar_convert_parity.py
EXIT_CODE: 0
Output Summary: Black 3 files would be left unchanged; Ruff All checks passed!; Pyright 0 errors, 0 warnings, 0 informations; poetry check --lock exit 0 (one pre-existing advisory warning about [project.dependencies]); selection 424 passed, 0 failed. Acceptance searches all return no match: `git grep -n -E "gui_viewers|tkinter" -- quicken_helper tests pyproject.toml config` (and with `--untracked`), `git grep -n -E "fmt_excel_row|decode_best_effort|TextWidgetProtocol" -- quicken_helper tests`, `git grep -n -E "set_text|fmt_txn|_looks_binary|_too_many_controls" -- quicken_helper tests`. `quicken_helper/gui_viewers` and `tests/gui_viewers` are absent (ls: No such file or directory). `config/file-size-baseline.json` parses with schemaVersion 1, hardLimit 800, files {}. `pyproject.toml` keeps `pythonPlatform = "Windows"` under `[tool.pyright]` and contains no "probe_tab" or "scaling.py".

## Changed Files

- Deleted with `git rm -r`: `quicken_helper/gui_viewers/` (`__init__.py`, `app.py`, `category_popout.py`, `convert_tab.py`, `csv_profiles.py`, `helpers.py`, `merge_tab.py`, `message_box_api.py`, `probe_tab.py`, `scaling.py`, `tk_protocols.py`) and `tests/gui_viewers/` (`headless_tk.py`, `test_app.py`, `test_category_popout.py`, `test_convert_tab.py`, `test_convert_tab_pipeline_parity.py`, `test_gui_viewers_package.py`, `test_helpers.py`, `test_merge_tab.py`, `test_merge_tab_actions.py`, `test_merge_tab_previews.py`, `test_probe_tab.py`, `test_tk_protocols.py`); leftover untracked `__pycache__` folders removed.
- `quicken_helper/__init__.py`: `gui_viewers` removed from both comment lines.
- `config/file-size-baseline.json`: both entries removed; `files` is `{}`.
- `pyproject.toml`: the `quicken_helper/gui_viewers/probe_tab.py` per-file-ignore block removed; the `[tool.pyright]` comment reworded to name no module.
- `tests/sidecar/test_sidecar_convert_parity.py` and `tests/sidecar/test_sidecar_main.py`: minimal edits outside the task text, recorded in `evidence/other/deviation-sidecar-test-references.<timestamp>.md`.
- `tests/test_import_side_effects.py` unchanged.

The new and moved files were staged with `git add` so that the tracked-file form of `git grep` sees them; nothing is committed.

## Selection

Rule: the plan's stated selection for this task (`tests/test_import_side_effects.py`, `tests/controllers/`, `tests/utilities/test_csv_profiles.py`) plus the two edited test files.
