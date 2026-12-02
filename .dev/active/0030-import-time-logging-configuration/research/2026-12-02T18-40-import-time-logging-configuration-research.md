# Research: Import-Time Logging Configuration (Issue #30)

- Issue: #30
- Branch: `feature/import-time-logging-configuration-30`
- Feature folder: `.dev/active/0030-import-time-logging-configuration/`
- Research timestamp: 2026-12-02T18-40
- Inputs read: `.dev/active/0030-import-time-logging-configuration/issue.md`, `.dev/active/0030-import-time-logging-configuration/spec.md`, `.dev/potential/promoted/2026-12-02-import-time-logging-configuration.md`, `CLAUDE.md`, `.claude/rules/general-code-change.md`, `.claude/rules/general-unit-test.md`, `.claude/rules/python.md`, `.claude/skills/execution-environment/SKILL.md`.

## 1. Current State Analysis

### 1.1 Logging configuration source

`quicken_helper/utilities/config_logging.py` holds one module-level statement, the dictionary `LOGGING` (line 2). It defines a `console` `StreamHandler` at `INFO` and a `file` `logging.handlers.RotatingFileHandler` at `DEBUG` with `"filename": "logs/app.log"` (line 23), `maxBytes` 5,000,000, `backupCount` 5, and `encoding` utf-8. The root logger (`""`) is set to `DEBUG` with both handlers; `urllib3` is set to `WARNING`. `disable_existing_loggers` is `False`.

`quicken_helper/utilities/__init__.py` re-exports it: `from .config_logging import LOGGING` (line 1) and `"LOGGING"` in `__all__` (line 21).

The relative path `logs/app.log` is resolved by `RotatingFileHandler` against the process working directory when `dictConfig` constructs the handler. When `logs/` is absent, `dictConfig` raises `ValueError: Unable to configure handler 'file'`.

### 1.2 Inventory of import-time logging side effects (research question 1)

Search scope: every `*.py` file in the repository that ripgrep visits (tracked and untracked files not ignored by `.gitignore`, which excludes `.venv/`), including `tests/`. Patterns: `dictConfig|config_logging|LOGGING\b|logging\.basicConfig|addHandler|fileConfig`, then `mkdir|makedirs|FileHandler|basicConfig|logging\.handlers` under `quicken_helper/`, then `logging|caplog|getLogger|LOGGING|logs` (case-insensitive) under `tests/`.

| File | `import logging.config` | `from quicken_helper.utilities import LOGGING` | `logging.config.dictConfig(LOGGING)` | `log = logging.getLogger(__name__)` |
|---|---|---|---|---|
| `quicken_helper/controllers/data_session.py` | line 5 | line 19 | line 21 | line 22 |
| `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py` | line 4 | line 21 | line 41 | line 43 |
| `quicken_helper/gui_viewers/app.py` | line 5 | line 17 | line 22 | line 23 |
| `quicken_helper/gui_viewers/convert_tab.py` | line 5 | line 19 | line 21 | line 22 |
| `quicken_helper/gui_viewers/merge_tab.py` | line 5 | line 39 | line 41 | line 42 |
| `quicken_helper/gui_viewers/probe_tab.py` | line 5 | line 17 | line 19 | line 20 |

Other findings:

- No `logging.basicConfig`, `fileConfig`, `addHandler`, or direct `FileHandler` construction exists anywhere in `quicken_helper/` or `tests/`.
- Modules that only call `logging.getLogger(__name__)` at import and need no change: `quicken_helper/controllers/io_service.py` (line 23), `quicken_helper/controllers/match_excel.py` (line 40), `quicken_helper/controllers/match_session.py` (line 50).
- `quicken_helper/legacy/` has no logging usage. The two `mkdir` calls in production (`quicken_helper/legacy/qdx_probe.py` line 59 in `ensure_dir`, `quicken_helper/legacy/qif_writer.py` line 178) run inside functions, not at import.
- `tests/` contains no `conftest.py`, no `caplog` use, no `logging` import, and no reference to `LOGGING` or `logs/`. No scripts outside `quicken_helper/` import the logging configuration.
- A grep for module-level registries (`register`, `_REGISTRY`) in `quicken_helper/` returned no matches; the remaining `.append`/`setattr` hits are inside functions.

