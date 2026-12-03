# `desktop-packaging-tk-retirement` — User Story

- Issue: #50
- Owner: drmoisan
- Status: Draft
- Last Updated: 2026-12-03

## Story Statement

- As a Windows user of quicken_helper, I want a packaged desktop application that includes the Python sidecar, so that I can convert and merge files without starting Python or Tk by hand.
- As a maintainer, I want the Tk interface removed and its reusable helpers relocated, so that one user interface is maintained, tested, and documented.
- As a maintainer, I want CI to build the package on `windows-latest`, so that a packaging regression is detected before merge.

## Problem / Why

Once the Convert and Merge views reach parity, the Tk interface is redundant, and the desktop application has no packaged build that bundles the sidecar.

## Personas & Scenarios

- Persona: Windows end user
  - Reconciles Quicken data against Excel workbooks.
  - Cares about a single application that starts reliably and finds its own components.
  - Has no Python development environment.
- Persona: maintainer
  - Owns the Python package, the TypeScript workspace, and CI.
  - Cares about green required checks, coverage thresholds, and accurate documentation.
- Scenario: packaged use
  - The user runs the executable from the unpacked build directory.
  - The shell detects packaged mode, starts `resources/sidecar/quicken-helper-sidecar.exe`, and completes the handshake.
  - Logs are written to the Electron logs directory, not inside the application folder.
  - The user performs Convert and Merge work in the desktop views.
- Scenario: development
  - The maintainer runs `poetry install` and `npm ci`, sets `QUICKEN_HELPER_PYTHON` when the default interpreter is not suitable, and runs the start script.
  - The shell starts `python -m quicken_helper.sidecar`.
- Scenario: QDX diagnosis
  - The maintainer needs the former Probe tab output and runs `python -m quicken_helper.legacy.qdx_probe --qdx <file>`.

## Acceptance Criteria

- [ ] No module under `quicken_helper/` imports `tkinter`.
- [ ] The relocated modules keep their behavior, shown by their moved tests.
- [ ] The packaging smoke build succeeds in CI on `windows-latest`.
- [ ] `config/file-size-baseline.json` lists no deleted file.
- [ ] Python and TypeScript production files meet the coverage thresholds stated in `CLAUDE.md`.
- [ ] Before deletion, the parity check of spec decision DPK-1 is recorded under the feature `evidence/` folder with every listed Tk behavior mapped to a parity row or an intended difference; a gap halts execution with `premise_falsified`.
- [ ] `quicken_helper/gui_viewers/` and `tests/gui_viewers/` do not exist, and `git grep -n -E "gui_viewers|tkinter" -- quicken_helper tests pyproject.toml config .github CLAUDE.md docs/README.md docs/developer-tooling.md` returns no match.
- [ ] `quicken_helper/controllers/transaction_filters.py` and `quicken_helper/utilities/csv_profiles.py` exist with tests at `tests/controllers/test_transaction_filters.py` and `tests/utilities/test_csv_profiles.py`, each file at or above 85% line and 75% branch coverage in the final-QA coverage run.
- [ ] `conversion_pipeline.py` and `io_service.py` import from the new locations, and `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest` passes with every test under `tests/controllers/`.
- [ ] The display and probe helpers of spec decision DPK-4 are absent from the repository, confirmed by `git grep -n -E "fmt_excel_row|decode_best_effort|TextWidgetProtocol" -- quicken_helper tests` returning no match.
- [ ] `docs/README.md` records the Probe tab as an intended difference and documents `python -m quicken_helper.legacy.qdx_probe`; the pull request body states the same.
- [ ] `pyproject.toml` declares no console script and holds no entry naming a deleted module; `poetry check --lock` passes in `quality-checks7 / Python 3.13 static`.
- [ ] `quicken_helper/sidecar/__main__.py` calls `configure_logging()` before serving, uses absolute imports, and keeps `main()` behind `if __name__ == "__main__"`; `tests/test_import_side_effects.py` passes.
- [ ] `desktop/main/sidecar-command.ts` and `tests/desktop/main/sidecar-command.test.ts` exist; the test covers the packaged path, development with and without `QUICKEN_HELPER_PYTHON`, an empty-string variable, and the log directory variable; the module meets 85% line and 75% branch in the TypeScript Jest coverage run, with a per-file threshold entry when the toolchain uses a per-file map.
- [ ] The Electron main entry spawns the command returned by `resolveSidecarCommand` with `windowsHide: true`, shown by its existing main-process tests passing in the TypeScript CI job.
- [ ] `electron-builder.yml` exists with `win.target: dir`, the `extraResources` sidecar mapping, and output under `artifacts/desktop-build/electron`; `npm run package` runs `electron-builder --win dir --publish never` and the PyInstaller command of spec decision DPK-10.
- [ ] `Desktop packaging smoke` passes on the branch head, including the frozen-sidecar handshake with `protocol_version` `1.0` and the presence of `resources/sidecar/quicken-helper-sidecar.exe`, and `Workflow lint` passes with every action pinned to a commit SHA.
- [ ] `desktop-package-smoke` is listed in `needs` of both `CI full run` and `CI Required Gate`, and `CI Required Gate` succeeds on the branch head.
- [ ] `pyinstaller` is in Poetry group `packaging`, `electron-builder` is in npm `devDependencies`, `openpyxl` is a main dependency if it was absent at execution time, and the pull request body lists each with its reason.
- [ ] `.dev/potential/2026-12-03-merge-tab-value-based-transaction-lookup.md` has status Declined, a `## Resolution` section mapping each finding, and a checked Next Step noting the decline.
- [ ] `docs/README.md` and `docs/developer-tooling.md` describe the desktop interface, development setup, packaging build, and new module paths, with the `viztracer` example using `python -m quicken_helper.sidecar`.
- [ ] `CLAUDE.md` `## Architecture` lists `sidecar` and `desktop/` and no `gui_viewers`, `## Toolchain` lists the packaging commands, and `## Trunk and CI` lists `Desktop packaging smoke`.
- [ ] The toolchain passes in one clean pass (`poetry run black --check .`, `poetry run ruff check --no-fix`, `poetry run pyright` with 0 errors, the test suite, and the root TypeScript `format`, `lint`, `typecheck`, and `test:unit:coverage` scripts), and no committed file exceeds 800 lines.

## Non-Goals

- Installer targets (NSIS, MSI), code signing, auto-update, and publishing.
- A Probe view or a probe protocol method in the desktop application.
- A Python console script.
- Persistence of pairings across a reload of the same files (epic decision D9).
