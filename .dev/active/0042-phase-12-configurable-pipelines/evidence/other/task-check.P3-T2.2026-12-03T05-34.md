# Task Check [P3-T2]

Timestamp: 2026-12-03T05-34
Command: sh SCRATCH/issue-42-taskcheck.sh quicken_helper.controllers.conversion_pipeline "tests/gui_viewers/headless_tk.py tests/gui_viewers/test_convert_tab_pipeline_parity.py" tests/gui_viewers/test_convert_tab_pipeline_parity.py tests/gui_viewers/test_merge_tab_actions.py tests/gui_viewers/test_merge_tab_previews.py tests/gui_viewers/test_probe_tab.py tests/controllers/test_conversion_pipeline.py tests/controllers/test_conversion_pipeline_run.py tests/controllers/test_conversion_pipeline_properties.py tests/test_import_side_effects.py
EXIT_CODE: 0
Output Summary: Black, Ruff `--no-fix`, Pyright ("0 errors") exit 0; launcher pytest 129 passed, exit 0; all eleven matrix cases and four controls pass; 0 `.hypothesis` lines in `git status --porcelain`; `tests/gui_viewers/test_convert_tab_pipeline_parity.py` is 313 lines.

- Changed files: `tests/gui_viewers/test_convert_tab_pipeline_parity.py` (new; a Glob of `tests/**/test_convert_tab_pipeline_parity.py` before creation matched nothing; imports `from headless_tk import ...`).
- Selection rule: Grep of `tests/` for the helper token `headless_tk` (the helper's three dependent modules and the new parity file) and the conversion token `conversion_pipeline` (the three conversion test files and the parity file), plus `tests/test_import_side_effects.py`.
- First pass at 05-33: 15 passed; Pyright reported four partially-unknown lambda parameters in the fixture. They were replaced by the typed functions `is_existing_file` and `exists`. A draft `# type: ignore[arg-type]` was replaced by typing `ParityCase.profile` as `cp.CsvProfile`, so the file holds no suppression. Second pass: every stage exits 0.
- Fixture `parity_env`:
  - Imports the fresh module through `import_with_headless_tk(monkeypatch, "quicken_helper.gui_viewers.convert_tab", FileDialogStub())`.
  - Patches `_is_existing_file` on the fresh module to return `True` and `Path.exists` to return `False`.
  - Installs an `ofxparse` stub module without `OfxParser`.
  - Patches `qif_loader.open_for_read` and `qfx_to_txns.open_for_read` with in-memory text, `qif_writer._open_for_write` with a store of non-closing `StringIO` streams, and `Path.open`, which serves mode `"w"` from the same store and raises `AssertionError` for any other mode.
- Tab: `ConvertTab(WidgetStub(), mb=MessageBoxRecorder(), session=None)`. Options are set through its public variables and `payees_text.insert`. The date fields hold ` 2024-01-05 ` and ` 2024-02-15 `, and the payee text is `Grocer, Coffee`. The request uses the trimmed dates and `("Grocer", "Coffee")`.
- Evidence: `FEATURE/evidence/qa-gates/parity-node-ids.2026-12-03T05-34.md`, `FEATURE/evidence/regression-testing/parity-discrimination.2026-12-03T05-34.md`.
