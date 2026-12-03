# Research: desktop-packaging-tk-retirement (Issue #50)

- Epic: gui-modernization (`.dev/epics/gui-modernization/epic.md`), wave 3; implements D12 and D13; depends on D5, D6, D7, D8, D11.
- Upstream children (not merged at research time): desktop-python-sidecar, desktop-frontend-toolchain, desktop-electron-shell, desktop-convert-view, desktop-merge-views. `quicken_helper/sidecar/`, `desktop/`, root `package.json`, and the TypeScript CI job do not exist in this tree. Their contracts are stated below by decision ID and path.
- Environment facts (tool routes, launcher, CI-only classes) are in the `execution-environment` skill and are not restated.

## Upstream Contracts Consumed

| Contract | Source | Consumed as |
|---|---|---|
| `python -m quicken_helper.sidecar` starts the sidecar; stdio NDJSON JSON-RPC; stderr is log-only | D1, D5 | PyInstaller entry and packaging smoke |
| `system.handshake` returns `protocol_version`, `sidecar_version`, `methods`; `system.shutdown` | D3 | CI smoke of the frozen sidecar |
| Root `package.json` (Node 22), `desktop/main/`, `desktop/preload/`, `desktop/renderer/` (Vite), tests under `tests/desktop/`, `run-jest.cjs`, per-file Jest thresholds | D6, D11 | electron-builder input, new resolver module and test |
| Main process spawns the sidecar; dev interpreter from `QUICKEN_HELPER_PYTHON` with a documented default; packaged mode uses the frozen sidecar | D8 | packaged-mode branch of the sidecar command resolver |
| TypeScript CI job on `windows-latest` required by `CI full run` and `CI Required Gate`; Dependabot `npm` at `/` | D11 | sibling of the packaging smoke job |
| Convert and Merge parity tables in the view specs | desktop-convert-view, desktop-merge-views | retirement precondition |

## 1. Importer Inventory

Production importers outside `gui_viewers/`:

- `quicken_helper/controllers/conversion_pipeline.py`: `from quicken_helper.gui_viewers import helpers`; calls `helpers.filter_date_range` and `helpers.apply_multi_payee_filters` through the module attribute.
- `quicken_helper/controllers/io_service.py`: `from quicken_helper.gui_viewers.csv_profiles import write_csv_quicken_mac, write_csv_quicken_windows`.
- `quicken_helper/__init__.py`: comment lines only, naming `gui_viewers` in a commented `import` and `__all__`.
- `quicken_helper/legacy/`: no importer. `legacy/qif_writer.py` defines its own `write_csv_quicken_windows` and `write_csv_quicken_mac` (unrelated to `csv_profiles`; out of scope).

Internal imports within `gui_viewers/`: `__init__.py` (re-exports from `.csv_profiles` and `.helpers`; lazy `App` via `__getattr__`); `app.py` (`ConvertTab`, `MergeTab`, `ProbeTab`, `MessageBoxAPI`, `apply_global_font_scaling`, `detect_system_font_scale`, `configure_logging`, `DataSession`); `convert_tab.py` (`helpers`); `merge_tab.py` (`category_popout`, `helpers`, `message_box_api`); `probe_tab.py` (`helpers.decode_best_effort`, `message_box_api`, `legacy.qdx_probe`).

Test importers outside `tests/gui_viewers/`:

- `tests/controllers/test_conversion_pipeline_run.py`: `from quicken_helper.gui_viewers import helpers`; monkeypatches `helpers.filter_date_range` and `helpers.apply_multi_payee_filters`.
- `tests/controllers/test_conversion_pipeline_properties.py`: `from quicken_helper.gui_viewers import helpers`.
- `tests/controllers/test_io_service.py`, `tests/controllers/test_io_service_errors.py`: patch `io_service.write_csv_quicken_*` at the import location; unaffected by the move.
- `tests/test_import_side_effects.py`: walks every module under `quicken_helper` with `pkgutil.walk_packages` and executes each body. No name reference; its population shrinks with the deletion and gains the sidecar modules.

Configuration, CI, and documents:

