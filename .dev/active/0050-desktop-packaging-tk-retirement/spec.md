# desktop-packaging-tk-retirement — Spec

- **Issue:** #50
- **Parent (optional):** epic gui-modernization (#44), child 6, wave 3; implements epic decisions D12 and D13
- **Owner:** drmoisan
- **Last Updated:** 2026-12-03
- **Status:** Draft
- **Version:** 0.2

## Overview

After the Convert and Merge views reach parity, the Tk interface under `quicken_helper/gui_viewers/` is redundant, and the desktop application has no packaged build that bundles the sidecar. This feature freezes the sidecar with PyInstaller, packages the Electron shell with `electron-builder` for Windows, adds a packaging smoke job to CI, deletes the Tk modules and their tests, relocates the toolkit-independent helpers, and updates the documentation. Facts are taken from `research/research.2026-12-03T06-10.md`; environment routes are in `.claude/skills/execution-environment/SKILL.md` and are not restated here.

## Upstream Contracts (assumed present at execution time)

This feature executes last, after every other epic child has merged into the integration branch. The execution assumes the following files exist; a missing contract is a `premise_falsified` stop, not a reason to author it here.

| Child | Decisions | Contract consumed |
|---|---|---|
| desktop-python-sidecar | D3, D4, D5 | Package `quicken_helper/sidecar/`, started with `python -m quicken_helper.sidecar`; `system.handshake` and `system.shutdown`; schemas under `contracts/sidecar-protocol/v1/` |
| desktop-frontend-toolchain | D6, D11 | Root `package.json` and `package-lock.json`; sources under `desktop/`; tests under `tests/desktop/`; root scripts through `run-jest.cjs`; TypeScript CI job in `.github/workflows/ci.yml` |
| desktop-electron-shell | D7, D8 | Electron main under `desktop/main/` starts and supervises the sidecar; development Python from `QUICKEN_HELPER_PYTHON` |
| desktop-convert-view, desktop-merge-views | D9 | Convert and Merge views under `desktop/renderer/` with parity tables in their specs |

## Behavior

- A developer starts the application with the Electron start script from the root `package.json`; the shell spawns `QUICKEN_HELPER_PYTHON -m quicken_helper.sidecar`.
- A packaged build is produced by `npm run package` into `artifacts/desktop-build/electron/win-unpacked/`; its executable spawns the frozen sidecar from `resources/sidecar/quicken-helper-sidecar.exe`.
- The Tk application (`python -m quicken_helper.gui_viewers.app`) no longer exists. The QDX probe remains available only as `python -m quicken_helper.legacy.qdx_probe`.
- CI runs `Desktop packaging smoke` on `windows-latest`: it builds the frozen sidecar, completes a handshake against it, and builds the unpacked Electron directory.

## Design Decisions

- **DPK-1 Parity precondition (rule).** Before any deletion, the execution reads the merged specs of desktop-convert-view, desktop-merge-views, and desktop-python-sidecar and confirms that each Tk behavior in research section 3 has a parity row or a recorded intended difference: the empty-input guard of `validate_conversion_paths`; the QIF parse statistics message on load; apply-and-save (`apply_excel_splits(clear_top_category=True)`, the matched-only option, the overwrite confirmation); list export to text; the "why not" reason; and category set computation (`compute_category_sets`) in sidecar `match.categories.run`. The result is recorded under the feature `evidence/` folder per the `evidence-and-timestamp-conventions` skill. If any behavior is absent from all of these specs, execution halts with `premise_falsified` and deletes nothing. Reason: deletion is irreversible within this change, and D13 requires parity first.
- **DPK-2 Package removal.** Delete `quicken_helper/gui_viewers/` entirely, `__init__.py` included, and delete `tests/gui_viewers/` entirely, `headless_tk.py` included. Reason: after the relocations the package holds no module, and its re-exports have test consumers only.
- **DPK-3 Filter relocation.** Move `parse_date_maybe`, `filter_date_range`, `local_filter_by_payee`, and `apply_multi_payee_filters` to `quicken_helper/controllers/transaction_filters.py`, tests to `tests/controllers/test_transaction_filters.py`. `conversion_pipeline.py` keeps module-attribute calls (`transaction_filters.filter_date_range(...)`), and the monkeypatch targets in `tests/controllers/test_conversion_pipeline_run.py` and the import in `test_conversion_pipeline_properties.py` are renamed. Reason: the functions import `quicken_helper.legacy.qif_writer`; placing them in `utilities` would make `utilities` depend on `legacy`, while `controllers` already depends on `legacy` and holds the only consumer.
- **DPK-4 Display and probe helpers dropped.** Delete `TextWidgetProtocol`, `set_text`, `fmt_txn`, `fmt_excel_row`, their underscore aliases, `decode_best_effort`, `_looks_binary`, and `_too_many_controls`, with their tests. Reason: their only consumers are `merge_tab.py` and `probe_tab.py`; the React views render protocol payloads. D13 requires relocating toolkit-independent behavior that is still used, not keeping unused code.
- **DPK-5 CSV profiles relocation.** Move `csv_profiles.py` unchanged to `quicken_helper/utilities/csv_profiles.py`, tests to `tests/utilities/test_csv_profiles.py` (keeping the in-memory `FakePath`), and update the import in `controllers/io_service.py`. Reason: a stdlib-only I/O helper matches the `utilities` description and adds no upward dependency. Both new test basenames are unique under `tests/`.
- **DPK-6 Probe dropped from the desktop interface.** The Probe tab has no desktop replacement; `python -m quicken_helper.legacy.qdx_probe --qdx <file> [--data_model <qif>] [--out <path>]` remains. Reason: the epic scope names Convert and Merge only, D3 defines no probe method, and the probe is a diagnostic. Recorded as an intended difference in `docs/README.md` and the pull request body.
- **DPK-7 Entry point.** No console script is added. Development entry: the Electron start script; packaged entry: the unpacked application executable; Python entry: `python -m quicken_helper.sidecar` only. Reason: the sidecar speaks JSON-RPC on stdio and is not a user command, and `[project.scripts]` would need build-backend configuration that `pyproject.toml` lacks.
- **DPK-8 Permitted edits to upstream-owned files.** `quicken_helper/sidecar/__main__.py`: only (a) add a `configure_logging()` call before serving if the sidecar child did not, (b) convert relative imports to absolute imports if any exist (PyInstaller runs the file as `__main__`), and (c) keep `main()` behind `if __name__ == "__main__"` (required by `tests/test_import_side_effects.py`). The Electron main entry under `desktop/main/`: only (a) obtain the spawn command from `resolveSidecarCommand` with `app.isPackaged`, `process.resourcesPath`, and `app.getPath("logs")`, and (b) pass `windowsHide: true` to `child_process.spawn` if absent. No other upstream file is edited except the configuration and documentation files named in this spec.
- **DPK-9 Sidecar command resolver.** Add the pure module `desktop/main/sidecar-command.ts` exporting `resolveSidecarCommand(input: { isPackaged: boolean; resourcesPath: string; logDirectory: string; env: Readonly<Record<string, string | undefined>>; defaultPython: string }): { command: string; args: string[]; env: Record<string, string> }`. Packaged: command `path.win32.join(resourcesPath, "sidecar", "quicken-helper-sidecar.exe")`, no arguments, and `QUICKEN_HELPER_LOG_DIR` set to `logDirectory` unless already set in `env`. Development: command is `env.QUICKEN_HELPER_PYTHON` when non-empty, otherwise `defaultPython`, with `["-m", "quicken_helper.sidecar"]`. Undefined variables are dropped from the returned `env`. The module imports no Electron module. If the shell child already provides a development resolver, extend that module instead and keep this contract. Test: `tests/desktop/main/sidecar-command.test.ts`. Reason: `path.win32` makes results host-independent, and the logic is testable without Electron; the default log directory would otherwise resolve inside the frozen bundle folder.
- **DPK-10 PyInstaller build.** CLI arguments with no committed spec file, run by the root npm script `package:sidecar` through Poetry: `pyinstaller --onedir --console --noconfirm --clean --name quicken-helper-sidecar --distpath artifacts/desktop-build/sidecar --workpath artifacts/desktop-build/pyinstaller-work --specpath artifacts/desktop-build/pyinstaller-spec --hidden-import openpyxl quicken_helper/sidecar/__main__.py`. Reason: a spec file is unmeasured Python and a second configuration surface; console mode keeps stdio attached; pandas loads `openpyxl` lazily. Any further hidden import found by the smoke job is added to this argument list. `artifacts/` is already ignored by `.gitignore` and is not an evidence path.
- **DPK-11 electron-builder configuration.** Root `electron-builder.yml` with `appId`, `productName`, `directories.output: artifacts/desktop-build/electron`, `files` limited to the compiled main, preload, and renderer outputs of the toolchain and shell children, `win.target: dir`, and an `extraResources` entry (`from: artifacts/desktop-build/sidecar/quicken-helper-sidecar`, `to: sidecar`, `filter: ["**/*"]`) placed where the pinned version's schema expects it. Root npm scripts: `package:desktop` runs `electron-builder --win dir --publish never`; `package` runs the toolchain build script, `package:sidecar`, then `package:desktop`. No signing configuration (epic non-goal). Reason: a separate file keeps `package.json` limited to scripts and dependencies, and the build stays declarative with no build helper code.
- **DPK-12 Packaging smoke job.** New job `desktop-package-smoke`, name `Desktop packaging smoke`, `runs-on: windows-latest`, `timeout-minutes: 30`: checkout; setup-python 3.13; Poetry; `poetry install --only main,packaging --no-interaction`; setup-node 22 with npm cache; `npm ci`; `npm run package`; a `pwsh` step that pipes a `system.handshake` request and a `system.shutdown` request into the frozen executable and fails unless a response carries `protocol_version` `1.0` and the process exits with code 0; and a step that fails unless `artifacts/desktop-build/electron/win-unpacked/resources/sidecar/quicken-helper-sidecar.exe` exists. Every action is pinned to a commit SHA with a version comment. The job is added to `needs` of `full-run-marker` and `ci-required-gate`. The `quality-checks` comment citing the Tk interface is reworded. Reason: the smoke is not display-bound (D10), and the inline step adds no unmeasured production file.
- **DPK-13 Superseded potential entry.** Keep `.dev/potential/2026-12-03-merge-tab-value-based-transaction-lookup.md` in place, set `- Status: Declined (superseded by desktop-merge-views and epic decision D9; closed by issue #50)`, add a `## Resolution` section mapping each finding (index-based selection in the Merge views; `TxnID` carried by the sidecar child; reload persistence a non-goal under D9; parser-order and `CategoryMatchSession` findings addressed by the sidecar), and check the Next Step box with the decline noted. Reason: no `declined/` area exists, and a new folder would be unknown to `.claude/lib/development-docs/DevelopmentDocsRoot.psm1`.
- **DPK-14 Configuration cleanup.** Remove both `config/file-size-baseline.json` entries and keep `schemaVersion`, `hardLimit`, and an empty `files` object. In `pyproject.toml`, remove the `quicken_helper/gui_viewers/probe_tab.py` per-file ignore and reword the Pyright comment that names `gui_viewers/scaling.py`, keeping `pythonPlatform = "Windows"`.
- **DPK-15 Documentation.** Rewrite the Tk content of `docs/README.md` (introduction, feature list, package tree, prerequisites, launch, Probe usage, log location, test notes, CSV profiles path, roadmap, troubleshooting) for the desktop interface, development setup (`poetry install`, `npm ci`, `QUICKEN_HELPER_PYTHON`, start script), the packaging build, the QDX probe CLI, and the new module paths. In `docs/developer-tooling.md`, update the logging paragraph and change the `viztracer` example to `python -m quicken_helper.sidecar`. In `CLAUDE.md`, remove the `gui_viewers` bullet from `## Architecture` and add `sidecar` (if absent) and `desktop/` with its layers, add the packaging commands to `## Toolchain`, and add the job to `## Trunk and CI`. `docs/archive/*.archive.md` stay unchanged. No root `README.md` exists, and none is created.

## Dependencies

For the pull request body:

- `pyinstaller` (development, new Poetry group `packaging`): freezes the sidecar into a one-folder Windows build (D12). Installed only by the packaging job, so the test jobs do not grow.
- `electron-builder` (npm `devDependencies`): packages the Electron shell for Windows with the unpacked-directory target and the sidecar as an extra resource (D12).
- `openpyxl` (runtime, conditional): add to the main dependencies only if it is absent from `pyproject.toml` at execution time. Reason: `excel_io.read_excel_df` and `CategoryMatchSession.apply_to_excel` need an Excel engine for `.xlsx`, and the frozen build bundles only declared packages. At research time it was absent.

No other dependency is added. Dependabot needs no change (`pip` covers Poetry groups; `npm` is added by D11).

## Inputs / Outputs

- Inputs: `QUICKEN_HELPER_PYTHON` (development interpreter), `QUICKEN_HELPER_LOG_DIR` (log directory, set by the shell in packaged mode), `electron-builder.yml`.
- Outputs: `artifacts/desktop-build/sidecar/quicken-helper-sidecar/`, `artifacts/desktop-build/electron/win-unpacked/`; both untracked.

## Constraints & Risks

- Deterministic tests: no temporary files, no real waits, no network; the resolver test injects `env` and never reads `process.env`. Python test basenames are unique. Pyright strict and the Python 3.12 floor hold.
- No personal names or absolute host paths in committed files; professional, neutral tone.
- Electron and PyInstaller downloads and missing hidden imports surface only in the packaging job; the green CI run on the branch head is the evidence for the smoke criterion, recorded under `evidence/qa-gates/`.
- The Python change touches more than the direct-mode file budget; the run uses the orchestrated large path.

## Non-Goals

- Installer targets (NSIS, MSI), code signing, auto-update, and publishing.
- A Probe view or a probe protocol method.
- A Python console script.
- Changes to `quicken_helper/legacy/qif_writer.py` CSV writers, which are unrelated to `csv_profiles`.

## Acceptance Criteria

- [x] No module under `quicken_helper/` imports `tkinter`.
- [x] The relocated modules keep their behavior, shown by their moved tests.
- [ ] The packaging smoke build succeeds in CI on `windows-latest`.
- [x] `config/file-size-baseline.json` lists no deleted file.
- [x] Python and TypeScript production files meet the coverage thresholds stated in `CLAUDE.md`.
- [x] Before deletion, the parity check of DPK-1 is recorded under the feature `evidence/` folder with every listed Tk behavior mapped to a parity row or an intended difference; a gap halts execution with `premise_falsified`.
- [x] `quicken_helper/gui_viewers/` and `tests/gui_viewers/` do not exist, and `git grep -n -E "gui_viewers|tkinter" -- quicken_helper tests pyproject.toml config .github CLAUDE.md docs/README.md docs/developer-tooling.md` returns no match.
- [x] `quicken_helper/controllers/transaction_filters.py` and `quicken_helper/utilities/csv_profiles.py` exist with tests at `tests/controllers/test_transaction_filters.py` and `tests/utilities/test_csv_profiles.py`, each file at or above 85% line and 75% branch coverage in the final-QA coverage run.
- [x] `conversion_pipeline.py` and `io_service.py` import from the new locations, and `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest` passes with every test under `tests/controllers/`.
- [x] The display and probe helpers of DPK-4 are absent from the repository, confirmed by `git grep -n -E "fmt_excel_row|decode_best_effort|TextWidgetProtocol" -- quicken_helper tests` returning no match.
- [ ] `docs/README.md` records the Probe tab as an intended difference and documents `python -m quicken_helper.legacy.qdx_probe`; the pull request body states the same.
- [ ] `pyproject.toml` declares no console script and holds no entry naming a deleted module; `poetry check --lock` passes in `quality-checks7 / Python 3.13 static`.
- [x] `quicken_helper/sidecar/__main__.py` calls `configure_logging()` before serving, uses absolute imports, and keeps `main()` behind `if __name__ == "__main__"`; `tests/test_import_side_effects.py` passes.
- [x] `desktop/main/sidecar-command.ts` and `tests/desktop/main/sidecar-command.test.ts` exist; the test covers the packaged path, development with and without `QUICKEN_HELPER_PYTHON`, an empty-string variable, and the log directory variable; the module meets 85% line and 75% branch in the TypeScript Jest coverage run, with a per-file threshold entry when the toolchain uses a per-file map.
- [ ] The Electron main entry spawns the command returned by `resolveSidecarCommand` with `windowsHide: true`, shown by its existing main-process tests passing in the TypeScript CI job.
- [x] `electron-builder.yml` exists with `win.target: dir`, the `extraResources` sidecar mapping, and output under `artifacts/desktop-build/electron`; `npm run package` runs `electron-builder --win dir --publish never` and the PyInstaller command of DPK-10.
- [ ] `Desktop packaging smoke` passes on the branch head, including the frozen-sidecar handshake with `protocol_version` `1.0` and the presence of `resources/sidecar/quicken-helper-sidecar.exe`, and `Workflow lint` passes with every action pinned to a commit SHA.
- [ ] `desktop-package-smoke` is listed in `needs` of both `CI full run` and `CI Required Gate`, and `CI Required Gate` succeeds on the branch head.
- [ ] `pyinstaller` is in Poetry group `packaging`, `electron-builder` is in npm `devDependencies`, `openpyxl` is a main dependency if it was absent at execution time, and the pull request body lists each with its reason.
- [x] `.dev/potential/2026-12-03-merge-tab-value-based-transaction-lookup.md` has status Declined, a `## Resolution` section mapping each finding, and a checked Next Step noting the decline.
- [x] `docs/README.md` and `docs/developer-tooling.md` describe the desktop interface, development setup, packaging build, and new module paths, with the `viztracer` example using `python -m quicken_helper.sidecar`.
- [x] `CLAUDE.md` `## Architecture` lists `sidecar` and `desktop/` and no `gui_viewers`, `## Toolchain` lists the packaging commands, and `## Trunk and CI` lists `Desktop packaging smoke`.
- [x] The toolchain passes in one clean pass (`poetry run black --check .`, `poetry run ruff check --no-fix`, `poetry run pyright` with 0 errors, the test suite, and the root TypeScript `format`, `lint`, `typecheck`, and `test:unit:coverage` scripts), and no committed file exceeds 800 lines.

## Definition of Done

- [ ] Every acceptance criterion above is verified and checked off per the `acceptance-criteria-tracking` skill.
- [ ] CI evidence for the packaging smoke and the required gate is recorded under `evidence/qa-gates/`.
- [ ] The pull request body lists the dependencies and the Probe intended difference.