Consequence observed in the current tests: `tests/gui_viewers/test_app.py` (fixture `app_mod`, lines 236-247), `tests/gui_viewers/test_convert_tab.py` (lines 298-302), `tests/gui_viewers/test_merge_tab.py` (lines 833-839, 872-879, 906-907), and `tests/data_model/qif_parsers_emitters/test_emitter_integration_min.py` (lines 23-24) pop modules from `sys.modules` and re-import them. Each re-import of an affected module runs `dictConfig` again, which replaces the root handlers and opens `logs/app.log` relative to the test process working directory. The current suite therefore writes to a real file during unit tests; the change removes that write.

### 1.3 Entry points (research question 2)

- `quicken_helper/gui_viewers/app.py` lines 144-146: `if __name__ == "__main__": app = App(); app.mainloop()`. This is the documented launch (`docs/README.md` line 81: `python -m quicken_helper.gui_viewers.app`; `docs/developer-tooling.md` line 125 uses the same module under viztracer).
- `quicken_helper/legacy/qdx_probe.py` `main()` (line 342) and `if __name__ == "__main__"` (line 370). It reports through `print` and emits no log records (no `logging` import in the file).
- No `quicken_helper/__main__.py` exists, and `pyproject.toml` declares no `[project.scripts]` or `[tool.poetry.scripts]` console scripts (a search for `scripts` in `pyproject.toml` returned no match).

The single configuration call belongs in a new `main()` function in `quicken_helper/gui_viewers/app.py`, called from its `__main__` guard. `qdx_probe.main()` is not wired: it logs nothing, so configuring a rotating file handler there would add a filesystem side effect with no benefit. The plan records this as an explicit decision against the issue text "any command-line entry point".

### 1.4 Coverage records of the lines that change

From `artifacts/python/lcov.info` (the run whose `artifacts/python/coverage.json` totals are `covered_lines` 2805, `num_statements` 4355, `covered_branches` 599, `num_branches` 1348, matching `.dev/active/0028-convert-tab-empty-input-path-guard/evidence/qa-gates/pytest-coverage-final.2026-12-02T16-58.md`):

- All 18 statements that the change removes (the three columns `import logging.config`, `from quicken_helper.utilities import LOGGING`, and `dictConfig` in the table above) are covered (`DA:<line>,1`) in all six files.
- `quicken_helper/gui_viewers/app.py`: line 144 covered, lines 145 and 146 uncovered; `BRDA:144` records the jump to 145 as not taken and the module exit as taken (1 of 2 branches covered).
- `quicken_helper/utilities/config_logging.py`: 1 statement, covered. `quicken_helper/utilities/__init__.py`: 4 statements, covered.

## 2. Candidate Approaches

### 2.1 Configuration function placement

Approach A (selected): keep `LOGGING` as the template in `quicken_helper/utilities/config_logging.py` and add pure helpers plus one `configure_logging(...)` function in the same module, called only from `quicken_helper/gui_viewers/app.py` `main()`.

- Advantages: one module owns the logging policy; existing export `LOGGING` stays importable for compatibility; no new package; small diff in six modules (delete three lines each).
- Limitations: module-level idempotence flag is global state that tests must reset with `monkeypatch`.
- Alignment: matches the seam pattern of `ensure_dir` in `quicken_helper/legacy/qdx_probe.py` (thin patchable boundary function) and the `python.md` rule "accept optional callables with sensible defaults".

Approach B (rejected): a `LoggingConfigurator` class instance held by the application and passed into `App`. It avoids module-level state but adds a class, a constructor parameter on `App`, and wiring through tests for no behavioral gain; the `general-code-change` simplicity priority favors Approach A.

Approach C (rejected): keep import-time configuration but guard it with `os.makedirs("logs", exist_ok=True)`. This preserves the side effect the issue asks to remove and still depends on the working directory.

### 2.2 Log directory resolution (research question 3)

Options assessed:

| Option | Working-directory independent | Preserves `logs/app.log` for the documented launch | Dependency impact |
|---|---|---|---|
| `Path.cwd() / "logs"` | No | Yes (when launched from the repository root) | none |
| `platformdirs.user_log_dir("quicken_helper")` | Yes | No (moves to the user profile) | `platformdirs` is not a declared runtime dependency in `pyproject.toml`; adding one needs owner approval |
| `%LOCALAPPDATA%` read directly | Yes | No | none, but Windows-only and changes the location |
| Package-anchored default `Path(__file__).resolve().parents[2] / "logs"` plus environment override | Yes | Yes (resolves to `<repository root>/logs` for a source checkout) | none |

