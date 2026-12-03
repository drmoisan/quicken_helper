# Final QC: Pytest (Full Suite with Coverage)

Timestamp: 2026-12-03T05-37
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/ --cov=quicken_helper --cov-branch --cov-report=term-missing -rA; then python SCRATCH/issue-42-coverage.py --save final, --totals, --table (through SCRATCH/issue-42-full.sh final)
EXIT_CODE: 0
Output Summary: 1177 passed, 0 failed, 0 errors (the Phase 0 baseline had 1014 passed). Repository line coverage is 4422/4637 = 95.36% and branch coverage is 1285/1384 = 92.85%; `--totals` prints `PASS` for both metrics against 85% line and 75% branch. `git status --porcelain` after the run lists no `.hypothesis` path; `git check-ignore -v .hypothesis/constants` names `.gitignore:22:/.hypothesis/`.

Pass type: full
Tier: CURRENT
Restart reason: none (first final-QA pass; no restart)
Trigger files: none
Duration seconds: 10

## Coverage of Selected Files

| File | Lines covered/total | Branches covered/total |
|---|---|---|
| `quicken_helper/controllers/pipeline.py` | 95/95 | 26/26 |
| `quicken_helper/controllers/conversion_pipeline.py` | 94/94 | 16/16 |
| `quicken_helper/gui_viewers/convert_tab.py` (read-only; exercised by the parity test) | 206/236 (Phase 0: 177/236) | 44/58 (Phase 0: 30/58) |
| TOTAL | 4422/4637 | 1285/1384 |

## Required Passes

- `tests/test_import_side_effects.py`: 1 passed (AC-24).
- The three helper-dependent modules passed (AC-21):
  - `tests/gui_viewers/test_merge_tab_actions.py`: 16 passed.
  - `tests/gui_viewers/test_merge_tab_previews.py`: 22 passed.
  - `tests/gui_viewers/test_probe_tab.py`: 20 passed.
- Every property test passed (AC-33).

## Passing Property Node IDs

- `tests/controllers/test_pipeline_properties.py::test_property_composition_runs_each_step_once_in_order`
- `tests/controllers/test_pipeline_properties.py::test_property_construction_matches_rule_oracle`
- `tests/controllers/test_pipeline_properties.py::test_property_build_pipeline_reports_first_unknown_name`
- `tests/controllers/test_pipeline_properties.py::test_property_step_registry_maps_unique_names_in_order`
- `tests/controllers/test_pipeline_properties.py::test_property_step_registry_rejects_repeated_names`
- `tests/controllers/test_conversion_pipeline_properties.py::test_property_request_validation_names_first_undocumented_field`
- `tests/controllers/test_conversion_pipeline_properties.py::test_property_filter_step_equals_helper_and_keeps_input`
- `tests/controllers/test_conversion_pipeline_properties.py::test_property_filter_step_with_empty_options_keeps_records`
- `tests/controllers/test_conversion_pipeline_properties.py::test_property_filter_steps_commute`

## Notes

- The saved coverage report is `SCRATCH/issue-42-cov-final.json`, which [P4-T3] compares with `SCRATCH/issue-42-cov-phase0.json`.
- The only `git status --porcelain` line that contains the text `hypothesis` is the agent-memory file `.claude/agent-memory/atomic-executor/project_hypothesis_storage_writes.md`, which is not a `.hypothesis` cache path.
