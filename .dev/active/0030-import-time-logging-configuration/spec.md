# import-time-logging-configuration — Spec

- **Issue:** #30
- **Parent (optional):** none
- **Owner:** repository owner
- **Last Updated:** 2026-12-02T18-55
- **Status:** Draft
- **Version:** 0.3
- **Work Mode:** full-feature
- **Research:** `.dev/active/0030-import-time-logging-configuration/research/2026-12-02T18-40-import-time-logging-configuration-research.md`

## Overview

Several modules under `quicken_helper/` call `logging.config.dictConfig(LOGGING)` at import time. The research inventory (section 1.2) lists `quicken_helper/controllers/data_session.py`, `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py`, `quicken_helper/gui_viewers/app.py`, `quicken_helper/gui_viewers/convert_tab.py`, `quicken_helper/gui_viewers/merge_tab.py`, and `quicken_helper/gui_viewers/probe_tab.py`. `LOGGING` in `quicken_helper/utilities/config_logging.py` defines a `RotatingFileHandler` for `logs/app.log`, which the handler resolves against the process working directory. The `logs/` directory is ignored by `.gitignore`, so on a fresh clone and in CI the first import fails with `ValueError: Unable to configure handler 'file'`.

Issue #22 worked around the failure by creating `logs/` on the host and adding `logs` to the `Create output directories` step (`mkdir -p artifacts/python logs`) of `.github/workflows/ci.yml`. The issue text calls that step `Create runtime log directory`; the actual step name is `Create output directories`. Importing a module should have no filesystem side effects, and each re-import of an affected module currently reconfigures the root logger and opens `logs/app.log`, including during unit tests.

This feature moves logging configuration to one idempotent function called from the GUI entry point, resolves the log directory independently of the working directory, and removes the CI and documentation workarounds.

## Behavior

- Importing any module under `quicken_helper/` performs no logging configuration, installs no handler, constructs no file handler, and touches no file. Modules keep only `import logging` and `log = logging.getLogger(__name__)`.
- `configure_logging()` in `quicken_helper/utilities/config_logging.py` is the only caller of `dictConfig` in production code. On its first successful call it:
  1. resolves the log directory (see Inputs / Outputs);
  2. creates the directory through the injected `ensure_dir` seam (parents created, existing directory accepted);
  3. builds a deep copy of `LOGGING` with `handlers.file.filename` set to `str(<log dir> / "app.log")`;
  4. applies the copy through the injected `apply_config` seam (default `logging.config.dictConfig`);
  5. records the resolved log file path and returns it.
- The directory is created before `apply_config` runs, because `RotatingFileHandler` opens the file at construction.
- Later calls return the recorded path and call neither seam.
- A failure in either seam (`OSError` from `ensure_dir`, `ValueError` from `apply_config`) propagates unchanged. The recorded path stays unset, so a later call retries the full sequence.
- `LOGGING` is never mutated.
- A new `main()` in `quicken_helper/gui_viewers/app.py` calls the configuration function before it constructs `App`, then runs `mainloop()`. The `if __name__ == "__main__":` guard calls `main()`. The documented launch `python -m quicken_helper.gui_viewers.app` therefore still writes `app.log` at the repository-root `logs/` directory by default.

## Inputs / Outputs

- Inputs:
  - `log_dir: Path | None` keyword argument of `configure_logging`.
  - Environment variable `QUICKEN_HELPER_LOG_DIR`.
- Log directory resolution order (pure function `resolve_log_dir`):
  1. The explicit `log_dir` argument, when given.
  2. `QUICKEN_HELPER_LOG_DIR`, when present and not blank after stripping whitespace.
  3. The package-anchored default `Path(__file__).resolve().parents[2] / "logs"` (`default_log_dir()`), which is the repository-root `logs/` directory for a source checkout.
- Outputs: the rotating log file `<log dir>/app.log`; the console handler is unchanged.
- Config keys and defaults: `LOG_DIR_ENV_VAR = "QUICKEN_HELPER_LOG_DIR"`, `LOG_FILE_NAME = "app.log"`. The handler set, levels, format, rotation size, and backup count of `LOGGING` are unchanged.
- Versioning or backward-compatibility constraints:
  - `LOGGING` remains exported from `quicken_helper/utilities/config_logging.py` and `quicken_helper/utilities/__init__.py`.
  - Library users (`docs/README.md`, "Use as a Library") no longer get handlers installed on import. Records at `WARNING` and above still reach stderr through the standard library last-resort handler; lower levels are dropped unless the caller configures logging.
  - If the package is installed as a wheel, `parents[2]` resolves outside a repository; `QUICKEN_HELPER_LOG_DIR` is the documented override for that case. No distribution entry point exists today.

