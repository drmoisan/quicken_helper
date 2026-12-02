# import-time-logging-configuration - Remediation Plan, Cycle 1

- **Issue:** #30 (pull request #31)
- **Cycle entry:** 2026-12-02T19-12; mode `design` (the inputs carry `Remediation-Path: full` and every finding is `Finding-Scope: design`)
- **Inputs:** `.dev/active/0030-import-time-logging-configuration/remediation-inputs.2026-12-02T19-12.md`; audits `policy-audit.2026-12-02T19-12.md`, `code-review.2026-12-02T19-12.md`, `feature-audit.2026-12-02T19-12.md` in the same folder
- **Scope:** Findings 1 to 4 (modified-file coverage of four legacy modules) and the two non-blocking notes on `tests/utilities/test_config_logging.py`. Finding 5 (`merge_tab.py` above 800 lines) is an owner decision held by the orchestrator: this plan adds no `config/file-size-baseline.json` entry and does not split the file.

## Required References

- Policy reading order: `.claude/skills/policy-compliance-order/SKILL.md`; rules `.claude/rules/general-code-change.md`, `.claude/rules/general-unit-test.md`, `.claude/rules/python.md`, `.claude/rules/python-suppressions.md`, `.claude/rules/self-explanatory-code-commenting.md`, `.claude/rules/tonality.md`.
- Tool routes, the test-execution launcher, Poetry forms, and command-text restrictions: `.claude/skills/execution-environment/SKILL.md`; this plan does not restate them. Evidence conventions: `.claude/skills/evidence-and-timestamp-conventions/SKILL.md`.

## Execution Terms

