# import-time-logging-configuration - Plan

- **Issue:** #30
- **Parent (optional):** none
- **Owner:** repository owner
- **Last Updated:** 2026-12-02
- **Status:** Draft
- **Version:** 0.3
- **Work Mode:** full-feature
- **Spec:** `.dev/active/0030-import-time-logging-configuration/spec.md` (AC1 to AC13; authoritative)
- **User story:** `.dev/active/0030-import-time-logging-configuration/user-story.md` (US1 to US7)
- **Research (design of record):** `.dev/active/0030-import-time-logging-configuration/research/2026-12-02T18-40-import-time-logging-configuration-research.md` (sections 2.2, 4.1, 4.2, 5.1 to 5.3, 6)

## Required References

- Policy reading order: `.claude/skills/policy-compliance-order/SKILL.md`; rules `.claude/rules/general-code-change.md`, `.claude/rules/general-unit-test.md`, `.claude/rules/python.md`, `.claude/rules/python-suppressions.md`, `.claude/rules/self-explanatory-code-commenting.md`, `.claude/rules/tonality.md`.
- Tool routes, the test-execution launcher, Poetry forms, command-text restrictions, and the batch budget: `.claude/skills/execution-environment/SKILL.md`; this plan does not restate them. Evidence conventions: `.claude/skills/evidence-and-timestamp-conventions/SKILL.md`.

## Execution Terms

- `FEATURE` is `.dev/active/0030-import-time-logging-configuration`. `SCRATCH` resolves to `<session scratchpad>/issue-30/`; helper files are named `issue-30-<purpose>.<ext>`. Artifacts record the token `SCRATCH`, never a host path.
- Runtime tiers: pytest=CURRENT (`FEATURE/evidence/baseline/test-cadence-tier.2026-12-02T18-35.md`, reason `TIER_CONFIG_MISSING`). The `Phase 0 baseline` and the final QA loop are local full runs; task checks and phase gates run selections (`## Test Cadence (Mandatory)` of the `atomic-plan-contract` skill).
- Evidence: every artifact is `FEATURE/evidence/<kind>/<name>.<timestamp>.md` with the UTC write time and carries `Timestamp:`, `Command:`, `EXIT_CODE:`, `Output Summary:`. A consumer selects the lexicographically greatest `<name>.*.md`.
- `BASE` is the output of `git merge-base origin/main HEAD`. The executor does not commit, push, or open pull requests; the orchestrator does. Every name-listing diff is paired with `git status --porcelain`.
- Batch budget: the change edits eight production Python files, above the direct-mode cap of the brief's `## Batch Budget`. The orchestrator runs the executor non-isolated in the feature worktree whose `artifacts/orchestration/orchestrator-state.json` selects the `large` route; a `PYTHON_LARGE_PATH_REQUIRED` denial is a stop condition.
- `quicken_helper/gui_viewers/merge_tab.py` is above 800 lines; [P2-T4] only deletes lines from it, which the file-size hook permits because the file does not grow.
- `SCRATCH/issue-30-coverage.py` ([P0-T2]): `--save <label>` copies `artifacts/python/coverage.json` to `SCRATCH/issue-30-cov-<label>.json`; `--summary` prints totals as covered/total lines and branches with percentages to two decimals and the per-file table (`covered_lines`, `num_statements`, `missing_lines`, `covered_branches`, `num_branches`, `missing_branches`, percentages); `--compare <label>` prints one PASS or FAIL line per rule of `### Coverage Rules` and exits 1 on any FAIL. File keys are compared after replacing `\` with `/`.

### Coverage Rules (used by [P4-T2])

- R1: totals at or above 64% line and 44% branch (`CLAUDE.md` `## Coverage Thresholds`).
- R2: `quicken_helper/utilities/config_logging.py` has `missing_lines` 0 and `missing_branches` 0 (every added line and branch covered, AC12).
- R3: for `quicken_helper/gui_viewers/app.py` and the five deletion-only modules (`quicken_helper/controllers/data_session.py`, `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py`, `quicken_helper/gui_viewers/convert_tab.py`, `quicken_helper/gui_viewers/merge_tab.py`, `quicken_helper/gui_viewers/probe_tab.py`), `missing_lines` and `missing_branches` are at most their baseline values. Percentages are recorded but not compared, because deleting three covered statements lowers the percentage of a file below 100% without uncovering any line. The lines of `main()` in `app.py` are absent from `missing_lines`.
- R4: every other file under `quicken_helper/` has line and branch percentages at or above baseline.

