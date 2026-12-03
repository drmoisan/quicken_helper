# desktop-convert-view (Issue #48)

- Date captured: 2026-12-03
- Author: repository owner
- Status: Promoted -> .dev/active/0048-desktop-convert-view/ (Issue #48)
- Epic: gui-modernization (`.dev/epics/gui-modernization/epic.md`), wave 2, complexity C2
- Depends on: desktop-python-sidecar (`convert.run`, `task.*`), desktop-electron-shell (preload bridge and API client)

- Issue: #48
- Issue URL: https://github.com/drmoisan/quicken_helper/issues/48
- Last Updated: 2026-12-03
- Work Mode: full-feature

## Problem / Why

The Tk Convert tab (`quicken_helper/gui_viewers/convert_tab.py`) is the only interface to the QIF and QFX conversion flow. The new interface needs an equivalent view.

## Proposed Behavior

- A React Convert view under `desktop/renderer/` at parity with the Tk Convert tab: input and output file selection through the bridge dialogs, the conversion options the tab offers (including CSV profiles), progress display from `task.progress`, cancellation through `task.cancel`, and success and error reporting from `task.finished`.
- Input validation at parity with the Tk tab, including the empty input path guard of issue #28.
- The view calls only the renderer API client of the shell child; it never imports `electron` or Node modules.

## Acceptance Criteria (early draft)

- [ ] Component tests in `jsdom` with a fake API client cover selection, option changes, start, progress, cancel, success, and each error code the view handles.
- [ ] A parity table in the spec maps every Tk Convert tab control and behavior to the view, with documented intentional differences.
- [ ] New TypeScript production files meet the coverage thresholds stated in `CLAUDE.md`.
- [ ] The Tk interface and its tests are unchanged and pass.

## Next Step

- [ ] Promote to GitHub issue (feature)
