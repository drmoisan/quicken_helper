# Coverage Comparison and Scope Check

Timestamp: 2026-12-02T22-41
Command: sh SCRATCH/issue-32-scope.sh (runs `issue-32-coverage.py --compare phase0`, logical line counts, basename search, token searches, `open(` listing, `pyproject.toml` searches, `git diff --name-only HEAD`, `git status --porcelain`, and the path-limited `git diff --name-only BASE -- ...`)
EXIT_CODE: 0
Output Summary: `--compare phase0` compared 79 files with 0 `FAIL` lines; every created or extended test file is under 500 logical lines; each created basename matches exactly one path under `tests/`; no forbidden token in created files and no count increase in extended files; the one `open(` match is a fake path method; `pyproject.toml` has no `omit`, `exclude_lines`, or `hypothesis`; the `BASE` path-limited diff lists no path.

- `BASE`: `git merge-base origin/main HEAD` = `8d65ec9a726fd1412f2da543b26620bb68c017be`.
- This is the second run of the check. The first run (22-39) found `mkdir` once in the created files: a prose mention in the module docstring of `tests/legacy/test_qif_writer_legacy_write.py`. The docstring was reworded, the final QA loop was restarted at [P7-T1] (`final-qc-python-static.2026-12-02T22-40.md`, `final-qc-pytest.2026-12-02T22-40.md`), and this run reports 0.

## Regression (AC-9)

`--compare phase0`: `Compared 79 files; FAIL lines: 0` (no per-file line or branch drop against `SCRATCH/issue-32-cov-phase0.json`). Repo-wide: line 3403/4376 to 4021/4376; branch 792/1354 to 1187/1354.

## Logical line counts (AC-12)

| File | Kind | Lines |
|---|---|---|
| tests/controllers/test_io_service_errors.py | created | 119 |
| tests/controllers/test_match_excel_workflows.py | created | 323 |
| tests/controllers/test_match_session_internals.py | created | 206 |
| tests/data_model/excel/test_excel_split.py | created | 97 |
| tests/data_model/excel/test_excel_transaction.py | created | 220 |
| tests/data_model/interfaces/test_enum_cleared_status.py | created | 88 |
| tests/data_model/q_wrapper/test_qif_file_emit_fallbacks.py | created | 426 |
| tests/data_model/q_wrapper/test_qif_security_ordering.py | created | 106 |
| tests/data_model/q_wrapper/test_qif_transaction_ordering.py | created | 265 |
| tests/data_model/q_wrapper/test_qif_value_object_ordering.py | created | 207 |
| tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_edges.py | created | 167 |
| tests/gui_viewers/test_csv_profiles.py | created | 99 |
| tests/gui_viewers/test_gui_viewers_package.py | created | 45 |
| tests/gui_viewers/test_helpers.py | created | 362 |
| tests/gui_viewers/test_tk_protocols.py | created | 118 |
| tests/legacy/test_qdx_probe_cli.py | created | 253 |
| tests/legacy/test_qif_writer_legacy_write.py | created | 242 |
| tests/utilities/test_converters_collection_edges.py | created | 60 |
| tests/utilities/test_converters_scalar_edges.py | created | 152 |
| tests/utilities/test_core_util_convert_value.py | created | 277 |
| tests/utilities/test_data_conversion.py | created | 38 |
| tests/utilities/test_excel_io.py | created | 75 |
| tests/controllers/test_category_match_session.py | extended | 316 |
| tests/controllers/test_match_helpers.py | extended | 205 |
| tests/controllers/test_qif_loader_protocol.py | extended | 276 |
| tests/controllers/test_txn_compare.py | extended | 138 |
| tests/gui_viewers/test_category_popout.py | extended | 223 |
| tests/legacy/test_qfx_to_txn.py | extended | 441 |

## Basenames (AC-12)

Each of the 22 created basenames matches exactly 1 path under `tests/` (excluding `__pycache__`).

## Token searches (AC-8, AC-10)

- Created files: `tmp_path` 0, `tempfile` 0, `mkdir` 0, `subprocess` 0, `os.system` 0, `# type: ignore` 0, `# noqa` 0, `# pyright:` 0, `# pragma: no cover` 0. (`tmp_path` was confirmed separately with a repository search: its only matches are in the unedited `tests/gui_viewers/test_merge_tab.py`.)
- Extended files, `git show HEAD:<path>` count to working-tree count: `# type: ignore` unchanged in each file (test_category_match_session 4 to 4, test_match_helpers 3 to 3, test_qif_loader_protocol 6 to 6, test_txn_compare 10 to 10, test_category_popout 9 to 9, test_qfx_to_txn 4 to 4); every other token 0 to 0.

## `open(` matches (AC-10)

- Created files: `tests/gui_viewers/test_csv_profiles.py:36` `def open(self, mode: str, **kwargs: object)`, the method of the fake path object passed to the CSV writers. `tests/legacy/test_qif_writer_legacy_write.py` replaces the module-level `open` of `qif_writer` through `monkeypatch.setattr` (no `open(` text).
- Added lines of extended files: none.

## `pyproject.toml` (AC-6, AC-11)

`omit` 0, `exclude_lines` 0, `hypothesis` 0.

## Change set (AC-5, AC-7, AC-11, AC-12)

- `git diff --name-only BASE -- quicken_helper/ .github/workflows/ci.yml pyproject.toml poetry.lock tests/utilities/test_converters_scalar.py tests/gui_viewers/test_merge_tab.py tests/gui_viewers/test_convert_tab.py`: no path; `git status --porcelain` on the same paths: no entry.
- `git diff --name-only HEAD` and `git status --porcelain`: outside `FEATURE` (`.dev/active/0032-coverage-threshold-increase/`) and `.claude/agent-memory/`, the changes are exactly the 22 created and 6 extended test files listed above, which are the files of `### Test Selections` S1 to S22. No `_residual` file exists ([P7-T3] skip branch).