Selected resolution order, implemented as a pure function:

1. An explicit `log_dir` argument, when given.
2. The environment variable `QUICKEN_HELPER_LOG_DIR`, when present and not blank after stripping.
3. The default `Path(__file__).resolve().parents[2] / "logs"`. For `quicken_helper/utilities/config_logging.py`, `parents[0]` is `utilities`, `parents[1]` is `quicken_helper`, and `parents[2]` is the repository root, so the GUI keeps writing `logs/app.log` at the repository root regardless of the working directory. This satisfies the constraint "The GUI must still write `logs/app.log` (or the configured location)".

Stated limitation: if the package is ever installed as a wheel, `parents[2]` is the `site-packages` parent directory. The repository defines no distribution entry point today, so the environment variable is the documented override for that case. The planner records this in the docs change.

### 2.3 Idempotence

`configure_logging` stores the resolved log file path in a module-level `_configured_log_file: Path | None`. A second call returns the stored path and calls neither the directory seam nor `dictConfig`. The flag is set only after `dictConfig` returns, so a failed first call (for example an `OSError` from directory creation) leaves the function retryable. A `force: bool = False` keyword is not needed by any caller and is omitted (simplicity first).

### 2.4 Rejected alternatives summary

- Approach B (configurator class) and Approach C (guarded import-time `mkdir`) as above.
- Working-directory default, `platformdirs`, and direct `%LOCALAPPDATA%` resolution as tabulated.

## 3. Behavior Semantics

- Importing any module under `quicken_helper/` performs no logging configuration, installs no handler, and touches no file.
- `configure_logging()` on first call: resolves the directory (2.2), creates it through the injected seam (parents, `exist_ok=True`), builds a deep copy of `LOGGING` with `handlers.file.filename` set to `str(<dir> / "app.log")`, applies it with the injected `dictConfig`, records the path, and returns it.
- Ordering: the directory is created before `dictConfig`, because `RotatingFileHandler` opens the file at construction.
- Second and later calls: return the recorded path with no side effect.
- Failure: an `OSError` from the directory seam or a `ValueError` from `dictConfig` propagates unchanged (fail fast); the flag stays unset.
- `LOGGING` itself is never mutated (deep copy), so repeated builds are independent.
- `app.main()` calls `configure_logging()` before constructing `App`, so log records emitted during construction reach the file.
- Behavior change for library users (`docs/README.md` "Use as a Library"): importing `qif_file_parser_emitter` no longer installs handlers. Records at `WARNING` and above still reach stderr through the standard library `lastResort` handler; lower levels are dropped unless the caller configures logging. The docs change states this.

## 4. Requirements Mapping

### 4.1 Proposed API in `quicken_helper/utilities/config_logging.py`

- `LOG_DIR_ENV_VAR: Final[str] = "QUICKEN_HELPER_LOG_DIR"`
- `LOG_FILE_NAME: Final[str] = "app.log"`
- `LOGGING` (unchanged template, kept exported).
- `default_log_dir() -> Path` — package-anchored default.
- `resolve_log_dir(*, log_dir: Path | None = None, environ: Mapping[str, str]) -> Path` — pure, three branches.
- `build_logging_config(log_file: Path) -> dict[str, Any]` — pure deep copy with the file name replaced. `Any` is required because `logging.config.dictConfig` is typed `dict[str, Any]` in typeshed; the plan carries the required comment.
- `_ensure_dir(path: Path) -> None` — thin boundary wrapper around `path.mkdir(parents=True, exist_ok=True)`, the only filesystem call.
- `configure_logging(*, log_dir: Path | None = None, environ: Mapping[str, str] | None = None, ensure_dir: Callable[[Path], None] = _ensure_dir, apply_config: Callable[[dict[str, Any]], None] = logging.config.dictConfig) -> Path` — `environ=None` reads `os.environ` at call time.
- `quicken_helper/utilities/__init__.py` additionally exports `configure_logging`.

### 4.2 Proposed `main()` in `quicken_helper/gui_viewers/app.py`

