# `import-time-logging-configuration` — User Story

- Issue: #30
- Owner: repository owner
- Status: Draft
- Last Updated: 2026-12-02T18-55
- Spec: `.dev/active/0030-import-time-logging-configuration/spec.md`

## Story Statement

- As a developer working from a fresh clone, I want to import and test `quicken_helper` modules without creating a `logs/` directory first, so that the test suite and CI run without a manual precondition.
- As a user of the GUI, I want the application to keep writing `app.log` to a predictable location regardless of the working directory, so that I can find the log when I report a problem.
- As a caller that uses the package as a library, I want importing a module to leave my logging configuration unchanged, so that my application controls its own handlers.

## Problem / Why

Several modules under `quicken_helper/` call `logging.config.dictConfig(LOGGING)` at import time. `LOGGING` in `quicken_helper/utilities/config_logging.py` defines a rotating file handler for `logs/app.log`, resolved against the working directory. The `logs/` directory is ignored by `.gitignore`, so on a fresh clone and in CI the first import fails with `ValueError: Unable to configure handler 'file'`.

Issue #22 worked around the failure by creating `logs/` on the host and adding `logs` to the `Create output directories` step of `.github/workflows/ci.yml`. Importing a module should have no filesystem side effects, and each re-import of an affected module currently reconfigures the root logger and opens `logs/app.log`, including during unit tests.

## Personas & Scenarios

- Persona: Repository developer
  - Maintains `quicken_helper` and runs the toolchain locally and through agent sessions.
  - Cares about reproducible test runs and a CI workflow without host-specific setup.
  - Constraint: unit tests may not create temporary files or touch the real filesystem.
  - Frustration: on a fresh clone or worktree, the test run reports errors (88 in the first `Phase 0 baseline` run of issue #22) until `logs/` is created by hand.
- Persona: GUI user
  - Launches the application with `python -m quicken_helper.gui_viewers.app` to convert and reconcile QIF and Excel data.
  - Cares that diagnostic logs are written and can be located.
  - Constraint: may launch from a directory other than the repository root.
- Persona: Library caller
  - Imports `quicken_helper.data_model.qif_parsers_emitters.qif_file_parser_emitter` from a script, as `docs/README.md` "Use as a Library" describes.
  - Cares that importing the package does not replace its own logging handlers or create files.

- Scenario: Fresh clone test run
  - The developer clones the repository into a new worktree and runs `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest` without creating `logs/`.
  - Every module imports without configuring logging or opening a file, and the suite runs with no errors caused by the missing directory.
  - The developer no longer needs the `Runtime precondition` paragraph in `CLAUDE.md`.
- Scenario: GUI launch from another directory
  - The user launches `python -m quicken_helper.gui_viewers.app` with the working directory set outside the repository root.
  - `main()` calls `configure_logging()` before constructing the window; the function creates the repository-root `logs/` directory when absent and writes `app.log` there.
  - When `QUICKEN_HELPER_LOG_DIR` is set, the log is written in that directory instead.
- Scenario: Library import
  - The caller imports the parser module in a script that has its own logging configuration.
  - The import leaves the caller's root handlers unchanged and creates no file. Records at `WARNING` and above still reach stderr when the caller has configured nothing; the caller calls `configure_logging()` to opt in to the application log file.

## Acceptance Criteria

- [x] US1. A developer can run the unit test suite from a fresh clone with no `logs/` directory, because no module under `quicken_helper/` configures logging, installs a root handler, or constructs a file handler at import. Verification: `tests/test_import_side_effects.py` (spec AC2) passes, and the repository search of spec AC1 returns `dictConfig` only inside `configure_logging`.
- [x] US2. Launching the GUI writes `app.log` in the resolved log directory, created when absent: the explicit argument, then `QUICKEN_HELPER_LOG_DIR`, then the repository-root `logs/` directory. Verification: unit tests of spec AC3 and AC6 with injected seams and an injected environment mapping; no test creates a file or directory.
- [x] US3. Logging is configured once per process, and a failed configuration attempt can be retried. Verification: unit tests of spec AC4 and AC5.
- [x] US4. The GUI entry point configures logging before the application window is constructed. Verification: the `main()` ordering test of spec AC8.
- [x] US5. Existing imports of `LOGGING` keep working. Verification: the import test of spec AC9.
- [x] US6. The CI workflow and the developer documentation no longer require or create `logs/`, and the documentation states where the log is written and how to override it. Verification: diff review of spec AC10 and AC11.
- [ ] US7. The change keeps repository coverage at or above line coverage >= 64% and branch coverage >= 44%, with every added executable line covered, and the `CI` workflow is green on the branch head. Verification: spec AC12 and AC13; US7 is CI-dependent and is checked off at S9 after the CI green gate.

## Non-Goals

- Changing the log format, levels, handlers, rotation settings, or the `urllib3` logger level.
- Adding any dependency, including `platformdirs`.
- Adding a Linux CI test leg.
- Changing the coverage thresholds in `CLAUDE.md`.
- Configuring logging in `quicken_helper/legacy/qdx_probe.py` `main()`, which emits no log records.
- Refactoring or splitting `quicken_helper/gui_viewers/merge_tab.py`.