- `FEATURE` is `.dev/active/0030-import-time-logging-configuration`. `SCRATCH` resolves to `<session scratchpad>/issue-30/`; helper files are named `issue-30-<purpose>.<ext>`. Artifacts record the token `SCRATCH`, never a host path.
- Runtime tiers: pytest=CURRENT. Task checks and phase gates run test selections; the remediation gate [P5-T1] runs the selection defined under `### Remediation Gate Selection`.
- Evidence: every artifact is `FEATURE/evidence/<kind>/<name>.<timestamp>.md` with the UTC write time and carries `Timestamp:`, `Command:`, `EXIT_CODE:`, `Output Summary:`. A consumer selects the lexicographically greatest `<name>.*.md`. Task checks write `FEATURE/evidence/other/task-check.P<N>-T<M>.<timestamp>.md`.
- `BASE` is the output of `git merge-base origin/main HEAD`. The executor does not commit, push, or open pull requests.
- Change type: tests only. No file under `quicken_helper/` is edited, so the batch budget does not apply. No coverage exclusion, `# pragma: no cover`, `# noqa`, `# type: ignore`, or `# pyright:` comment is added. Stub modules receive attributes through a loop of `setattr(module, name, value)` over a name-to-value mapping, or through `vars(module)["<Name>"] = <class>`, so that no attribute suppression is needed (a `setattr` call with a constant string name is Ruff B010); `cast` types are quoted (Ruff TC006).
- Test rules for every new test: Arrange-Act-Assert, a docstring per test and helper, intent comments above loops, `monkeypatch` for every patch (patched at the import location used by the unit under test), no `tmp_path`, `tempfile`, real file read or write, real subprocess, or real Tk window. Assertions check behavior: parsed objects, stored state, widget contents, and recorded message-box, dialog, loader, and launcher calls.
- `SCRATCH/issue-30-remediation-coverage.py` (created in [P0-T4]): `--save <label>` copies `artifacts/python/coverage.json` to `SCRATCH/issue-30-cov-<label>.json`; `--targets` prints, for each file in `### Target Files` and for the totals, `covered_lines/num_statements`, `covered_branches/num_branches`, the line and branch percentages to two decimals computed from those counts, and PASS or FAIL against 64% line and 44% branch, exiting 1 on any FAIL; `--compare <label>` prints one FAIL line for each file under `quicken_helper/` whose `covered_lines` or `covered_branches` is below the saved copy and exits 1 on any FAIL. File keys are compared after replacing `\` with `/`.

### Target Files

| File | Covered at review (line, branch) | Required (ceil of 64% and 44%) | Delta needed |
|---|---|---|---|
| `quicken_helper/controllers/data_session.py` | 29/52, 0/4 | 34, 2 | +5 lines, +2 branches |
| `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py` | 38/269, 0/112 | 173, 50 | +135 lines, +50 branches |
| `quicken_helper/gui_viewers/merge_tab.py` | 287/490, 36/118 | 314, 52 | +27 lines, +16 branches |
| `quicken_helper/gui_viewers/probe_tab.py` | 23/130, 0/22 | 84, 10 | +61 lines, +10 branches |

### Regions Not Reachable Through Public Input

- `qif_file_parser_emitter.py`: the `_normalize_group` branches for a blank group header (the transaction pattern always captures a non-empty header); the `except` around the security record (`from_dict(QTag, ...)` ignores unknown keys); and `parse_transactions` called before `parse`, which raises `AttributeError` because `parse` sets `_PATTERN`. Tests enter through `parse` and the public `parse_*` and `break_into_sections` methods and target the other regions. These conditions are recorded as observations in [P2-T2] evidence and are not changed.
- Tests characterize current behavior. A result that differs from the field maps of the module (for example the `_is_account_list` heuristic classifying a four-field account header as an account list) is asserted as observed only when the tested path completes, and is recorded in `FEATURE/evidence/other/characterization-notes.<timestamp>.md`; production code is not changed.

### Test Selections

- S1 [P1-T1]: `tests/controllers/test_data_session.py`. S2 [P1-T2]: `tests/utilities/test_config_logging.py`.
- S3 [P2-T1], S4 [P2-T2]: `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_sections.py`, `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_transactions.py` respectively.
- S5 [P3-T1]: the test files that import `headless_tk` (none until [P3-T2]; recorded as "no selected tests"). S6 [P3-T2]: `tests/gui_viewers/test_merge_tab_actions.py`. S7 [P3-T3]: `tests/gui_viewers/test_merge_tab_previews.py`. S8 [P4-T1]: `tests/gui_viewers/test_probe_tab.py`.
- Rule: a changed test file selects itself; a changed test helper selects every test file that imports it. No production file changes. Existing tests are unaffected: no task changes a production symbol, and `tests/gui_viewers/test_merge_tab.py` (1201 lines) and `tests/gui_viewers/test_convert_tab.py` (730 lines) are not edited.

### Remediation Gate Selection

- The unit stage of [P5-T1] runs the full pytest suite. Rationale: the cycle's required outcome is per-file coverage of four modules that existing tests (for example `tests/gui_viewers/test_merge_tab.py`) also exercise, plus repository totals against `CLAUDE.md` `## Coverage Thresholds`; no narrower selection yields either figure. The executor records this derivation in `FEATURE/evidence/other/remediation-gate-selection.<timestamp>.md`.

## Stop Conditions

- `BLOCKED` is reported only before [P0-T1] (preflight defect, or a launcher or Poetry environment that cannot start).
- From [P0-T1] on, a failing test, a launcher refusal (`TEST_EXECUTION_POLICY_BLOCKED:`), a file-size denial, a Pyright `reportMissingImports` for `headless_tk` that the task cannot resolve without a suppression, a coverage run that writes no `artifacts/python/coverage.json`, or absent review templates at [P5-T3] stops execution: no further box is checked, and `FEATURE/evidence/other/execution-stop.<timestamp>.md` records the failure with the four fields.
- Exit 75 is a queue timeout: re-run after the lock holder finishes. Workers are never reduced.

## Implementation Plan (Atomic Tasks)

### Phase 0 — Remediation Baseline

