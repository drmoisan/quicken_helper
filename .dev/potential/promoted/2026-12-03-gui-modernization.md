# gui-modernization (Issue #44)

- Date captured: 2026-12-03
- Author: repository owner
- Status: Promoted -> .dev/active/0044-gui-modernization/ (Issue #44)
- Epic manifest: `.dev/epics/gui-modernization/epic.md`
- Integration branch: `epic/gui-modernization-integration`

- Issue: #44
- Issue URL: https://github.com/drmoisan/quicken_helper/issues/44
- Last Updated: 2026-12-03
## Problem / Why

The desktop interface under `quicken_helper/gui_viewers/` is built on Tk. Its Merge tab selects transactions by value, so two value-equal transactions cannot be distinguished, and the Tk modules are difficult to test. The toolkit-independent controllers (`DataSession`, `MatchSession`, `CategoryMatchSession`, `CrossReferenceRegistry`, `TaskRunner`, and the conversion pipeline) are now in place, so the interface can be replaced without changing the domain logic.

## Proposed Behavior

- A Python sidecar exposes load, convert, transaction matching, category matching, and save over newline-delimited JSON-RPC on its standard streams, with progress events and cancellation.
- A React and TypeScript front end, built with Vite, runs in an Electron shell that manages the sidecar process.
- The Convert view and the Merge views reach parity with the Tk Convert and Merge tabs; the Merge views select rows by position.
- The sidecar is packaged with the shell, and the Tk modules are removed.

## Child Features

1. desktop-python-sidecar (wave 0)
2. desktop-frontend-toolchain (wave 0)
3. desktop-electron-shell (wave 1)
4. desktop-convert-view (wave 2)
5. desktop-merge-views (wave 2)
6. desktop-packaging-tk-retirement (wave 3)

## Acceptance Criteria (early draft)

- [ ] Every child feature is merged into the integration branch with green CI.
- [ ] The integration branch merges into `main` with green CI on Windows.
- [ ] Python and TypeScript production files meet the coverage thresholds stated in `CLAUDE.md`.
- [ ] No Tk module remains under `quicken_helper/gui_viewers/`.

## Next Step

- [ ] Promote to GitHub issue (epic)
