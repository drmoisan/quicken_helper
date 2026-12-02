# Coverage Comparison and Change Checks ([P5-T2], remediation cycle 1)

Timestamp: 2026-12-02T19-50
Command: sh SCRATCH/issue-30-rem-compare.sh, which runs: poetry run python SCRATCH/issue-30-remediation-coverage.py --compare cycle1-start; wc -l over the seven created test files and tests/utilities/test_config_logging.py; grep -n -e "# type: ignore" -e "# noqa" -e "# pyright:" -e "tmp_path" -e "tempfile" over the seven created files; the same search over the added lines of git diff HEAD -- tests/utilities/test_config_logging.py; git diff --name-only HEAD; git status --porcelain
EXIT_CODE: 0
Output Summary:
- `--compare cycle1-start`: exit 0, "compared 79 files; 0 FAIL" (no file under `quicken_helper/` has fewer covered lines or covered branches than at cycle start).
- Logical lines (all at or below 500; the helper at or below 300):
  - `tests/controllers/test_data_session.py`: 279
  - `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_sections.py`: 288
  - `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_transactions.py`: 158
  - `tests/gui_viewers/headless_tk.py`: 295
  - `tests/gui_viewers/test_merge_tab_actions.py`: 469
  - `tests/gui_viewers/test_merge_tab_previews.py`: 296
  - `tests/gui_viewers/test_probe_tab.py`: 379
  - `tests/utilities/test_config_logging.py` (edited): 301
- Suppression and temporary-file search: no match in the seven created files (grep exit 1); no match in the lines added to `tests/utilities/test_config_logging.py` (grep exit 1).
- `git diff --name-only HEAD` (HEAD is the cycle-start commit): `.claude/agent-memory/task-researcher/MEMORY.md` (pre-existing, not changed by this cycle), the remediation plan (check-offs), and `tests/utilities/test_config_logging.py`.
- `git status --porcelain`: untracked additions are the seven created test files, evidence files under `FEATURE`, and `.claude/agent-memory/` entries.
- Changes outside `FEATURE` and `.claude/agent-memory/`: exactly the seven created files (six test modules and `tests/gui_viewers/headless_tk.py`) and `tests/utilities/test_config_logging.py`. No path under `quicken_helper/`, `config/`, or `pyproject.toml` changed.