- [x] [P0-T1] Capture the Black check over `.` in `FEATURE/evidence/remediation-baseline/black-baseline.<timestamp>.md`.
  - Acceptance: the artifact records the exit code and the count of files that would be reformatted; a clean tree prints `would be left unchanged`. Drift is recorded as found and not fixed.
- [x] [P0-T2] Capture Ruff `--no-fix` in `FEATURE/evidence/remediation-baseline/ruff-baseline.<timestamp>.md`.
  - Acceptance: the artifact records the exit code and finding count; a clean tree prints `All checks passed!`.
- [x] [P0-T3] Capture Pyright in `FEATURE/evidence/remediation-baseline/pyright-baseline.<timestamp>.md`.
  - Acceptance: the artifact records the exit code and the error count; a clean tree prints `0 errors`.
- [x] [P0-T4] Create `SCRATCH/issue-30-remediation-coverage.py` per `## Execution Terms`. When `artifacts/test-execution/run-scope.pytest.json` records scope `full` with an end instant at or after the stamp of `FEATURE/evidence/qa-gates/final-qc-pytest.2026-12-02T19-01.md`, run `--save cycle1-start` and `--targets`; otherwise read the figures of `### Target Files` from that artifact and `policy-audit.2026-12-02T19-12.md` section 1.2. Record `FEATURE/evidence/remediation-baseline/coverage-reference.<timestamp>.md` citing the orchestration's `Phase 0 baseline` artifact `FEATURE/evidence/baseline/pytest-coverage-baseline.2026-12-02T18-50.md`, the source used, the four rows, and the recomputed deltas. No test suite runs in this task.
  - Acceptance: the artifact lists the four files with covered and total lines and branches and the delta to 34/2, 173/50, 314/52, and 84/10; any mismatch with `### Target Files` is recorded and the recomputed delta replaces the table value for [P5-T1].

### Phase 1 — Data Session Tests and Config-Logging Test Notes

- [x] [P1-T1] Create `tests/controllers/test_data_session.py` for `DataSession` (Finding 1). Patch `load_transactions_with_stats`, `mex` (a namespace with `load_excel_rows` and `group_excel_rows`), and `map_group_to_excel_txn` on the `quicken_helper.controllers.data_session` module with recorders. Tests:
  - `test_load_qif_parses_path_and_records_transactions_and_stats` (a `str` path, passed as `cast("Path", <str>)` so Pyright accepts it, is coerced to `Path`; `encoding` is forwarded; `qif_txns`, `qif_path`, `qif_stats` are set; the list is returned);
  - `test_load_qif_reuses_cache_for_same_path` (loader called once over two calls); `test_load_qif_reloads_for_different_path`; `test_load_qif_reloads_when_cached_list_is_empty`;
  - `test_load_qif_propagates_loader_error_and_keeps_state` (`OSError` propagates; `qif_path` stays `None`);
  - `test_load_excel_maps_each_group_and_records_rows_groups_and_txns` (map called once per group in order); `test_load_excel_reuses_cache_for_same_path`; `test_load_excel_reloads_for_different_path`; `test_load_excel_propagates_reader_error_and_keeps_state`.
  - Acceptance: task check over S1 exits 0 with all nine tests passing; Black, Ruff, and Pyright clean on the file.
- [x] [P1-T2] Edit `tests/utilities/test_config_logging.py` (non-blocking notes). Annotate `_Recorder.calls` as `list[tuple[str, object]]`; keep `dict[str, Any]` only where it mirrors the `apply_config` seam type or narrows a nested template value, each with a one-line justification comment above it. Replace `test_ensure_dir_calls_mkdir_with_parents_and_exist_ok` with `test_configure_logging_default_ensure_dir_calls_mkdir_with_parents_and_exist_ok`: a stub log directory with `mkdir(**kwargs)` and `__truediv__` returning a `Path` is passed as `log_dir=cast("Path", stub)` with a recording `apply_config` and the default `ensure_dir`, asserting the single `mkdir` call `{"parents": True, "exist_ok": True}` and one `apply_config` call. The `vars(config_logging)` lookup and any import left unused are removed.
  - Acceptance: task check over S2 exits 0 with every test of the file passing; the file contains the token `list[tuple[str, object]]` once and the token `vars(config_logging)` zero times; Pyright reports `0 errors` with no new suppression.