`def main(*, configure: Callable[[], object] = configure_logging, app_factory: Callable[[], App] = App) -> None` calls `configure()`, then `app_factory().mainloop()`. The guard becomes `if __name__ == "__main__": main()`. `import logging.config`, `from quicken_helper.utilities import LOGGING`, and `logging.config.dictConfig(LOGGING)` are removed; `import logging` and `log = logging.getLogger(__name__)` stay.

### 4.3 Required file changes

Production (Python, 7 files; exceeds the direct-mode batch budget of three, so the plan needs the `large` route or splits the work across sessions):

- `quicken_helper/utilities/config_logging.py` — new functions (4.1).
- `quicken_helper/utilities/__init__.py` — export `configure_logging`.
- `quicken_helper/gui_viewers/app.py` — remove import-time configuration; add `main()`.
- `quicken_helper/controllers/data_session.py`, `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py`, `quicken_helper/gui_viewers/convert_tab.py`, `quicken_helper/gui_viewers/merge_tab.py`, `quicken_helper/gui_viewers/probe_tab.py` — delete the three lines each.

Tests (new):

- `tests/utilities/test_config_logging.py`
- `tests/test_import_side_effects.py` (cross-package check; the package root has no single production counterpart)
- `tests/gui_viewers/test_app.py` — add `main()` tests using the existing `app_mod` fixture.

Non-production (research question 7):

- `.github/workflows/ci.yml` step `Create output directories` (lines 133-134): change `mkdir -p artifacts/python logs` to `mkdir -p artifacts/python`. The issue text names this step `Create runtime log directory`; the actual step name is `Create output directories`, and it also creates `artifacts/python`, which stays. No action reference changes, so the `Workflow lint` SHA-pin check is unaffected.
- `CLAUDE.md` line 57: remove the `Runtime precondition` paragraph. `CLAUDE.md` is not listed in `.push-down-manifest.json` (verified by search), so it is hand-edited. The `## Coverage Thresholds` lines are not touched.
- `docs/developer-tooling.md` line 10: remove the `mkdir -p logs` bullet; state the default log location and `QUICKEN_HELPER_LOG_DIR`.
- `docs/README.md` lines 69-71 (installation step 3, `mkdir -p logs`): remove; add the log location note near the launch command (line 81). This file is not named in the issue but carries the same precondition.
- `.devcontainer/devcontainer.json` and `.github/workflows/devcontainer-ci.yml`: no change. Neither mentions `logs` (verified by search); `postCreateCommand` is `poetry install --with dev,lint`.
- `.gitignore` line 2 (`/logs/`) and `.pre-commit-config.yaml` line 9 (`exclude: ^(logs/|docs/)`): keep, because the default location still writes `logs/` at the repository root.

### 4.4 Acceptance criteria mapping

| Acceptance criterion | Design element | Verification |
|---|---|---|
| No module calls `dictConfig` at import | Deletions in six modules; only `configure_logging` calls `apply_config` | Grep evidence for `dictConfig` under `quicken_helper/` returns only `config_logging.py`; import side-effect test (5.2) |
| Importing every module without `logs/` succeeds | No handler construction at import | `tests/test_import_side_effects.py` (5.2) |
| Entry-point configuration creates the directory | `ensure_dir` seam called before `apply_config` | `tests/utilities/test_config_logging.py` with recording fakes |
| CI step and docs precondition removed, CI green | 4.3 non-production changes | Green `CI` run on the branch head |

## Numeric Derivation Evidence

### Claim: six modules call `logging.config.dictConfig(LOGGING)` at import time

