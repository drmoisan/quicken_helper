# `desktop-electron-shell` — User Story

- Issue: #46
- Owner: drmoisan
- Status: Draft
- Last Updated: 2026-12-03

## Story Statement

- As a desktop user, I want the application to start the Python sidecar on launch and show its status, so that I know when the Convert and Merge workflows are available and when the sidecar has failed.
- As a renderer developer, I want a typed `window.quickenHelper` bridge with a typed client over it, so that I can call v1 protocol methods, receive progress notifications, and open file dialogs without access to Node or Electron.

## Problem / Why

The React renderer needs a desktop host that starts and supervises the Python sidecar and passes protocol messages between the renderer and the sidecar without exposing Node or Electron to the renderer. The design is stated in `.dev/active/0046-desktop-electron-shell/spec.md` and follows epic decisions D7 and D8 of `.dev/epics/gui-modernization/epic.md`.

## Personas & Scenarios

- Persona: Desktop user
  - Reconciles Quicken (QIF) and Excel data on a Windows workstation.
  - Cares that the application starts reliably and that a failure is reported rather than silent.
  - Has no access to the sidecar console and does not configure Python by hand.
  - Goal: open the application and start a Convert or Merge workflow; frustration: an interface that waits indefinitely with no explanation.
- Persona: Renderer developer
  - Builds the Convert and Merge views (desktop-convert-view, desktop-merge-views) in React and TypeScript.
  - Cares about typed method parameters and results, stable error codes, and testability in `jsdom`.
  - Constrained by the sandboxed renderer: no Node, Electron, or file-system access.
  - Goal: call protocol methods through one typed object; frustration: untyped messages and errors that lose their codes.
- Scenario: Application start and sidecar failure
  - The desktop user starts the application with `npm run desktop:start` in development.
  - The shell resolves the Python interpreter (`QUICKEN_HELPER_PYTHON`, otherwise the in-project `.venv` interpreter, otherwise `python`) and starts `python -m quicken_helper.sidecar`.
  - The status banner shows `starting`, then `ready` after a successful handshake.
  - If the sidecar exits, the banner shows `restarting`; in-flight tasks are treated as cancelled. After the restart limit is reached, the banner shows `fatal` with the reason.
  - If the sidecar reports an incompatible protocol major version, the banner shows `fatal` without restart attempts.
  - When the user quits, the shell asks the sidecar to shut down and ends the process after a timeout.
- Scenario: Renderer developer calls a method
  - The developer obtains the client with `getQuickenHelperApi(window)` and calls `call("session.load_qif", params)`.
  - The result is an `InvokeOutcome`: `{ ok: true, result: { task_id } }`, or `{ ok: false, error }` with a D4 code.
  - The developer subscribes with `onNotification` to receive `task.progress` and `task.finished` for the task.
  - A call to a method outside the renderer allowlist, such as `system.shutdown`, returns an error outcome with code -32601.
  - The developer uses `openFile` and `saveFile` to choose paths; a canceled dialog returns `null`.

## Acceptance Criteria

- [ ] On start, the status banner shows `starting` and then `ready` after a successful handshake, as shown by lifecycle and banner tests.
- [ ] After repeated unexpected sidecar exits, the banner shows `restarting` and then `fatal` with reason `restart_limit_reached` once the D8 restart limit is reached.
- [ ] A sidecar with an incompatible protocol major version produces `fatal` with reason `protocol_version_mismatch` and no restart attempt.
- [ ] On quit, the shell sends `system.shutdown` and ends a sidecar that does not exit within the kill timeout.
- [ ] The renderer sees only `window.quickenHelper`, with `invoke`, `onNotification`, `onStatus`, `getStatus`, `openFile`, and `saveFile`, and no Node or Electron object.
- [ ] A renderer call to a method outside the allowlist returns an `InvokeOutcome` error with code -32601 instead of reaching the sidecar.
- [ ] The typed renderer client fails fast with a clear error when `window.quickenHelper` is absent.
- [ ] The renderer receives `task.progress` and `task.finished` notifications through `onNotification` and status changes through `onStatus`.
- [ ] A canceled file dialog returns `null` to the renderer.

## Non-Goals

- Convert and Merge views (desktop-convert-view, desktop-merge-views).
- Packaging, the frozen sidecar, and Tk retirement (desktop-packaging-tk-retirement); in a packaged build the shell reports `fatal` with reason `sidecar_not_packaged` until that child lands.
- Loading the Vite development server inside the shell.
- Multi-window support, auto-update, code signing, and any network transport.
- Any display-bound end-to-end test (D10).
- Any change to `quicken_helper/gui_viewers/merge_tab.py`, `convert_tab.py`, `app.py`, or `scaling.py`.