- [x] [P1-T3] [phase-gate] Run the Phase 1 gate: Black check, Ruff `--no-fix`, Pyright repository-wide (no architecture or contract stage is defined), and the unit stage over S1 and S2; record `FEATURE/evidence/qa-gates/phase-gate.P1.<timestamp>.md` with the union and its rule.
  - Acceptance: every stage exits 0 in one pass; Black prints `would be left unchanged`; no test fails.

### Phase 2 — QIF Parser and Emitter Tests

- [x] [P2-T1] Create `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_sections.py` (Finding 2) over in-memory QIF strings and line lists, through public methods of `QifFileParserEmitter` only:
  - `test_break_into_sections_classifies_headers` (parametrized: `!Type:Bank`, `!Type:Cat`, `!Type:Tag`, `!Type:Memorized`, `!Type:Security`, an unrecognized `!Type:` value, `!Clear:AutoSwitch` skipped, `!Option:AutoSwitch` resolved by the next line and as the last line, and a leading non-header line) and `test_break_into_sections_collapses_consecutive_duplicate_sections`;
  - `test_parse_accounts_builds_accounts_from_caret_separated_entries` (name, type, description, limit, balance fields; `!Account` and `AutoSwitch` lines dropped; whitespace collapsed; empty input returns `[]`);
  - `test_parse_categories_sets_flag_fields_and_tax_schedule`; `test_parse_tags_builds_tags`;
  - `test_parse_entry_rejects_unknown_field_code` (parametrized over `parse_account_entry`, `parse_category_entry`, `parse_tag_entry`; `ValueError`) and `test_parse_entry_returns_none_for_empty_entry` (same three);
  - `test_parse_entry_returns_none_when_construction_fails` (module `from_dict` patched to raise; same three);
  - `test_emit_delegates_to_quicken_file_emit_qif` and `test_parse_returns_file_with_emitter_back_reference` (a list-only file with `!Type:Tag` and `!Type:Cat` sections parsed into tags and categories).
  - Acceptance: task check over S3 exits 0 with every named test passing; the file stays under 500 lines.
- [x] [P2-T2] Create `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_transactions.py` through `parse`, using the header form `!Account`, `N<name>`, `T<type>`, `^`, `!Type:<type>`:
  - `test_parse_bank_transaction_maps_fields` (date, amount as `Decimal`, payee, memo, check number, category, cleared `*`, account name, header code);
  - `test_parse_category_with_slash_sets_category_and_tag`; `test_parse_transaction_without_cleared_field_is_not_cleared`;
  - `test_parse_splits_builds_split_list` (two splits, one with a tag, memo and amount per split); `test_parse_split_without_amount_raises_value_error`;
  - `test_parse_investment_transaction_accepts_security_fields` (`!Type:Invst` with `Y`, `I`, `Q`, `O` lines);
  - `test_parse_transaction_rejects_unknown_field_code`; `test_parse_cleared_value_rejects_unknown_character`;
  - `test_parse_multiple_account_blocks_assigns_each_transaction_its_account`; `test_parse_account_header_without_transactions_yields_no_transactions`.
  Record the observations of `### Regions Not Reachable Through Public Input` in `FEATURE/evidence/other/characterization-notes.<timestamp>.md`.
  - Acceptance: task check over S4 exits 0 with every named test passing; the file stays under 500 lines; the notes artifact exists with the four fields.