### Test Selections

- S1 ([P1-T1], [P1-T2]): `tests/utilities/test_config_logging.py`, `tests/utilities/test_core_utilities.py` (imports `quicken_helper.utilities`).
- S2 ([P2-T1]): `tests/test_import_side_effects.py`.
- S3 ([P2-T2]): `tests/gui_viewers/test_app.py`.
- S4 ([P2-T3]): `tests/data_model/qif_parsers_emitters/test_emitter_integration_min.py`, `tests/gui_viewers/test_convert_tab.py`, `tests/gui_viewers/test_merge_tab.py`, `tests/gui_viewers/test_app.py`.
- S5 ([P2-T4]): `tests/gui_viewers/test_convert_tab.py`, `tests/gui_viewers/test_merge_tab.py`, `tests/gui_viewers/test_app.py`, `tests/test_import_side_effects.py`.
- Rule: mirrored test files plus every test file that imports or names a changed module (searched in `tests/` for the module names, `DataSession`, `QifFileParserEmitter`, `ConvertTab`, `MergeTab`, `ProbeTab`, and `quicken_helper.utilities import`). `tests/test_import_side_effects.py` is left out of S3 and S4 because it fails by design until [P2-T4]; S5 includes it and must pass. Phase 3 changes no Python file, so its selection is empty.

### Existing Test Dispositions

- `tests/gui_viewers/test_app.py`: updated by [P2-T2] (adds the `main()` test; fixture `app_mod` and `test_app_init_builds_tabs` unchanged).
- `tests/gui_viewers/test_convert_tab.py` (730 lines), `tests/gui_viewers/test_merge_tab.py`, `tests/data_model/qif_parsers_emitters/test_emitter_integration_min.py`, `tests/utilities/test_core_utilities.py`: unchanged; a search of `tests/` for `logging`, `LOGGING`, and `dictConfig` returns no match, so no existing test asserts on logging configuration (research 1.2, 5.4). Their module re-imports stop writing `logs/app.log`.

## Stop Conditions

- The executor reports `BLOCKED` only before [P0-T1] (a preflight defect, or a launcher or Poetry environment that cannot start).
- From [P0-T1] on, a failing test outside the named [P2-T1] expected failure, a launcher refusal (`TEST_EXECUTION_POLICY_BLOCKED:`), a batch-budget or file-size denial, a coverage run that writes no `artifacts/python/coverage.json`, or absent review templates at [P4-T4] stops execution: the executor checks no further box, records the failure in `FEATURE/evidence/other/execution-stop.<timestamp>.md` with the four fields, and reports it.
- Exit 75 is a queue timeout: re-run after the lock holder finishes. Workers are never reduced.

## Implementation Plan (Atomic Tasks)

### Phase 0 — Baseline Capture

- [x] [P0-T1] Capture static baselines in `FEATURE/evidence/baseline/`: `black-baseline.<timestamp>.md` (Black check over `.`), `ruff-baseline.<timestamp>.md` (Ruff `--no-fix`), `pyright-baseline.<timestamp>.md` (Pyright).
  - Acceptance: each records its exit code and finding count; Black prints `would be left unchanged`, Ruff `All checks passed!`, Pyright `0 errors`, or the difference is recorded as found and not fixed.
- [x] [P0-T2] Run the `Phase 0 baseline` once: the launcher pytest suite with `--cov=quicken_helper --cov-branch --cov-report=term-missing`; create `SCRATCH/issue-30-coverage.py`, run `--save baseline` and `--summary`, and record `FEATURE/evidence/baseline/pytest-coverage-baseline.<timestamp>.md`.
  - Acceptance: exit 0; `Output Summary:` records passed, failed, and skipped counts, totals as covered/total lines and branches with percentages read from `artifacts/python/coverage.json`, the line margin above 64% and the branch margin above 44% in statements and branches, and the per-file row of each of the eight changed production files.
