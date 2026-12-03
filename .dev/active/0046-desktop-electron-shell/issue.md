# desktop-electron-shell (Issue #46)

- Date captured: 2026-12-03
- Author: repository owner
- Status: Promoted -> .dev/active/0046-desktop-electron-shell/ (Issue #46)
- Epic: gui-modernization (`.dev/epics/gui-modernization/epic.md`), wave 1, complexity C3
- Depends on: desktop-python-sidecar (protocol v1), desktop-frontend-toolchain (workspace and CI)

- Issue: #46
- Issue URL: https://github.com/drmoisan/quicken_helper/issues/46
- Last Updated: 2026-12-03
- Work Mode: full-feature

## Problem / Why

The React renderer needs a desktop host that starts and supervises the Python sidecar and passes protocol messages between the renderer and the sidecar without exposing Node or Electron to the renderer.

## Proposed Behavior

- An Electron main process under `desktop/main/` whose entry file is thin wiring over testable modules: sidecar process manager, newline-delimited JSON-RPC client, IPC handlers with a channel and method allowlist, and file dialog adapter.
- Sidecar lifecycle of epic decision D8: start, handshake with protocol version check, health ping, bounded restart (three consecutive attempts), graceful shutdown with a kill timeout; injected clock and timers.
- A preload bridge under `desktop/preload/` with context isolation exposing the typed `window.quickenHelper` object of epic decision D7.
- A renderer-side typed API client under `desktop/renderer/` that wraps `window.quickenHelper` and surfaces the sidecar status.
- Contract tests that validate the TypeScript protocol types and requests against `contracts/sidecar-protocol/v1/` with `ajv`.

## Acceptance Criteria (early draft)

- [ ] Lifecycle tests with injected `child_process` fakes and Jest fake timers cover start, handshake success and mismatch, health failure, restart limit, and shutdown.
- [ ] The preload exposes only `window.quickenHelper`; IPC handlers reject a method outside the allowlist.
- [ ] Contract tests validate every v1 example message on the TypeScript side.
- [ ] `dependency-cruiser` boundary rules pass.
- [ ] New TypeScript production files meet the coverage thresholds stated in `CLAUDE.md`; host-bound entry files are thin wiring.

## Constraints & Risks

- `electron` and `ajv` are added as development dependencies and stated in the pull request body.
- No display-bound end-to-end test (epic decision D10).

## Next Step

- [ ] Promote to GitHub issue (feature)