- `pyproject.toml`: `[tool.ruff.lint.per-file-ignores]` entry for `quicken_helper/gui_viewers/probe_tab.py` (S603, S606, S607); the `[tool.pyright]` comment above `pythonPlatform = "Windows"` names `gui_viewers/scaling.py`. No `[project.scripts]` or `[tool.poetry.scripts]` section exists. `[tool.coverage.run] source = ["quicken_helper"]` has no omit list.
- `config/file-size-baseline.json`: entries `quicken_helper/gui_viewers/merge_tab.py` and `tests/gui_viewers/test_merge_tab.py`; no other entries.
- `.github/workflows/ci.yml`: the comment on job `quality-checks` cites the "Tk desktop interface" as the reason for the Windows runner.
- `docs/README.md`, `docs/developer-tooling.md`, `CLAUDE.md` `## Architecture`: see section 9.
- `docs/archive/*.archive.md` (eight files) name `gui_viewers` historically; leave unchanged.
- No root `README.md` exists.

## 2. `helpers.py` and `csv_profiles.py`

Neither module imports `tkinter`.

`helpers.py` contents: `parse_date_maybe`, `filter_date_range`, `local_filter_by_payee`, `apply_multi_payee_filters` (imports `quicken_helper.legacy.qif_writer` as `mod`); Tk-oriented display helpers `TextWidgetProtocol`, `set_text`, `fmt_txn`, `fmt_excel_row` and aliases `_set_text`, `_fmt_txn`, `_fmt_excel_row`; probe helpers `decode_best_effort`, `_looks_binary`, `_too_many_controls`. Consumers after retirement: only `conversion_pipeline.py` uses the four filter functions; the display helpers are used only by `merge_tab.py`, and `decode_best_effort` only by `probe_tab.py`.

`csv_profiles.py` contents: `WIN_HEADERS`, `MAC_HEADERS`, `write_csv_quicken_windows`, `write_csv_quicken_mac`; stdlib only (`csv`, `pathlib`). Consumer: `io_service.py`.

Recommendation:

- Move the four filter functions to `quicken_helper/controllers/transaction_filters.py`. Reason: the module imports `quicken_helper.legacy.qif_writer`, which imports `quicken_helper.utilities`; placing it under `utilities/` would make `utilities` depend on `legacy`, while `controllers` already depends on `legacy` (`io_service.py`) and holds the only consumer. `conversion_pipeline.py` keeps module-attribute calls (`transaction_filters.filter_date_range(...)`) so the monkeypatch seam in `test_conversion_pipeline_run.py` stays valid with its target renamed.
- Delete `TextWidgetProtocol`, `set_text`, `fmt_txn`, `fmt_excel_row`, their aliases, and the probe helpers with their only consumers, together with their tests in `test_helpers.py`. They format Tk Text widgets and the probe preview; React views render protocol payloads. If the planner reads D13 as requiring a verbatim move, the alternative is to move the whole file to the same destination; coverage is unaffected either way because the moved tests cover every function.
- Move `csv_profiles.py` unchanged to `quicken_helper/utilities/csv_profiles.py`. Reason: stdlib-only file I/O helper, matching the `utilities` description "conversion, I/O, and logging helpers", with no upward dependency.
- Test destinations: `tests/controllers/test_transaction_filters.py` (filter cases from `tests/gui_viewers/test_helpers.py`) and `tests/utilities/test_csv_profiles.py` (from `tests/gui_viewers/test_csv_profiles.py`, which already uses an in-memory `FakePath`). A Glob for `test_csv_profiles`, `test_transaction_filters`, `test_transaction_helpers`, `conftest`, and `__init__` under `tests/` found only `tests/gui_viewers/test_csv_profiles.py`, which is deleted in the same change, so both basenames are unique. `tests/` has no `__init__.py` or `conftest.py`, so basename uniqueness is required.
- Delete the `quicken_helper/gui_viewers/` package entirely, `__init__.py` included: after the moves it contains no module, and its re-exports have test consumers only.

## 3. Tk Modules to Delete, Their Tests, and Parity Gaps