- Complete Family: every call to `logging.config.dictConfig` in Python source of the repository, and every module that imports the `LOGGING` template for that purpose.
- Exhaustive Search Scope: all `*.py` files ripgrep visits from the repository root (tracked and untracked, excluding `.gitignore` paths such as `.venv/`), including `tests/` and `quicken_helper/legacy/`.
- Inclusion Rules: a file counts when it contains a `dictConfig` call outside a function or class body.
- Exclusion Rules: `quicken_helper/utilities/config_logging.py` (defines `LOGGING`, no call) and `quicken_helper/utilities/__init__.py` (re-export only).
- Primary Search Strategy or Query Expression: Grep `dictConfig|config_logging|LOGGING\b|logging\.basicConfig|addHandler|fileConfig` with glob `*.py` over the repository root, filtered to `dictConfig` call lines.
- Primary Member Set: `quicken_helper/controllers/data_session.py:21`, `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py:41`, `quicken_helper/gui_viewers/app.py:22`, `quicken_helper/gui_viewers/convert_tab.py:21`, `quicken_helper/gui_viewers/merge_tab.py:41`, `quicken_helper/gui_viewers/probe_tab.py:19`.
- Primary Count: 6.
- Cross-check Search Strategy or Query Expression: Grep `^(log|logger|_log)\s*=|^import logging|^logging\.` over `quicken_helper/`, selecting files that contain the module-level statement `import logging.config`, then reading each file's module-level statements.
- Cross-check Member Set: `quicken_helper/controllers/data_session.py` (line 5), `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py` (line 4), `quicken_helper/gui_viewers/app.py` (line 5), `quicken_helper/gui_viewers/convert_tab.py` (line 5), `quicken_helper/gui_viewers/merge_tab.py` (line 5), `quicken_helper/gui_viewers/probe_tab.py` (line 5).
- Cross-check Count: 6.
- Member-set Comparison: the normalized file sets are identical (the same six paths); no file appears in one set only.

### Claim: 18 covered statements are removed

- Complete Family: module-level statements deleted by the change in the six files: `import logging.config`, `from quicken_helper.utilities import LOGGING`, `logging.config.dictConfig(LOGGING)`.
- Exhaustive Search Scope: the six files above, and their `SF:` records in `artifacts/python/lcov.info`.
- Inclusion Rules: statement lines listed in the table of 1.2, columns 2-4.
- Exclusion Rules: `import logging` and `log = logging.getLogger(__name__)`, which stay.
- Primary Search Strategy or Query Expression: the per-file Grep results of 1.2 (line numbers from the source files).
- Primary Member Set: data_session 5, 19, 21; qif_file_parser_emitter 4, 21, 41; app 5, 17, 22; convert_tab 5, 19, 21; merge_tab 5, 39, 41; probe_tab 5, 17, 19.
- Primary Count: 18.
- Cross-check Search Strategy or Query Expression: reading the `DA:` records of each file's `SF:` block in `artifacts/python/lcov.info` (offsets 101, 2685, 3153, 3298, 3976, 4683).
- Cross-check Member Set: `DA:5,1 DA:19,1 DA:21,1`; `DA:4,1 DA:21,1 DA:41,1`; `DA:5,1 DA:17,1 DA:22,1`; `DA:5,1 DA:19,1 DA:21,1`; `DA:5,1 DA:39,1 DA:41,1`; `DA:5,1 DA:17,1 DA:19,1`.
- Cross-check Count: 18, all with hit count 1.
- Member-set Comparison: identical line sets per file; every member is covered.

## 5. Testing Implications

### 5.1 `tests/utilities/test_config_logging.py`

All tests inject fakes; none touches the filesystem or the real root logger. An autouse fixture resets `_configured_log_file` with `monkeypatch.setattr` (restored automatically).

- `resolve_log_dir`: explicit argument wins over the environment; environment value used when no argument; blank environment value falls back to the default; default equals `default_log_dir()`, whose last component is `logs` and whose parent contains the `quicken_helper` package directory (assert on `Path` parts, not on the host path).
- `build_logging_config`: the file handler `filename` equals `str(log_file)`; `LOGGING` is unchanged after the call (deep copy); other keys equal the template.
- `configure_logging` with a recording `ensure_dir` and recording `apply_config`: directory absent case records one `ensure_dir(<dir>)` call before one `apply_config` call (order asserted through a shared call list); returns `<dir>/app.log`.
- Directory present case: the seam is the same call with `exist_ok=True` semantics; the test asserts the seam is called once and configuration proceeds. A separate test calls the real `_ensure_dir` with a `Path` subclass or a stub object whose `mkdir` records `parents=True, exist_ok=True` (no real directory).
- Idempotence: second call returns the same path and records no further seam or `apply_config` call.
- Failure: `ensure_dir` raising `OSError` propagates, `apply_config` is not called, and a later call retries (flag unset).
- `apply_config` raising `ValueError` propagates and leaves the flag unset.