- [x] [P0-T3] Record the `dictConfig` inventory before the change: `git grep -n dictConfig -- quicken_helper` into `FEATURE/evidence/regression-testing/dictconfig-inventory-fail-before.<timestamp>.md` (`ExpectedExitCode: 0`).
  - Acceptance: six match lines, one in each module of the research 1.2 table and none in `quicken_helper/utilities/config_logging.py`; this is the AC1 fail-before state.

### Phase 1 — Logging Configuration API

- [x] [P1-T1] In `quicken_helper/utilities/config_logging.py`, add `LOG_DIR_ENV_VAR`, `LOG_FILE_NAME`, `_configured_log_file`, `default_log_dir`, `resolve_log_dir`, `build_logging_config`, `_ensure_dir`, and `configure_logging` with the signatures of spec `## API / CLI Surface` and the behavior of spec `## Behavior` (the environment value is used after stripping; `_configured_log_file` is set only after `apply_config` returns; `LOGGING` unchanged). Google-style docstrings on every function, decision comments on the resolution and idempotence branches, and one `Any` justification comment. The token `dictConfig` appears in the file only as the `apply_config` default. In the same task create `tests/utilities/test_config_logging.py` with an autouse fixture resetting `_configured_log_file` through `monkeypatch.setattr` and these tests, all using injected recorders and no filesystem access:
  - `test_resolve_log_dir_explicit_argument_wins_over_environment`, `test_resolve_log_dir_uses_environment_value_when_no_argument`, `test_resolve_log_dir_falls_back_to_default_for_missing_or_blank_environment` (parametrized: absent, empty, whitespace), `test_default_log_dir_is_logs_directory_beside_package` (final component `logs`; parent equals the parent of the `quicken_helper` package directory, compared as `Path` objects) (AC6);
  - `test_build_logging_config_sets_file_name_and_leaves_template_unchanged` (AC7);
  - `test_configure_logging_creates_directory_before_applying_config` (one shared call list; filename `str(<dir> / "app.log")`; return value), `test_ensure_dir_calls_mkdir_with_parents_and_exist_ok` (stub through `cast("Path", stub)`) (AC3);
  - `test_configure_logging_is_idempotent` (AC4);
  - `test_configure_logging_propagates_ensure_dir_error_and_retries`, `test_configure_logging_propagates_apply_config_error_and_retries` (AC5);
  - `test_configure_logging_reads_os_environ_when_environ_is_none` (`monkeypatch.setenv`).
  - Acceptance: task check over S1 exits 0 with every named test passing; Black, Ruff, and Pyright clean on both files.
- [x] [P1-T2] In `quicken_helper/utilities/__init__.py`, import `configure_logging` from `.config_logging` and add it to `__all__` (keep `LOGGING`); add `test_logging_names_are_importable` to `tests/utilities/test_config_logging.py`, importing `LOGGING` from `quicken_helper.utilities.config_logging` and `LOGGING` and `configure_logging` from `quicken_helper.utilities` (AC9).
  - Acceptance: task check over S1 exits 0; the new test fails if the export is removed.
- [x] [P1-T3] [phase-gate] Run the Phase 1 gate: Black check, Ruff `--no-fix`, Pyright repository-wide (no architecture or contract stage is defined), and the unit stage over S1 through the launcher; record `FEATURE/evidence/qa-gates/phase-gate.P1.<timestamp>.md` with the union and its rule.
  - Acceptance: every stage exits 0 in one pass; Black prints `would be left unchanged`; no test fails.

### Phase 2 — Entry Point and Import-Time Removal

- [x] [P2-T1] [expect-fail] Create `tests/test_import_side_effects.py` with `test_importing_every_module_configures_no_logging` per spec D5: it patches `logging.config.dictConfig`, `logging.config.fileConfig`, and `logging.basicConfig` with recorders and `logging.FileHandler.__init__` with a function raising `AssertionError`, all through `monkeypatch`; snapshots the root handler list; enumerates `pkgutil.walk_packages(quicken_helper.__path__, "quicken_helper.")`; executes each module in a fresh object from `importlib.util.module_from_spec` (explicit `None` checks on `spec` and `spec.loader`), registered in `sys.modules` under its own name only while its body runs, as `with monkeypatch.context() as m: m.setitem(sys.modules, name, module)` around `spec.loader.exec_module(module)`, so the prior entry (or its absence) is restored when the block exits (`dataclasses` reads `sys.modules[cls.__module__]` while a class body runs, for example in `quicken_helper.controllers.data_session`); attributes each recorder call to the module being executed; and asserts that no module is attributed a call and the root handler list is unchanged, naming the offending modules in the failure message. Run it on the current tree and record `FEATURE/evidence/regression-testing/import-side-effects-fail-before.<timestamp>.md` (`ExpectedExitCode: 1`).
  - Acceptance: the run exits 1 with this single test failing; the failure message names each of the six modules of the research 1.2 table; every enumerated module body runs without an exception, and no `AssertionError` from the `FileHandler` patch and no other error appears (AC2 fail-before).
