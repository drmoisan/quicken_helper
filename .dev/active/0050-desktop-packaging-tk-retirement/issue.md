# desktop-packaging-tk-retirement (Issue #50)

- Date captured: 2026-12-03
- Author: repository owner
- Status: Promoted -> .dev/active/0050-desktop-packaging-tk-retirement/ (Issue #50)
- Epic: gui-modernization (`.dev/epics/gui-modernization/epic.md`), wave 3, complexity C3
- Depends on: desktop-python-sidecar, desktop-convert-view, desktop-merge-views

- Issue: #50
- Issue URL: https://github.com/drmoisan/quicken_helper/issues/50
- Last Updated: 2026-12-03
- Work Mode: full-feature

## Problem / Why

Once the Convert and Merge views reach parity, the Tk interface is redundant, and the desktop application has no packaged build that bundles the sidecar.

## Proposed Behavior

- Package the sidecar with PyInstaller (one-folder build) and the shell with `electron-builder` for Windows, the sidecar shipped as an extra resource and located by the shell in packaged mode (epic decision D12); a packaging smoke build runs in CI on `windows-latest`.
- Replace the Tk application entry point with the desktop entry point.
- Delete the Tk modules under `quicken_helper/gui_viewers/` (`app.py`, `convert_tab.py`, `merge_tab.py`, `scaling.py`, `probe_tab.py`, `category_popout.py`, `tk_protocols.py`, `message_box_api.py`, and Tk exports of `__init__.py`) and their tests.
- Relocate the toolkit-independent `helpers.py` and `csv_profiles.py` into non-GUI packages, with their tests moved to the mirrored location and all importers updated.
- Remove the `config/file-size-baseline.json` entries for the deleted files, close or decline the superseded potential entry `.dev/potential/2026-12-03-merge-tab-value-based-transaction-lookup.md`, and update `docs/` for the new interface, development setup, and build.

## Acceptance Criteria (early draft)

- [ ] No module under `quicken_helper/` imports `tkinter`.
- [ ] The relocated modules keep their behavior, shown by their moved tests.
- [ ] The packaging smoke build succeeds in CI on `windows-latest`.
- [ ] `config/file-size-baseline.json` lists no deleted file.
- [ ] Python and TypeScript production files meet the coverage thresholds stated in `CLAUDE.md`.

## Constraints & Risks

- `pyinstaller` and `electron-builder` are added as development dependencies and stated in the pull request body.

## Next Step

- [ ] Promote to GitHub issue (feature)