`caplog` is not needed: no existing test asserts on log output (1.2), and the new tests assert on the configuration dictionary passed to the fake.

### 5.2 Import side-effect test (research question 5)

Options assessed:

- Option 1, pop and re-import through `sys.modules` with `dictConfig` patched: executes module bodies, but replacing modules in `sys.modules` inside an xdist worker leaves other tests in the same worker holding classes from a different module object (`isinstance` and enum identity failures), and the existing GUI tests already install stub modules under the same names. Rejected.
- Option 2, AST scan for module-level calls: deterministic and fast, but it does not execute imports, so it cannot show that importing succeeds without `logs/`, which the acceptance criterion requires. Rejected as the primary check.
- Option 3, subprocess import in a fresh interpreter with a different working directory: needs an external process and a directory without `logs/`; both are prohibited in unit tests. Rejected.
- Option 4 (selected), fresh execution without registering the module: enumerate module names with `pkgutil.walk_packages(quicken_helper.__path__, "quicken_helper.")`; for each, `spec = importlib.util.find_spec(name)`, `module = importlib.util.module_from_spec(spec)`, `spec.loader.exec_module(module)`. The fresh module object is never inserted into `sys.modules`, so other tests are unaffected. Before the loop, `monkeypatch` replaces `logging.config.dictConfig`, `logging.config.fileConfig`, and `logging.basicConfig` with recorders and `logging.FileHandler.__init__` with a function that raises `AssertionError` (`RotatingFileHandler` derives from `FileHandler`, so any attempt to open `logs/app.log` fails the test). The test snapshots `logging.getLogger().handlers` before the loop and asserts the list is unchanged and every recorder is empty after it.

Why Option 4 proves the criterion without a missing directory: the only dependency on `logs/` was the `FileHandler` construction inside `dictConfig`; the test proves neither runs during the import of any module body, so the import outcome cannot depend on whether `logs/` exists. Each module body is executed at least once by the loop, independent of what the worker imported earlier.

Hazards and mitigations:

- `module_from_spec` sets `__name__` to the dotted name, so the `if __name__ == "__main__"` blocks in `app.py` and `qdx_probe.py` do not run.
- Relative imports resolve through `__package__` against already-registered parent packages; `walk_packages` imports packages normally while it walks, which is ordinary import behavior.
- `dataclasses` looks up `sys.modules.get(cls.__module__)` with a guard, so unregistered modules are accepted.
- GUI modules import the real `tkinter`; import requires no display, and the test job runs on Windows. No module creates a `tk.Tk()` at import (verified by search).
- A Pyright-strict test needs an explicit check that `spec` and `spec.loader` are not `None`.
- Fail-before: on the current tree the test fails because the six modules call the patched `dictConfig`; the plan captures that run as fail-before evidence under `evidence/regression-testing/`.

### 5.3 `tests/gui_viewers/test_app.py` additions

Using the existing `app_mod` fixture: `main(configure=<recorder>, app_factory=<factory returning a stub with mainloop>)` records `configure` before `app_factory` and one `mainloop` call. A second test asserts the module imported by the fixture did not call the patched `dictConfig` (optional; 5.2 already covers it).

### 5.4 Existing tests

No existing test depends on import-time configuration, `LOGGING`, or `logs/` (1.2). The four re-importing test modules keep working; they stop writing `logs/app.log`. No existing test changes are required other than the additions in 5.3.

## 6. Coverage Impact (research question 6)

Current totals: lines 2805/4355 (64.41%), branches 599/1348 (44.44%). Floors: 64% and 44%.

- Removing 18 covered statements: 2787/4337 = 64.26%. Minimum covered lines at 64% of 4337 is 2776, a margin of 11 statements before new code. Branch totals are unchanged by the deletions.
- New code in `config_logging.py` (about 20-25 statements and 6-8 branch outcomes) is fully covered by 5.1, which raises both percentages. Approximate projection: about 2810/4360 lines (64.4-64.5%) and about 606/1356 branches (44.7%).
- `app.py`: lines 145-146 (uncovered) become `main()` (covered by 5.3) and a one-line guard call (uncovered); branch `BRDA:144` stays 1 of 2.
- Option 4 in 5.2 executes the top-level statements of every module; any module not imported by the current suite gains covered lines.
- Changed lines: every added line in `config_logging.py` and `app.main` is covered by the new tests; deleted lines carry no coverage obligation.
- The plan must recompute the margin from `artifacts/python/coverage.json` at Phase 0, because totals change with each merge.