- [x] [P2-T2] In `quicken_helper/gui_viewers/app.py`, remove `import logging.config`, the `LOGGING` import, and the `dictConfig` call; import `configure_logging` from `quicken_helper.utilities.config_logging`; add `main(*, configure=configure_logging, app_factory=App)` per spec `## API / CLI Surface` with a docstring; the `__main__` guard calls `main()`. In `tests/gui_viewers/test_app.py`, add `test_main_configures_logging_before_constructing_app` using `app_mod`: recorders for `configure` and `app_factory` (returning a stub with `mainloop`) append to one shared list, asserted equal to configure, app construction, one `mainloop` (AC8).
  - Acceptance: task check over S3 exits 0; the new test fails if the call order changes.
- [x] [P2-T3] Remove `import logging.config`, the `LOGGING` import, and the `dictConfig` call from `quicken_helper/controllers/data_session.py` and `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py`, keeping `import logging` and `log = logging.getLogger(__name__)`.
  - Acceptance: task check over S4 exits 0.
- [x] [P2-T4] Remove the same three statements from `quicken_helper/gui_viewers/convert_tab.py`, `quicken_helper/gui_viewers/merge_tab.py`, and `quicken_helper/gui_viewers/probe_tab.py`, with no other edit to any of them.
  - Acceptance: task check over S5 exits 0, including `test_importing_every_module_configures_no_logging` (AC2 pass-after).
- [x] [P2-T5] [phase-gate] Run the Phase 2 gate in the [P1-T3] form with the unit stage over the union of S2 to S5; record `FEATURE/evidence/qa-gates/phase-gate.P2.<timestamp>.md`, listing the [P2-T1] expected failure as resolved by [P2-T4].
  - Acceptance: every stage exits 0 in one pass; no test fails.

### Phase 3 — CI and Documentation

- [x] [P3-T1] In `.github/workflows/ci.yml`, change the `run` of step `Create output directories` to `mkdir -p artifacts/python`; no other line changes (AC10).
  - Acceptance: `git diff BASE -- .github/workflows/ci.yml` shows exactly one removed and one added line, the added line holding `mkdir -p artifacts/python` with no `logs` token.
- [x] [P3-T2] In the repository-root file `./CLAUDE.md`, remove the `Runtime precondition` paragraph under `## Toolchain`; `## Coverage Thresholds` is unchanged (AC11). `docs/developer-tooling.md` is edited by [P3-T3], not here.
  - Acceptance: `git grep -n "Runtime precondition" -- ./CLAUDE.md` exits 1; `git diff BASE -- ./CLAUDE.md` touches no line under `## Coverage Thresholds`.
- [x] [P3-T3] In `docs/developer-tooling.md`, remove the `mkdir -p logs` bullet and add a short paragraph stating that the GUI writes `app.log` to the repository-root `logs/` directory by default, that `QUICKEN_HELPER_LOG_DIR` overrides the directory, and that importing the package no longer configures logging (AC11).
  - Acceptance: `git grep -n "mkdir -p logs" -- docs/developer-tooling.md` exits 1; `git grep -n QUICKEN_HELPER_LOG_DIR -- docs/developer-tooling.md` exits 0.
- [x] [P3-T4] In `docs/README.md`, remove installation step 3 (`mkdir -p logs`) under `## Installation`; under `### Launch the GUI` state the default log location and the `QUICKEN_HELPER_LOG_DIR` override; under `### Use as a Library` state that importing configures no logging, that `WARNING` and above reach stderr through the last-resort handler, and that callers call `configure_logging()` to enable the file log (AC11, D4).
  - Acceptance: `git grep -n "mkdir -p logs" -- docs/README.md` exits 1; `git grep -n QUICKEN_HELPER_LOG_DIR -- docs/README.md` and `git grep -n configure_logging -- docs/README.md` exit 0.