- [x] [P2-T3] [phase-gate] Run the Phase 2 gate in the [P1-T3] form with the unit stage over S3 and S4; record `FEATURE/evidence/qa-gates/phase-gate.P2.<timestamp>.md`.
  - Acceptance: every stage exits 0 in one pass; no test fails.

### Phase 3 — Merge Tab Tests

- [x] [P3-T1] Create the helper `tests/gui_viewers/headless_tk.py` (not a `conftest.py`; no autouse fixture), imported by bare module name, which pytest's default `prepend` import mode and Pyright's importing-file directory resolution both find. It provides typed stubs (`VarStub` for `StringVar` and `BooleanVar`, `TextStub` with `configure`, `insert`, `delete`, `get`, `pack`, `pack_forget`, `ListboxStub` with `insert`, `get`, `delete`, `bind`, `curselection`, `selection_set`, and ttk widget stubs), `MessageBoxRecorder` (`showinfo`, `showerror`, `askyesno` with a configurable answer), `FileDialogStub` (configurable return values, recorded calls), and `import_with_headless_tk(monkeypatch, module_name, dialogs)`: it first imports the real module so its dependencies stay cached with the real `tkinter`, installs the stub `tkinter`, `tkinter.ttk`, `tkinter.filedialog`, and `tkinter.messagebox` with `monkeypatch.setitem(sys.modules, ...)` (and as attributes of the stub `tkinter`), removes the target with `monkeypatch.delitem`, records the parent package attribute of the target with `monkeypatch.setattr` (the fresh import rebinds it), and returns a fresh import, so teardown restores every entry and the package attribute.
  - Acceptance: task check over S5 records "no selected tests"; Black, Ruff, and Pyright clean on the file; the file stays under 300 lines.
- [x] [P3-T2] Create `tests/gui_viewers/test_merge_tab_actions.py` (Finding 3) using `import_with_headless_tk` for `quicken_helper.gui_viewers.merge_tab`, a recording match-session stub, and patches of `write_qif`, `mex`, `open_category_popout`, and `Path.exists`:
  - `test_load_uses_session_cache_and_reports_counts_and_parse_warnings`; `test_load_reports_loader_error_and_clears_session`; `test_load_qif_transactions_direct_path_falls_back_to_protocol_loader` (`load_transactions_with_stats` patched on `quicken_helper.controllers.qif_loader` to raise and `load_transactions_protocol` patched on the merge-tab module; the stats record the protocol count; no file is opened);
  - `test_auto_match_requires_session`; `test_auto_match_reports_session_error`;
  - `test_manual_unmatch_routes_selection` (parametrized: unmatched QIF selection, unmatched Excel selection, nothing selected, no session) and `test_manual_unmatch_pair_falls_back_to_session_pairs`;
  - `test_apply_and_save_requires_session`; `test_apply_and_save_declined_overwrite_writes_nothing`; `test_apply_and_save_writes_matched_only_transactions`; `test_apply_and_save_reports_write_error`;
  - `test_normalize_payees_requires_session_and_delegates`; `test_info_falls_back_to_message_box_when_text_fails`.
  - Acceptance: task check over S6 exits 0 with every named test passing; the file stays under 500 lines.
- [x] [P3-T3] Create `tests/gui_viewers/test_merge_tab_previews.py` with the same helper:
  - `test_cleared_to_char_maps_values` (parametrized: `None`, empty, `"no"`, `"yes"`, `"C"`, `"r"`, `"2"`, `EnumClearedStatus.CLEARED`, `EnumClearedStatus.RECONCILED`, an object without `name`, an unrecognized string);
  - `test_txn_to_dict_formats_date_amount_category_tag_and_splits`; `test_txn_to_dict_uses_tag_when_category_is_blank`;
  - `test_refresh_lists_seeds_previews_when_toggle_is_on` (pair, unmatched QIF, unmatched Excel; index `-1` for a transaction absent from the session lists);
  - `test_toggle_previews_shows_or_hides_preview_widgets` (parametrized on/off);
  - `test_update_preview_renders_selected_row` (parametrized `unqif`, `unx`, `pairs`), `test_update_preview_clears_without_selection`, `test_update_preview_reports_error_in_info`;
  - `test_why_not_requires_selection_and_reports_reason`.
  - Acceptance: task check over S7 exits 0 with every named test passing; the file stays under 500 lines.