## API / CLI Surface

New or changed names in `quicken_helper/utilities/config_logging.py`:

- `LOG_DIR_ENV_VAR: Final[str]`
- `LOG_FILE_NAME: Final[str]`
- `LOGGING` (unchanged template)
- `default_log_dir() -> Path`
- `resolve_log_dir(*, log_dir: Path | None = None, environ: Mapping[str, str]) -> Path`
- `build_logging_config(log_file: Path) -> dict[str, Any]` — `Any` is required because `logging.config.dictConfig` is typed `dict[str, Any]`; the code carries a justification comment.
- `_ensure_dir(path: Path) -> None` — the only filesystem call; wraps `path.mkdir(parents=True, exist_ok=True)`.
- `configure_logging(*, log_dir: Path | None = None, environ: Mapping[str, str] | None = None, ensure_dir: Callable[[Path], None] = _ensure_dir, apply_config: Callable[[dict[str, Any]], None] = logging.config.dictConfig) -> Path` — `environ=None` reads `os.environ` at call time.

`quicken_helper/utilities/__init__.py` additionally exports `configure_logging`.

`quicken_helper/gui_viewers/app.py`:

- `main(*, configure: Callable[[], object] = configure_logging, app_factory: Callable[[], App] = App) -> None`.

Example invocations:

- `python -m quicken_helper.gui_viewers.app` writes `<repository root>/logs/app.log`.
- With `QUICKEN_HELPER_LOG_DIR` set to a directory, the same launch writes `app.log` in that directory and creates it when absent.

## Data & State

- State: one module-level variable `_configured_log_file: Path | None` in `config_logging.py`, set only after `apply_config` returns. Tests reset it through `monkeypatch.setattr`.
- Invariants: `LOGGING` is never mutated; the configuration dictionary passed to `apply_config` differs from `LOGGING` only in `handlers.file.filename`.
- Caching or persistence: none beyond the log file.
- Migration or backfill: none. The existing `.gitignore` entry `/logs/` and the `.pre-commit-config.yaml` exclusion of `logs/` stay, because the default location is still the repository-root `logs/` directory.

## Decisions

- D1. Approach A from the research is adopted: the configuration function lives in `quicken_helper/utilities/config_logging.py` with injected seams. A configurator class (Approach B) and a guarded import-time `mkdir` (Approach C) are rejected.
- D2. `quicken_helper/legacy/qdx_probe.py` `main()` is not wired to logging configuration. The module has no `logging` import and emits no log records; configuring a rotating file handler there would add a filesystem side effect with no benefit. This narrows the issue text "any command-line entry point" to the GUI entry point.
- D3. `LOGGING` stays exported from `quicken_helper/utilities/config_logging.py` and `quicken_helper/utilities/__init__.py` for compatibility.
- D4. Library users no longer get handlers installed on import. Callers that want the file log call `configure_logging()`; the documentation states this.
- D5. The import side-effect test uses research Option 4: enumerate modules with `pkgutil.walk_packages`, execute each body in a fresh module object created by `importlib.util.module_from_spec`, registered in `sys.modules` under its own name only for the duration of its execution (`monkeypatch.context()` with `setitem`), after which the prior entry is restored, because `dataclasses` reads `sys.modules[cls.__module__]` while a class body runs; with `logging.config.dictConfig`, `logging.config.fileConfig`, and `logging.basicConfig` replaced by recorders and `logging.FileHandler.__init__` replaced by a function that raises `AssertionError`. Because the only dependency on `logs/` is file-handler construction, proving that no module body constructs a file handler or configures logging proves that import succeeds whether or not `logs/` exists, without a subprocess or a temporary directory.
- D6. Research correction: `.github/workflows/ci.yml` sets `defaults.run.shell: bash` (lines 25-27), so the `Create output directories` step runs `mkdir -p` in bash on the Windows runner, not in PowerShell as research section 7 states. The change only removes the `logs` argument; `artifacts/python` is still created.

## Constraints & Risks