- [x] [P3-T5] [phase-gate] Run the Phase 3 gate in the [P1-T3] form; the unit stage records "no selected tests" (no Python file changed and no test reads the four edited paths); record `FEATURE/evidence/qa-gates/phase-gate.P3.<timestamp>.md`.
  - Acceptance: every static stage exits 0 in one pass.

### Phase 4 — Final QA Loop and Self-Review

- [x] [P4-T1] Run the final static QC and record `FEATURE/evidence/qa-gates/final-qc-python-static.<timestamp>.md`: Black check, Ruff `--no-fix`, Pyright, each with command, exit code, and finding count.
  - Acceptance: Black prints `would be left unchanged`, Ruff `All checks passed!`, Pyright `0 errors`. A failure or rewrite restarts the loop from this task.
- [x] [P4-T2] Run the final pytest gate once: the launcher pytest suite with `--cov=quicken_helper --cov-branch --cov-report=term-missing`; record `FEATURE/evidence/qa-gates/final-qc-pytest.<timestamp>.md` with `Pass type: full`, `Tier: CURRENT`, `Restart reason:`, `Trigger files: none`, `Duration seconds:`, and the counts; run `issue-30-coverage.py --save final`, `--summary`, and `--compare baseline`, and record `FEATURE/evidence/qa-gates/coverage-comparison.<timestamp>.md` citing the greatest `pytest-coverage-baseline.*.md`.
  - Acceptance: exit 0 with zero failures; the comparison prints no FAIL line for R1 to R4 (AC12). A failure restarts the loop from [P4-T1].
- [x] [P4-T3] Verify scope and acceptance with `SCRATCH/issue-30-scope-check.sh` (created by this task) and record `FEATURE/evidence/other/scope-and-ac-check.<timestamp>.md`: `git grep -n dictConfig -- quicken_helper` (AC1); `git diff --name-only BASE` and `git status --porcelain`; `git diff BASE -- pyproject.toml` (no coverage `omit` or `exclude` added); `git diff BASE -U0 -- quicken_helper tests` filtered for added lines holding `# noqa` or `# type: ignore`; logical line counts of every changed Python file.
  - Acceptance: the `dictConfig` search prints exactly one line, in `quicken_helper/utilities/config_logging.py`, the `apply_config` default (AC1); the changed set outside `FEATURE` and `.claude/agent-memory/` (agent bookkeeping, not product scope) is exactly the eight production files, `tests/utilities/test_config_logging.py`, `tests/test_import_side_effects.py`, `tests/gui_viewers/test_app.py`, `.github/workflows/ci.yml`, `CLAUDE.md`, `docs/developer-tooling.md`, and `docs/README.md`, with neither `tests/gui_viewers/test_merge_tab.py` nor `tests/gui_viewers/test_convert_tab.py` listed; the `pyproject.toml` diff is empty; the suppression filter prints nothing; `quicken_helper/gui_viewers/merge_tab.py` is smaller than at BASE and every other count is at most 800.
- [x] [P4-T4] Self-review: walk the policy-audit, code-review, and feature-audit templates staged by the orchestrator under `SCRATCH/templates/` (`.dev/templates/policy_audit/` does not exist in this repository; absent templates are a stop condition) against the diff from `BASE` plus working-tree changes, and write `FEATURE/evidence/qa-gates/self-review.<timestamp>.md` with one PASS, FAIL, or N/A row per checklist item, the AC1 to AC13 status (AC13 pending orchestrator at S9), and confirmation that the `__main__` guard of `app.py` calls `main()` (AC8 review part).
  - Acceptance: no FAIL row; a FAIL is fixed, the loop re-runs from [P4-T1], and the self-review is rewritten.

## Acceptance Criteria Traceability

