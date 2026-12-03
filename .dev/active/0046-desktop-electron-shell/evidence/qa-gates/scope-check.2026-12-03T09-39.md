# Scope Check

Timestamp: 2026-12-03T09-39
Command: git diff --name-status BASE; git status --porcelain --untracked-files=all; git diff --name-only BASE -- quicken_helper pyproject.toml poetry.lock; Grep of `desktop/` for `setTimeout|setInterval|Date\.now|Math\.random`; Grep of `tests/desktop/` for `tmpdir|mkdtemp|writeFile|setTimeout|BrowserWindow\(|node:child_process`; Grep of `tests/desktop/` for `useFakeTimers|jest\.mock\("electron"`; Grep of `desktop/` for `from "electron"`; Grep for personal names and host paths; Grep for suppressions; logical line counts (SCRATCH/line-counts.cjs)
EXIT_CODE: 0
Output Summary: BASE is `9168b6d15f647ae19904dc9e2b4b0d12f832f307` (`git merge-base origin/epic/gui-modernization-integration HEAD`). The change set is limited to the desktop shell, its tests, the TypeScript toolchain configuration, and the feature folder. No Python, `pyproject.toml`, or `poetry.lock` change; the four Tk modules are untouched. Every determinism, isolation, and boundary check passes.

## Tracked changes (`git diff --name-status BASE`)

```
M	.dependency-cruiser.cjs
M	.dev/active/0046-desktop-electron-shell/plan.2026-12-03T01-04.md
M	desktop/renderer/app.tsx
M	desktop/renderer/index.html
M	eslint.config.mjs
M	jest.config.cjs
M	package-lock.json
M	package.json
M	tsconfig.json
```

## Untracked additions (`git status --porcelain`)

- Production: 22 files under `desktop/main/` (14), `desktop/preload/` (2), `desktop/renderer/api/` (2), `desktop/renderer/components/` (1), `desktop/shared/ipc/` (2), `desktop/shared/protocol/` (2) — listed in the line-count table below; plus `vite.desktop.config.ts`.
- Tests: 28 test files and 7 support files under `tests/desktop/`.
- Evidence: 31 files under `.dev/active/0046-desktop-electron-shell/evidence/` (baseline, other, qa-gates).
- No `dist/` path (ignored by `/dist/`), no `artifacts/` path, no scratch file.

## Python and Tk scope

`git diff --name-only BASE -- quicken_helper pyproject.toml poetry.lock`: no output. `quicken_helper/gui_viewers/merge_tab.py`, `convert_tab.py`, `app.py`, and `scaling.py` are not modified.

## Determinism (decision 11, AC-15)

Grep of `desktop/` for `setTimeout`, `setInterval`, `Date.now`, `Math.random` — two matches, both in the allowlisted adapters:

```
desktop/main/system-clock.ts:4:export const systemClock: Clock = { now: () => new Date(Date.now()) };
desktop/main/system-timers.ts:6:    const handle = setTimeout(callback, delayMs);
```

## Test isolation (D10)

Grep of `tests/desktop/` for `tmpdir`, `mkdtemp`, `writeFile`, `setTimeout`, `BrowserWindow(`, `node:child_process`: two matches, neither outside `jest.mock(`:

```
tests/desktop/main/index.test.ts:29:/** The observable state behind the mocked `electron` and `node:child_process` modules. */   (doc comment)
tests/desktop/main/index.test.ts:130:jest.mock("node:child_process", () => ({
```

No test writes a file, creates a temporary directory, waits on a real timer, constructs a real `BrowserWindow`, or spawns a process.

## Fake timers and Electron mocks (decisions 11 and 8)

```
tests/desktop/main/index.test.ts:129:jest.mock("electron", () => mockElectronModule());
tests/desktop/main/index.test.ts:168:    jest.useFakeTimers();
tests/desktop/main/system-clock.test.ts:5:    jest.useFakeTimers();
tests/desktop/main/system-timers.test.ts:5:    jest.useFakeTimers();
tests/desktop/preload/index.test.ts:8:jest.mock("electron", () => ({
```

The other time-dependent tests (JSON-RPC client, lifecycle, handlers) inject the `FakeScheduler` implementation of the `Timers` port.

## Electron value imports outside the entry files (decision 7)

Grep of `desktop/` for `from "electron"`:

```
desktop/main/index.ts:11:import { app, BrowserWindow, dialog, ipcMain } from "electron";        (entry file)
desktop/main/window-options.ts:1:import type { BrowserWindowConstructorOptions } from "electron";  (type-only)
desktop/preload/index.ts:5:import { contextBridge, ipcRenderer } from "electron";               (entry file)
```

No value import from `electron` outside `desktop/main/index.ts` and `desktop/preload/index.ts`; dependency-cruiser rule `electron-value-import-outside-entry` reports 0 violations.

## Personal names and host paths

Grep of the changed code, configuration, and feature folder for personal names and absolute host paths: no match.

## Suppressions