- The GUI must still write `app.log` in the repository-root `logs/` directory, or in the configured location, when launched as documented.
- No test may create a temporary file or directory, touch the real filesystem, or leave the real root logger reconfigured. All patches use `monkeypatch`.
- No production file may be excluded from coverage measurement.
- Coverage margin: removing the import-time statements lowers covered lines. The research measured a margin of about 11 statements above the 64% line floor after the deletions, and branch coverage within a few covered branches of the 44% floor. New code must be covered in the same task that adds it, and totals are recomputed from `artifacts/python/coverage.json` at Phase 0 and in final QA.
- Test isolation under `pytest -n auto`: a fresh module object from the import side-effect test occupies its `sys.modules` entry only while its body executes, and the prior entry is restored afterwards, so later tests keep the original module objects.
- No existing test asserts on log output, so `caplog` is not required; tests that later need log output configure their own handlers or use `caplog`.

## Implementation Strategy

- Production changes (Python):
  - `quicken_helper/utilities/config_logging.py` — add the API listed above.
  - `quicken_helper/utilities/__init__.py` — export `configure_logging`.
  - `quicken_helper/gui_viewers/app.py` — remove `import logging.config`, the `LOGGING` import, and the `dictConfig` call; add `main()`; the guard calls `main()`.
  - `quicken_helper/controllers/data_session.py`, `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py`, `quicken_helper/gui_viewers/convert_tab.py`, `quicken_helper/gui_viewers/merge_tab.py`, `quicken_helper/gui_viewers/probe_tab.py` — remove `import logging.config`, the `LOGGING` import, and the `dictConfig` call. `quicken_helper/gui_viewers/merge_tab.py` exceeds 800 lines; the change only removes lines and makes no other edit to that file.
- Tests:
  - `tests/utilities/test_config_logging.py` (new).
  - `tests/test_import_side_effects.py` (new; cross-package check with no single production counterpart).
  - `tests/gui_viewers/test_app.py` — add `main()` tests using the existing `app_mod` fixture.
- Non-production changes:
  - `.github/workflows/ci.yml` — `Create output directories` step changes from `mkdir -p artifacts/python logs` to `mkdir -p artifacts/python`. No action reference changes.
  - `CLAUDE.md` — remove the `Runtime precondition` paragraph under `## Toolchain`. `## Coverage Thresholds` is not touched.
  - `docs/developer-tooling.md` — remove the `mkdir -p logs` bullet; document the default log location and `QUICKEN_HELPER_LOG_DIR`.
  - `docs/README.md` — remove the `mkdir -p logs` installation step; document the log location near the launch command and the library-user behavior (D4).
- Dependency changes: none.
- Logging changes: configuration location only; handlers, levels, and format are unchanged.
- Rollout: single pull request into `main`; no feature flag.

## Out of Scope

- Changing the log format, levels, handlers, rotation settings, or `urllib3` logger level.
- Adding any dependency, including `platformdirs`.
- Adding a Linux CI test leg.
- Changing the coverage thresholds in `CLAUDE.md`.
- Wiring `quicken_helper/legacy/qdx_probe.py` to logging configuration (D2).
- Refactoring or splitting `quicken_helper/gui_viewers/merge_tab.py`.

## Acceptance Criteria