| AC | Implementing task(s) | Check that fails when the rule is broken |
|---|---|---|
| AC1 | [P1-T1], [P2-T2] to [P2-T4] | [P4-T3] `dictConfig` search (six lines at [P0-T3]) |
| AC2 | [P2-T2] to [P2-T4] | `test_importing_every_module_configures_no_logging` (fail-before [P2-T1]) |
| AC3 | [P1-T1] | `test_configure_logging_creates_directory_before_applying_config`, `test_ensure_dir_calls_mkdir_with_parents_and_exist_ok` |
| AC4 | [P1-T1] | `test_configure_logging_is_idempotent` |
| AC5 | [P1-T1] | the two `..._propagates_..._and_retries` tests |
| AC6 | [P1-T1] | the three `test_resolve_log_dir_*` tests, `test_default_log_dir_is_logs_directory_beside_package` |
| AC7 | [P1-T1] | `test_build_logging_config_sets_file_name_and_leaves_template_unchanged` |
| AC8 | [P2-T2] | `test_main_configures_logging_before_constructing_app`; [P4-T4] guard review |
| AC9 | [P1-T2] | `test_logging_names_are_importable` |
| AC10 | [P3-T1] | [P3-T1] diff check |
| AC11 | [P3-T2] to [P3-T4] | [P3-T2] to [P3-T4] searches; [P4-T4] review |
| AC12 | [P1-T1], [P2-T2] | [P4-T2] R1 to R4; [P4-T3] `pyproject.toml` diff |
| AC13 | Orchestrator-verified at S9 after the pull request is opened | `CI` run on the PR head: `Workflow lint`, `quality-checks7 / Python 3.13 static`, `quality-checks7 / Code Quality & Tests (3.13)`, `CI full run`, `CI Required Gate` |

Spec rules without an AC number: `environ=None` reads `os.environ` (`test_configure_logging_reads_os_environ_when_environ_is_none`); `qdx_probe.main()` is not wired (D2; [P4-T3] changed-file set); the `.gitignore` and `.pre-commit-config.yaml` entries stay ([P4-T3] changed-file set). User-story US1 to US7 map to AC1 to AC13 as the user story states.

## Pre-Mortem

- Review checklists: docstrings, branch decision comments, and the `Any` justification are required in [P1-T1] and [P2-T2]; suppressions are checked in [P4-T3]; [P4-T4] walks the three templates and records the D2 decision for `qdx_probe`.
- Coverage: the line margin is about 11 statements after the deletions and the branch margin a few branches; [P1-T1] adds the `config_logging` tests with the code, [P0-T2] and [P4-T2] read totals from `artifacts/python/coverage.json`, and R3 compares missing lines for the deletion-only modules because their percentages fall arithmetically.
- Mirror parity: not applicable; `CLAUDE.md`, `docs/developer-tooling.md`, `docs/README.md`, and `.github/workflows/ci.yml` are not in `.push-down-manifest.json`, `AGENTS.md` is not edited, and no fact of the execution-environment brief changes.
- File size: `merge_tab.py` only shrinks; `config_logging.py`, `app.py`, `test_app.py`, and the two new test files stay below 500 lines; `test_convert_tab.py` and `test_merge_tab.py` are not edited; [P4-T3] counts lines.
- Test isolation: one `pytest -n auto` run through the launcher per gate, re-run only after a fix; all patches use `monkeypatch`; each fresh module object in [P2-T1] is registered in `sys.modules` under its own name only while its body runs, through `monkeypatch.context()`, which restores the prior entry when the block exits, so later tests in the same worker keep the original module objects; `_configured_log_file` is reset per test; no test creates a file or directory or reconfigures the real root logger.
- CI-only behavior: CI runs pytest on Windows without a pre-created `logs/` after [P3-T1]; the import side-effect test fails on any `FileHandler` construction whether or not `logs/` exists locally; the green `CI` run on the PR head is verified by the orchestrator (AC13).
- Evidence: every artifact is under `FEATURE/evidence/<kind>/` with the four fields; expected failures carry `ExpectedExitCode: 1`; scratch paths are recorded as `SCRATCH`.

## Open Questions / Notes

- The issue text names the CI step `Create runtime log directory`; the step is `Create output directories`, and `ci.yml` sets `defaults.run.shell: bash` (spec D6).
- The full runs of [P0-T2] and [P4-T2] use `--cov=quicken_helper`, the dotted form of the `[tool.coverage.run]` source in `pyproject.toml`.