Six single-line, single-rule suppressions, all in tests, each with a `-- <reason>`: four `security/detect-non-literal-fs-filename` (reads of the committed `package.json`, `index.html`, and contract files, and the listing of a fixed contract subfolder), and two `@typescript-eslint/only-throw-error` (tests of collaborators that throw a non-Error value). No production suppression, no `@ts-ignore`, `@ts-nocheck`, or `@ts-expect-error`.

## Logical line counts (new or modified files)

Every file is below the 500-line guidance tier; the largest production file is `desktop/main/sidecar-lifecycle.ts` (466) and the largest test file is `tests/desktop/contracts/protocol-v1.contract.test.ts` (376). `package-lock.json` (generated lockfile, 10,866 lines) is outside the file-size tiers.

| File | Lines |
|---|---|
| `.dependency-cruiser.cjs` | 109 |
| `desktop/main/console-logger.ts` | 56 |
| `desktop/main/dialog-adapter.ts` | 89 |
| `desktop/main/index.ts` | 91 |
| `desktop/main/ipc-handlers.ts` | 134 |
| `desktop/main/json-rpc-client.ts` | 225 |
| `desktop/main/lifecycle-status.ts` | 139 |
| `desktop/main/ndjson-framer.ts` | 107 |
| `desktop/main/notification-forwarder.ts` | 57 |
| `desktop/main/ports.ts` | 137 |
| `desktop/main/python-command.ts` | 61 |
| `desktop/main/sidecar-lifecycle.ts` | 466 |
| `desktop/main/system-clock.ts` | 4 |
| `desktop/main/system-timers.ts` | 13 |
| `desktop/main/window-options.ts` | 106 |
| `desktop/preload/create-bridge.ts` | 164 |
| `desktop/preload/index.ts` | 9 |
| `desktop/renderer/api/quicken-helper-client.ts` | 136 |
| `desktop/renderer/api/sidecar-status-store.ts` | 83 |
| `desktop/renderer/app.tsx` | 57 |
| `desktop/renderer/components/sidecar-status-banner.tsx` | 62 |
| `desktop/renderer/index.html` | 16 |
| `desktop/shared/ipc/bridge-api.ts` | 99 |
| `desktop/shared/ipc/channels.ts` | 46 |
| `desktop/shared/protocol/json-rpc.ts` | 100 |
| `desktop/shared/protocol/v1-methods.ts` | 277 |
| `eslint.config.mjs` | 121 |
| `jest.config.cjs` | 124 |
| `package.json` | 54 |
| `tsconfig.json` | 26 |
| `vite.desktop.config.ts` | 37 |
| `tests/desktop/contracts/package-desktop-entry.contract.test.ts` | 74 |
| `tests/desktop/contracts/protocol-v1.contract.test.ts` | 376 |
| `tests/desktop/main/console-logger.test.ts` | 97 |
| `tests/desktop/main/dialog-adapter.test.ts` | 108 |
| `tests/desktop/main/index.test.ts` | 321 |
| `tests/desktop/main/ipc-handlers.dialogs.test.ts` | 137 |
| `tests/desktop/main/ipc-handlers.test.ts` | 346 |
| `tests/desktop/main/json-rpc-client.test.ts` | 305 |
| `tests/desktop/main/lifecycle-status.test.ts` | 75 |
| `tests/desktop/main/ndjson-framer.test.ts` | 124 |
| `tests/desktop/main/notification-forwarder.test.ts` | 94 |
| `tests/desktop/main/python-command.test.ts` | 130 |
| `tests/desktop/main/sidecar-lifecycle.handshake.test.ts` | 365 |
| `tests/desktop/main/sidecar-lifecycle.health.test.ts` | 195 |
| `tests/desktop/main/sidecar-lifecycle.restart.test.ts` | 247 |
| `tests/desktop/main/sidecar-lifecycle.shutdown.test.ts` | 284 |
| `tests/desktop/main/system-clock.test.ts` | 36 |
| `tests/desktop/main/system-timers.test.ts` | 40 |
| `tests/desktop/main/window-options.test.ts` | 137 |
| `tests/desktop/preload/create-bridge.test.ts` | 284 |
| `tests/desktop/preload/index.test.ts` | 44 |
| `tests/desktop/renderer/api/quicken-helper-client.test.ts` | 127 |
| `tests/desktop/renderer/api/sidecar-status-store.test.ts` | 120 |
| `tests/desktop/renderer/app.status-banner.test.tsx` | 86 |
| `tests/desktop/renderer/components/sidecar-status-banner.test.tsx` | 152 |
| `tests/desktop/shared/ipc/channels.test.ts` | 70 |
| `tests/desktop/shared/protocol/json-rpc.test.ts` | 95 |
| `tests/desktop/shared/protocol/v1-methods.test.ts` | 101 |
| `tests/desktop/support/fake-child-process.ts` | 109 |
| `tests/desktop/support/fake-ipc-main.ts` | 47 |
| `tests/desktop/support/fake-ipc-renderer.ts` | 54 |
| `tests/desktop/support/fake-quicken-helper-api.ts` | 57 |
| `tests/desktop/support/fake-scheduler.ts` | 111 |
| `tests/desktop/support/ipc-handlers-harness.ts` | 72 |
| `tests/desktop/support/lifecycle-harness.ts` | 129 |