| Module | Tests (deleted) | Logic not purely Tk | Owner of replacement |
|---|---|---|---|
| `app.py` (`App`, `main`) | `test_app.py`, `test_gui_viewers_package.py` (lazy `App`) | `main` calls `configure_logging()` before the window | sidecar entry (see section 4) |
| `convert_tab.py` (`ConvertTab`, `validate_conversion_paths`, `_txn_to_dict`, `MessageBoxProtocol`) | `test_convert_tab.py`, `test_convert_tab_pipeline_parity.py` | `validate_conversion_paths` (issue #28 empty input guard) | desktop-convert-view (input validation parity) and sidecar `convert.run` (`input_parse_error`/`io_error`) |
| `merge_tab.py` (`MergeTab`, `_ListColumn`) | `test_merge_tab.py`, `test_merge_tab_actions.py`, `test_merge_tab_previews.py` | load with QIF parse statistics message; apply-and-save (`apply_excel_splits(clear_top_category=True)`, matched-only option, overwrite confirmation); list export to text; "why not" reason | desktop-merge-views and sidecar `session.save`, `match.transactions.*` |
| `category_popout.py` (`compute_category_sets`, `open_normalize_modal`, `_coerce_txn_dict`) | `test_category_popout.py` | `compute_category_sets` composes `match_excel.build_matched_only_txns`, `extract_qif_categories`, `extract_excel_categories` | sidecar `match.categories.run` |
| `probe_tab.py` (`ProbeTab`) | `test_probe_tab.py` | wraps `legacy.qdx_probe.run_probe`; opens folders with `os.startfile`/`subprocess` | none planned (see below) |
| `scaling.py` | none dedicated (exercised through `test_app.py`) | Windows DPI and registry font scaling for Tk | not needed (Chromium handles DPI) |
| `tk_protocols.py` | `test_tk_protocols.py` | none | not needed |
| `message_box_api.py` (`MessageBoxAPI`) | none dedicated | none | not needed |
| `helpers.py`, `csv_profiles.py` | `test_helpers.py`, `test_csv_profiles.py` | relocated (section 2) | this child |

Test helper `tests/gui_viewers/headless_tk.py` (`import_with_headless_tk`, `VarStub`, and Tk stand-ins) is used only by `tests/gui_viewers/`; delete it. No `conftest.py` exists anywhere under `tests/`. The only other `tkinter` reference outside `gui_viewers` is `tests/gui_viewers/test_merge_tab.py` (`import tkinter.filedialog as fd_mod`), deleted with the folder. After deletion, no file under `quicken_helper/` or `tests/` imports `tkinter`.

Parity gaps to confirm before deletion (verification, not reimplementation, in this child): each view spec's parity table lists the merge-tab behaviors above, and the sidecar implements category set computation and the apply-and-save sequence. A missing row is a blocking precondition for the retirement task, reported back to the orchestrator.

Probe decision (recommended): drop the Probe tab from the desktop interface and keep the capability through the existing CLI `python -m quicken_helper.legacy.qdx_probe --qdx <file> [--data_model <qif>] [--out <path>]` (`qdx_probe.main`). Reasons: the epic scope names only Convert and Merge views; D3 lists no probe method and the protocol may not add one without an epic narrative update; the probe is a diagnostic. Record it as an intentional difference in `docs/README.md` and the pull request body.

## 4. Entry Point

Current: `python -m quicken_helper.gui_viewers.app` (`app.main`, guarded `if __name__ == "__main__"`), documented in `docs/README.md` and `docs/developer-tooling.md`. No console script is declared.

Replacement:

- Development: the Electron shell's start script from the toolchain and shell children (root `package.json`), which spawns `QUICKEN_HELPER_PYTHON -m quicken_helper.sidecar` (D8).
- Packaged: the unpacked `electron-builder` application executable, which spawns the frozen sidecar from `resources/sidecar/`.
- Python package: do not add a console script. The sidecar speaks JSON-RPC on stdio and is not a user command; `python -m quicken_helper.sidecar` (D5) is the only Python entry. Adding `[project.scripts]` would also need build-backend configuration that `pyproject.toml` does not have.
- Logging: `app.main` is the only production caller of `configure_logging`. The sidecar entry should call it (the console handler is a `StreamHandler` with no `stream` key, so it writes to stderr, which D1 permits). The default log directory is `Path(__file__).resolve().parents[2] / "logs"`; in a frozen one-folder build this resolves inside the sidecar's bundle folder. Recommend that the main process set `QUICKEN_HELPER_LOG_DIR` to Electron's `app.getPath("logs")` in packaged mode. If the sidecar child does not call `configure_logging`, this child adds the call.
- `pkgutil.walk_packages` in `tests/test_import_side_effects.py` executes `quicken_helper.sidecar.__main__` under its dotted name, so its `main()` call must stay behind `if __name__ == "__main__"`.

## 5. Coverage Impact

Removed measured production files: all eleven under `quicken_helper/gui_viewers/`; two return under new paths. Per-file figures from the main checkout `artifacts/python/lcov.info` (run date not recorded; indicative only):

| File | Lines hit/found | Branches hit/found |
|---|---|---|
| `app.py` | 52/59 | 1/2 |
| `category_popout.py` | 43/43 | 13/14 |
| `convert_tab.py` | 206/236 | 44/58 |
| `merge_tab.py` | 436/490 | 95/118 |
| `message_box_api.py` | 2/2 | none |
| `probe_tab.py` | 130/130 | 22/22 |
| `scaling.py` | 28/124 | 3/34 |
| `tk_protocols.py` | 71/71 | 34/34 |
| `helpers.py` (relocated) | 172/172 | 78/78 |
| `csv_profiles.py` (relocated) | 30/30 | 4/4 |

The deleted set holds 187 of the uncovered lines and 70 of the uncovered branches in this report; the latest recorded totals (issue #42, `coverage-per-file.2026-12-03T05-38.md`) are 95.36% line and 92.85% branch. Deletion therefore likely raises both totals; threshold risk after deletion is low (likely, not measured). The relocated files keep 100% only if every retained function keeps its tests; after the recommended split, `transaction_filters.py` must reach the per-file thresholds from the moved filter tests alone (the date and payee cases in `test_helpers.py` cover them today). Sidecar and TypeScript files are measured by their own children; this child adds one TypeScript resolver module (section 6), which needs its per-file Jest threshold entry if the toolchain child uses a per-file map.

## 6. Packaging

PyInstaller (verified option texts from pyinstaller.org `usage.html`):

- CLI arguments, no committed spec file: the spec file is Python outside the coverage source and adds a second configuration surface. Run from a root npm script (for example `package:sidecar`) through Poetry: `pyinstaller --onedir --console --noconfirm --clean --name quicken-helper-sidecar --distpath artifacts/desktop-build/sidecar --workpath artifacts/desktop-build/pyinstaller-work --specpath artifacts/desktop-build/pyinstaller-spec --hidden-import openpyxl quicken_helper/sidecar/__main__.py`. All outputs are under `/artifacts/*`, which `.gitignore` already ignores, so no ignore change is needed; `artifacts/desktop-build/` is not an evidence path.
- The script argument is the `__main__.py` file, so it must use absolute imports (the frozen entry runs as `__main__`, not as a package member). This avoids an unmeasured wrapper script.
- `--console` (the default) keeps the standard streams attached; a windowed build is not used because the protocol runs over stdio. The main process hides the console window with the `child_process.spawn` option `windowsHide: true`.
- Hidden imports: pandas loads its Excel engine lazily, so `openpyxl` is invisible to analysis. `openpyxl` is not a dependency in `pyproject.toml` or `poetry.lock` today, although `excel_io.read_excel_df` and `CategoryMatchSession.apply_to_excel` (`to_excel`) need an Excel engine for `.xlsx`. If the sidecar child does not add it, this child adds `openpyxl` as a runtime dependency (stated in the pull request body). pandas itself is handled by the PyInstaller hooks package that PyInstaller installs; no further hidden import is expected (likely; confirmed only by the smoke run).
- Dependency placement: `pyinstaller` in a new Poetry group `packaging`, installed only by the packaging job, so the test jobs do not grow. `poetry check --lock` in `static-checks` covers the lock.

electron-builder (verified from electron.build `docs/configuration/`, `docs/contents/`, `docs/cli/`):

- Configuration file `electron-builder.yml` at the repository root (the CLI default; `package.json` `build` key is the alternative). Recommended over the `build` key to keep `package.json` limited to scripts and dependencies.
- Current documentation places `extraResources` under `fileOptions`; a top-level `extraResources` is moved there with a warning. Use the form the pinned electron-builder version's schema expects. Mapping: `from: artifacts/desktop-build/sidecar/quicken-helper-sidecar`, `to: sidecar`, `filter: ["**/*"]`; on Windows it lands in `resources/sidecar/`.
- Other keys: `appId`, `productName`, `directories.output: artifacts/desktop-build/electron`, `files` limited to the compiled main, preload, and Vite renderer outputs defined by the toolchain and shell children, `win.target: dir`.
- Smoke command: `electron-builder --win dir --publish never` (`--dir`: "Build unpacked dir. Useful to test."; publishing must be stated explicitly). No signing configuration (epic non-goal).

Sidecar path resolution (Electron APIs verified: `process.resourcesPath` "the path to the resources directory"; `app.isPackaged` "true if the app is packaged"):

- Recommend a pure module `desktop/main/sidecar-command.ts` exporting `resolveSidecarCommand(input: { isPackaged: boolean; resourcesPath: string; env: Readonly<Record<string, string | undefined>>; defaultPython: string }): { command: string; args: string[]; env: Record<string, string> }`, using `path.win32.join` so results do not depend on the host. Packaged: `<resourcesPath>\sidecar\quicken-helper-sidecar.exe` (the `extraResources` mapping copies the contents of the PyInstaller output folder into `resources/sidecar/`), no arguments. Development: `env.QUICKEN_HELPER_PYTHON ?? defaultPython` with `["-m", "quicken_helper.sidecar"]`. The entry file passes `app.isPackaged` and `process.resourcesPath`; the resolver has no Electron import. If the shell child already provides a development-only resolver, extend it instead of adding a second module.
- Test `tests/desktop/main/sidecar-command.test.ts`: packaged path, development with and without `QUICKEN_HELPER_PYTHON`, empty-string variable, log directory variable passthrough.
- No Python build helper is needed; the build stays declarative (npm scripts plus `electron-builder.yml`).

## 7. CI

Current `ci.yml` jobs: `workflow-lint` (`Workflow lint`), `static-checks` (`quality-checks7 / Python 3.13 static`, ubuntu), `quality-checks` (`quality-checks7 / Code Quality & Tests (3.13)`, windows), `full-run-marker` (`CI full run`, needs the three), `ci-required-gate` (`CI Required Gate`, `if: always()`, needs all four, fails unless every needed result is `success`). Triggers: push to `main`, pull_request to `main` and `epic/**`, `workflow_dispatch`. This repository has no change-scope job and no `run-heavy` input; every job runs on every event, so no docs-only gating pattern applies here (the gating described in the `execution-environment` skill belongs to the harness source repository). D11 adds the TypeScript job to both needs lists.

Proposed job `desktop-package-smoke`, name `Desktop packaging smoke`, `runs-on: windows-latest`, `timeout-minutes: 30`:

1. Checkout, setup-python 3.13, install Poetry, `poetry install --only main,packaging --no-interaction`.
2. setup-node 22 with npm cache, `npm ci`.
3. Build the sidecar (npm script from section 6) and the TypeScript outputs (toolchain build script).
4. Frozen-sidecar smoke: pipe a `system.handshake` request and a `system.shutdown` request into the `.exe` and require a response with `protocol_version` `1.0` and exit code 0. Not display-bound, so consistent with D10.
5. `electron-builder --win dir --publish never`; assert that `artifacts/desktop-build/electron/win-unpacked/resources/sidecar/` holds the sidecar executable.

Every action reference pinned to a commit SHA with a version comment (`Workflow lint` enforces it). Add `desktop-package-smoke` to `needs` of both `full-run-marker` and `ci-required-gate`. Update the `quality-checks` comment and `CLAUDE.md` `## Trunk and CI` (job list and check names) in the same change. Dependabot: `pip` already covers Poetry groups; `npm` is added by D11; no change in this child.

## 8. Superseded Potential Entry

`.dev/potential/` has only the `promoted/` subfolder (also the only potential sub-area in `$script:RootChildAreas` of `.claude/lib/development-docs/DevelopmentDocsRoot.psm1`); no `declined/` folder or declined status exists anywhere under `.dev/`. Recommendation: keep the file in place, set `- Status: Declined (superseded by desktop-merge-views and epic decision D9; closed by issue #50)`, add a `## Resolution` section mapping each finding (index-based selection in the Merge views; `TxnID` carried by the sidecar child; reload persistence a non-goal under D9; parser order and `CategoryMatchSession` consumer findings addressed by the sidecar), and check the Next Step box with the decline. A new folder would be an area unknown to the development-docs tooling.

## 9. Documentation Updates

- `docs/README.md`: introduction ("lightweight Tk GUI"), status note, `GUI Viewers (Tkinter)` feature bullets including Probe, the package tree (`gui_viewers/` block, `helpers.py | utils.py | scaling.py`), the Tkinter prerequisite, `### Launch the GUI`, Probe usage, the log-location paragraph, "GUI tests run headless using stubbed Tk", "GUI separation", the CSV profiles paragraph path, the roadmap item "Stabilize Merge tab APIs", and the troubleshooting entries "GUI won't start" and Probe tab. Replace with the desktop interface, development setup (`poetry install`, `npm ci`, `QUICKEN_HELPER_PYTHON`, start script), the packaging build, the QDX probe CLI, and the new module paths.
- `docs/developer-tooling.md`: the logging paragraph naming the GUI entry point, and the `viztracer` example `python -m quicken_helper.gui_viewers.app` (change to `python -m quicken_helper.sidecar`).
- `CLAUDE.md` `## Architecture`: remove the `gui_viewers` bullet; add `sidecar` (if the sidecar child has not) and `desktop/` with its layers. `## Toolchain`: the packaging commands. `## Trunk and CI`: the new job.
- `pyproject.toml`: remove the `probe_tab.py` per-file ignore and reword the Pyright platform comment (keep `pythonPlatform = "Windows"`).

## Numeric Derivation Evidence

Claim A: production modules removed from `quicken_helper/gui_viewers/` = 11 (9 deleted, 2 relocated).

- Complete Family: every Python file under `quicken_helper/gui_viewers/`.
- Exhaustive Search Scope: `quicken_helper/gui_viewers/` recursively.
- Inclusion Rules: `*.py`, including `__init__.py`. Exclusion Rules: `__pycache__`.
- Primary Search Strategy: Glob `quicken_helper/gui_viewers/**/*.py`.
- Primary Member Set: `__init__`, `app`, `category_popout`, `convert_tab`, `csv_profiles`, `helpers`, `merge_tab`, `message_box_api`, `probe_tab`, `scaling`, `tk_protocols`. Primary Count: 11.
- Cross-check Search Strategy: `SF:` records under `quicken_helper\gui_viewers\` in `artifacts/python/lcov.info`.
- Cross-check Member Set: the same eleven names. Cross-check Count: 11.
- Member-set Comparison: identical.

Claim B: files deleted from `tests/gui_viewers/` = 13 (12 test modules and `headless_tk.py`).

- Complete Family: every file under `tests/gui_viewers/`.
- Exhaustive Search Scope: `tests/gui_viewers/` recursively. Inclusion Rules: all files. Exclusion Rules: none.
- Primary Search Strategy: Glob `tests/gui_viewers/**/*`.
- Primary Member Set: `headless_tk`, `test_app`, `test_category_popout`, `test_convert_tab`, `test_convert_tab_pipeline_parity`, `test_csv_profiles`, `test_gui_viewers_package`, `test_helpers`, `test_merge_tab`, `test_merge_tab_actions`, `test_merge_tab_previews`, `test_probe_tab`, `test_tk_protocols`. Primary Count: 13.
- Cross-check Search Strategy: Grep `gui_viewers|tkinter|import tk\b` repository-wide (files mode), filtered to `tests/gui_viewers/`.
- Cross-check Member Set: the same thirteen names. Cross-check Count: 13.
- Member-set Comparison: identical.

## Automation Feasibility

No step needs human interaction. Packaging is unsigned (epic non-goal), the `dir` target needs no installer UI, the frozen-sidecar smoke uses stdio, and no test is display-bound (D10). The CI run on the branch head is the evidence for the packaging smoke criterion and is collected by the orchestrator.

## Pre-Mortem

- Review checklists: a reviewer finds a Tk behavior with no row in a view parity table, or the Probe drop unrecorded. Mitigation: a precondition task that checks both parity tables against section 3 and records the Probe decision in `docs/README.md` and the pull request body.
- Coverage: `transaction_filters.py` or `utilities/csv_profiles.py` loses coverage if tests are dropped in the move, or the new resolver lacks a Jest per-file entry. Mitigation: move tests in the same task as the module, compare per-file figures with the `Phase 0 baseline`, and add the threshold entry with the resolver.
- Mirror parity: not applicable to bundle mirrors (this repository has no `extensions/` bundles and the plan changes no harness file); `CLAUDE.md` `## Architecture`, `## Toolchain`, and `## Trunk and CI` must be updated in the same change as the CI job and the package deletion.
- File size: removing both `config/file-size-baseline.json` entries leaves an empty `files` map; new files are small. Mitigation: keep `schemaVersion` and `hardLimit`, and confirm no moved test exceeds 800 lines.
- Test isolation: deleting `headless_tk.py` removes the only `sys.modules` patching helper; the resolver test must inject environment values rather than read `process.env`. Mitigation: pure inputs only; no temporary files in the CSV tests (the existing `FakePath` is kept).
- CI-only behavior: Electron and PyInstaller downloads and the missing `openpyxl` surface only in the packaging job; Windows path joins differ from Linux. Mitigation: `path.win32` in the resolver, an explicit `openpyxl` dependency and hidden import, and a green CI run on the branch before review. The Python batch budget is exceeded (five production files edited or created), so the run uses the orchestrated large path.
- Evidence: the packaging smoke criterion has no local evidence. Mitigation: record the green `Desktop packaging smoke` and `CI Required Gate` run URL under `evidence/qa-gates/` with the clock-read timestamp.