## 7. Platform Notes (research question 8)

- The CI test job (`quality-checks7 / Code Quality & Tests (3.13)`) runs on `windows-latest`; Pyright is pinned to `pythonPlatform = "Windows"` (`pyproject.toml` line 102); the local host is Windows.
- `Path(__file__).resolve()` returns a Windows path; tests compare `Path` parts and names, never string separators.
- The `mkdir -p artifacts/python` step runs in the default Windows shell of the runner (PowerShell), where `mkdir -p` is accepted today; the change only removes one argument.
- `RotatingFileHandler` on Windows keeps the file open; tests never construct it (fakes only), so no file lock arises.

## Automation Feasibility

No third-party user interface is involved. All verification is automatable: the unit tests in 5.1-5.3 run under the pytest launcher, the `dictConfig` inventory is a repository search recorded as evidence, and the CI criterion is a `CI` workflow run on the branch head that the orchestrator reads with `gh` (the researcher has no `gh` access). The manual GUI launch confirming that `logs/app.log` is written at the repository root is optional evidence; the default-path behavior is covered by unit tests of `resolve_log_dir` and `default_log_dir`.

## Pre-Mortem

- Review checklists: a reviewer could flag missing docstrings, missing intent comments on the resolution branches, an uncommented `Any`, or the decision not to wire `qdx_probe.main()`. Mitigation: the plan requires Google-style docstrings for every new function, branch decision comments in `resolve_log_dir` and `configure_logging`, the `Any` justification comment, and a recorded decision for `qdx_probe`.
- Coverage: the repository line margin drops to 11 statements after the deletions, and branch coverage is within 6 covered branches of the floor. Mitigation: the plan adds the `config_logging` tests in the same task that adds the functions, recomputes totals from `artifacts/python/coverage.json` at Phase 0 and in final QA, and compares per-file figures for the seven changed production files.
- Mirror parity: not applicable; `CLAUDE.md`, `docs/developer-tooling.md`, `docs/README.md`, and `.github/workflows/ci.yml` are not in `.push-down-manifest.json`, `AGENTS.md` is not edited, and no fact of the execution-environment brief changes.
- File size: not applicable as a risk; the six modules only shrink, `config_logging.py` grows from 38 lines to well under 500, and `app.py` grows from 147 lines by about 25.
- Test isolation: the import side-effect test could leak patched `logging` functions or module objects into other tests in the same xdist worker. Mitigation: all patches go through `monkeypatch`; fresh module objects are never inserted into `sys.modules`; the `_configured_log_file` flag is reset through `monkeypatch.setattr`; no test creates a file or directory.
- CI-only behavior: removing `logs` from `mkdir -p` could expose an import path that still opens `logs/app.log` only on a clean runner. Mitigation: the import side-effect test fails locally on any `FileHandler` construction regardless of whether `logs/` exists, and the plan requires a green `CI` run on the branch head after the workflow edit (`modified-workflow-needs-green-run`).
- Evidence: fail-before evidence for the import side-effect test and the green CI run could be missing or stored outside the canonical folders. Mitigation: the plan writes the fail-before run under `evidence/regression-testing/`, the `dictConfig` grep result under `evidence/other/`, and gate runs under `evidence/qa-gates/`, each with `Timestamp`, `Command`, `EXIT_CODE`, and `Output Summary`.

## Recommendation Summary

Add `resolve_log_dir`, `build_logging_config`, `_ensure_dir`, and an idempotent `configure_logging` with injected directory and `dictConfig` seams to `quicken_helper/utilities/config_logging.py`; resolve the directory from an explicit argument, then `QUICKEN_HELPER_LOG_DIR`, then the package-anchored repository `logs/` directory; call it once from a new `main()` in `quicken_helper/gui_viewers/app.py`; delete the three import-time lines from the six modules; verify import behavior with a fresh-execution test that patches the logging configuration functions and `FileHandler`; and remove `logs` from the CI `Create output directories` step and the `logs/` precondition from `CLAUDE.md`, `docs/developer-tooling.md`, and `docs/README.md`.