- [x] [P3-T4] [phase-gate] Run the Phase 3 gate in the [P1-T3] form with the unit stage over S5 to S7; record `FEATURE/evidence/qa-gates/phase-gate.P3.<timestamp>.md`.
  - Acceptance: every stage exits 0 in one pass; no test fails.

### Phase 4 — Probe Tab Tests

- [x] [P4-T1] Create `tests/gui_viewers/test_probe_tab.py` (Finding 4) using `import_with_headless_tk` for `quicken_helper.gui_viewers.probe_tab`, with `qdx_probe`, `os`, `sys`, `subprocess`, and `decode_best_effort` replaced on the module by recording namespaces and `Path.exists` and `Path.read_bytes` patched:
  - `test_init_builds_widgets_and_binds_artifact_double_click`;
  - `test_browse_pickers_set_chosen_path` and `test_browse_pickers_keep_value_when_cancelled` (parametrized over the QDX, QIF, and output pickers);
  - `test_run_probe_rejects_missing_qdx`; `test_run_probe_fills_report_and_artifacts` (blank QIF passed as `None`; output passed as `Path`; "Probe completed." shown); `test_run_probe_reports_probe_failure`;
  - `test_open_artifact_folder_requires_selection`; `test_open_artifact_folder_dispatches_by_platform` (parametrized `win32` to `startfile`, `darwin` to `open`, `linux` to `xdg-open`, each with the artifact's parent folder); `test_open_artifact_folder_reports_launch_error`;
  - `test_preview_artifact_shows_decoded_text`; `test_preview_artifact_shows_hex_for_binary_data`; `test_preview_artifact_requires_existing_selection`; `test_preview_artifact_reports_read_error`; `test_selected_artifact_returns_none_when_listbox_get_fails`.
  - Acceptance: task check over S8 exits 0 with every named test passing; the file stays under 500 lines.
- [x] [P4-T2] [phase-gate] Run the Phase 4 gate in the [P1-T3] form with the unit stage over S8; record `FEATURE/evidence/qa-gates/phase-gate.P4.<timestamp>.md`.
  - Acceptance: every stage exits 0 in one pass; no test fails.

### Phase 5 — Remediation Gate and Self-Review

- [x] [P5-T1] Run the remediation gate: Black check, Ruff `--no-fix`, Pyright, then the launcher pytest suite per `### Remediation Gate Selection` with `--cov=quicken_helper --cov-branch --cov-report=term-missing`; run `issue-30-remediation-coverage.py --save cycle1-end` and `--targets`; record `FEATURE/evidence/qa-gates/remediation-gate.<timestamp>.md` with each step's command, exit code, and finding count, the passed and failed counts, the four target rows, and the totals.
  - Acceptance: Black prints `would be left unchanged`, Ruff `All checks passed!`, Pyright `0 errors`; pytest exits 0 with zero failures; `--targets` exits 0, so each target file is at or above 64% line and 44% branch and the totals are at or above 64% line and 44% branch. A failure or rewrite is fixed in a test file and the gate restarts from Black.
- [x] [P5-T2] Run `issue-30-remediation-coverage.py --compare cycle1-start` (when [P0-T4] saved it; otherwise compare totals and the eight changed files with `final-qc-pytest.2026-12-02T19-01.md`), count the logical lines of every created or edited test file, search those files for `# type: ignore`, `# noqa`, `# pyright:`, `tmp_path`, and `tempfile`, run `git diff --name-only HEAD` (the cycle-start commit; the executor does not commit, and the diff from `BASE` also lists the branch's earlier commits under `quicken_helper/`) and `git status --porcelain`, and record `FEATURE/evidence/qa-gates/coverage-comparison.<timestamp>.md`.
  - Acceptance: the comparison prints no FAIL line; every created or edited test file is at most 500 logical lines (the helper at most 300); the search finds no match in the seven created files and no match added to `tests/utilities/test_config_logging.py`; the changes outside `FEATURE` and `.claude/agent-memory/` are exactly the seven created files (six test modules and `tests/gui_viewers/headless_tk.py`) and `tests/utilities/test_config_logging.py`, with no path under `quicken_helper/`, `config/`, or `pyproject.toml`.
- [x] [P5-T3] Self-review: walk the policy-audit, code-review, and feature-audit templates staged by the orchestrator under `SCRATCH/templates/` (`.dev/templates/policy_audit/` does not exist in this repository) against the diff from `BASE` plus working-tree changes, and write `FEATURE/evidence/qa-gates/self-review.<timestamp>.md` with one PASS, FAIL, or N/A row per checklist item, the status of Findings 1 to 4 and both notes, and Finding 5 recorded as held for the owner decision.
  - Acceptance: no FAIL row; a FAIL is fixed, the gate re-runs from [P5-T1], and the self-review is rewritten.

## Finding Traceability

| Item | Implementing task(s) | Check that fails when the item is unmet |
|---|---|---|
| Finding 1 `data_session.py` | [P1-T1] | [P5-T1] `--targets` row; S1 tests |
| Finding 2 `qif_file_parser_emitter.py` | [P2-T1], [P2-T2] | [P5-T1] `--targets` row; S3 and S4 tests |
| Finding 3 `merge_tab.py` | [P3-T1] to [P3-T3] | [P5-T1] `--targets` row; S6 and S7 tests |
| Finding 4 `probe_tab.py` | [P3-T1], [P4-T1] | [P5-T1] `--targets` row; S8 tests |
| Note `Any` in `_Recorder.calls` | [P1-T2] | [P1-T2] token count; Pyright |
| Note `vars(config_logging)` lookup | [P1-T2] | [P1-T2] token count; renamed test |
| No regression | all | [P5-T2] comparison; [P5-T1] totals |

## Pre-Mortem

- Review checklists: docstrings, loop intent comments, AAA layout, and assertion messages are required in every new test; suppressions, temporary files, and file sizes are checked in [P5-T2]; [P5-T3] walks the three templates and records Finding 5 as held.
- Coverage: per-file figures come from the single full run of [P5-T1] as counts over `num_statements` and `num_branches`, not the combined percentage; the parser tests enter through `parse` because `_PATTERN` is set there; unreachable regions are listed so the thresholds are met from reachable code; no production file is excluded.
- Mirror parity: not applicable; only files under `tests/` change, none is in `.push-down-manifest.json`, and no fact of the execution-environment brief changes.
- File size: every new test file targets under 500 lines and the helper under 300; merge-tab tests are split across two files; `tests/gui_viewers/test_merge_tab.py` and `tests/gui_viewers/test_convert_tab.py` are not edited; `merge_tab.py` is not edited (Finding 5 held).
- Test isolation: one `pytest -n auto` run through the launcher per gate, re-run only after a fix; stub modules are installed and the fresh GUI module is removed and restored only through `monkeypatch.setitem` and `monkeypatch.delitem`, after the real module and its dependencies are imported, so later tests in the same worker keep the original module objects; `Path` methods, dialogs, the probe launcher calls, and `write_qif` are patched, so no test touches the filesystem, a process, or a display.
- CI-only behavior: CI runs the suite on Windows with `-n auto`; the platform dispatch test patches `sys` on the module, so it does not depend on the host platform; Pyright is pinned to Windows, so the Linux static job reports the same results.
- Evidence: every artifact is under `FEATURE/evidence/<kind>/` with the four fields; static baselines use `remediation-baseline`; scratch paths are recorded as `SCRATCH`.
