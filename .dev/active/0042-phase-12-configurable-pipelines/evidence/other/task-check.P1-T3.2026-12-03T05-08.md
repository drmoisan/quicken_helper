# Task Check [P1-T3]

Timestamp: 2026-12-03T05-08
Command: sh SCRATCH/issue-42-taskcheck.sh quicken_helper.controllers.pipeline "quicken_helper/controllers/pipeline.py tests/controllers/test_pipeline.py" tests/controllers/test_pipeline.py tests/test_import_side_effects.py
EXIT_CODE: 0
Output Summary: run at 2026-12-03T05-01 after the construction tests were written: Black, Ruff `--no-fix`, Pyright exit 0; launcher pytest 59 passed (58 construction cases plus the import side-effect test), exit 0; `pipeline.py` 85% line coverage (run-time code uncovered until [P1-T4]); 0 `.hypothesis` lines in `git status --porcelain`.

- Changed files: `tests/controllers/test_pipeline.py` (new; basename checked unique under `tests/`).
- Selection rule: Grep of `tests/` for the token `quicken_helper.controllers.pipeline` (only the new test file), plus `tests/test_import_side_effects.py`.
- First pass at 05-00: Ruff and Pyright reported two imports (`functools`, `OperationCancelledError`) that only the [P1-T4] tests use; they were removed for this task and restored in [P1-T4]. Second pass at 05-01: every stage exit 0.
- Tests (AC-1 to AC-6): `test_configuration_errors_derive_from_value_error` (4), `test_pipeline_step_error_is_not_configuration_error`, `test_pipeline_step_rejects_empty_name`, `test_pipeline_rejects_empty_name`, `test_pipeline_copies_steps_at_construction`, `test_construction_rule_violation` (21: 11 inputs, rule 1 through `build_pipeline` only, rules 2 to 4 through both entry points), `test_rule_order_unknown_before_duplicate`, `test_rule_order_duplicate_before_missing_sink`, `test_rule_order_missing_before_order`, `test_step_registry_preserves_input_order`, `test_step_registry_rejects_duplicate_names`, `test_every_source_sink_placement` (24 permutations; the offender comes from `expected_order_offender`, written from the rule-4 text).
- The file was compacted during [P1-T4] to stay below 500 lines; the construction tests kept their names and assertions and pass in the [P1-T4] run.