- [x] AC1. No module under `quicken_helper/` calls `dictConfig` outside `configure_logging`. Verification: a repository search for `dictConfig` under `quicken_helper/`, recorded under `evidence/other/`, returns matches only inside `quicken_helper/utilities/config_logging.py`, and each match is the default value of the `apply_config` parameter of `configure_logging` or a call inside its body; no module-level statement in any other file calls `dictConfig`.
- [x] AC2. Importing every module under `quicken_helper/` performs no logging configuration, installs no root handler, and constructs no file handler. Verification: `tests/test_import_side_effects.py` executes every module found by `pkgutil.walk_packages` in a fresh module object, registered in `sys.modules` under its own name only for the duration of its execution with the prior entry restored afterwards, with `dictConfig`, `fileConfig`, and `basicConfig` replaced by recorders and `logging.FileHandler.__init__` replaced by a raising function; it asserts that every recorder is empty and the root handler list is unchanged. A fail-before run on the unmodified tree is recorded under `evidence/regression-testing/`.
- [x] AC3. `configure_logging` creates the log directory through the `ensure_dir` seam before it applies the configuration. Verification: a unit test in `tests/utilities/test_config_logging.py` with recording fakes for `ensure_dir` and `apply_config` asserts, through one shared call list, that `ensure_dir(<log dir>)` is recorded before `apply_config`, that the dictionary passed to `apply_config` has `handlers.file.filename` equal to `str(<log dir> / "app.log")`, and that the return value is `<log dir> / "app.log"`. A separate test calls `_ensure_dir` with a stub whose `mkdir` records `parents=True` and `exist_ok=True`. No test creates a file or directory.
- [x] AC4. `configure_logging` is idempotent. Verification: a unit test calls it twice with recording fakes and asserts that the second call returns the same path and records no further `ensure_dir` or `apply_config` call.
- [x] AC5. A failure in either seam propagates and leaves the function retryable. Verification: unit tests assert that an `OSError` raised by `ensure_dir` propagates and `apply_config` is not called; that a `ValueError` raised by `apply_config` propagates; and that in each case a later call with succeeding fakes runs `ensure_dir` and `apply_config` again.
- [x] AC6. The log directory resolves in the order explicit argument, then `QUICKEN_HELPER_LOG_DIR`, then the package-anchored default. Verification: unit tests of `resolve_log_dir` with an injected `environ` mapping assert that the explicit argument wins over a set environment value; that a non-blank environment value is used when no argument is given; that a missing or blank value falls back to `default_log_dir()`; and that `default_log_dir()` has the final component `logs` and a parent directory that contains the `quicken_helper` package directory (assertions on `Path` parts, not host path strings).
- [x] AC7. `build_logging_config` does not mutate `LOGGING`. Verification: a unit test asserts that `LOGGING` equals a deep copy taken before the call, and that the returned dictionary equals the template except for `handlers.file.filename`.
- [x] AC8. `main()` in `quicken_helper/gui_viewers/app.py` configures logging before it constructs the application. Verification: a test in `tests/gui_viewers/test_app.py` calls `main(configure=<recorder>, app_factory=<recorder returning a stub with mainloop>)` and asserts, through one shared call list, the order configure, then app construction, then one `mainloop` call. Code review confirms that the `__main__` guard calls `main()`.
- [x] AC9. `LOGGING` remains importable from `quicken_helper.utilities.config_logging` and `quicken_helper.utilities`, and `configure_logging` is importable from `quicken_helper.utilities`. Verification: a unit test imports each name.
- [x] AC10. The CI workflow no longer creates `logs`. Verification: the `Create output directories` step of `.github/workflows/ci.yml` reads `mkdir -p artifacts/python`, confirmed by diff review.
- [x] AC11. The `logs/` precondition is removed from the documentation and the log location is documented. Verification: diff review confirms that the `Runtime precondition` paragraph is removed from `CLAUDE.md`, that the `mkdir -p logs` instructions are removed from `docs/developer-tooling.md` and `docs/README.md`, and that `docs/developer-tooling.md` and `docs/README.md` state the default log location, the `QUICKEN_HELPER_LOG_DIR` override, and that importing the package no longer configures logging.
- [x] AC12. Coverage totals stay at or above the `CLAUDE.md` thresholds and new lines are covered. Verification: the final QA coverage run (`--cov --cov-branch`) records `artifacts/python/coverage.json` totals of line coverage >= 64% and branch coverage >= 44% under `evidence/qa-gates/`, and the per-file report shows every added executable line in `quicken_helper/utilities/config_logging.py` and in `main()` of `quicken_helper/gui_viewers/app.py` as covered. No coverage `omit` or `exclude` entry is added for a production path.
- [ ] AC13. The `CI` workflow is green on the branch head. Verification: the `CI` run for the pull request head SHA reports success for `Workflow lint`, `quality-checks7 / Python 3.13 static`, `quality-checks7 / Code Quality & Tests (3.13)`, `CI full run`, and `CI Required Gate`. This criterion is CI-dependent and is checked off at S9 after the CI green gate.

## Definition of Done

- [ ] Acceptance criteria documented and mapped to tests or review steps
- [ ] Behavior matches acceptance criteria on the Windows CI runner and the local Windows host
- [ ] Tests added (unit) as listed in Implementation Strategy
- [ ] Edge cases and error handling covered by tests (blank environment value, seam failures, repeated calls)
- [ ] Docs updated (`CLAUDE.md`, `docs/developer-tooling.md`, `docs/README.md`)
- [ ] Logging configuration location changed as specified; handlers unchanged
- [ ] Toolchain pass completed (format, lint, type check, test)

## Seeded Test Conditions (from potential)

- [ ] Import of each affected module without a `logs/` directory (covered by AC2 under D5).
- [ ] Entry-point configuration with the directory present and absent (covered by AC3; the seam accepts an existing directory through `exist_ok=True`).
- [ ] Idempotence of calling the configuration function twice (covered by AC4).
