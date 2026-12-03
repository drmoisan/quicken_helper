# desktop-electron-shell (Issue #46) — Research

- Feature folder: `.dev/active/0046-desktop-electron-shell/`
- Epic: gui-modernization (`.dev/epics/gui-modernization/epic.md`), wave 1; implements D7, D8, the TypeScript side of D2, and the D10 test scope.
- Upstream (wave 0, not merged in this tree): `.dev/potential/2026-12-03-desktop-python-sidecar.md` (protocol v1, `contracts/sidecar-protocol/v1/`) and `.dev/potential/2026-12-03-desktop-frontend-toolchain.md` (root npm package, `desktop/{shared,renderer}`, Jest, dependency-cruiser, CI job). `package.json`, `.dependency-cruiser.cjs`, the Jest config, `contracts/`, and `desktop/` do not exist in this tree (Glob verified); the plan must read them from the integration branch after wave 0 merges.

## 1. Current State and Constraints

- Rules in scope: `.claude/rules/typescript.md` (ES modules only, no `require`; discriminated unions for state machines; kebab-case files; ESLint `no-restricted-syntax` bans `Date.now`, `setTimeout`, `setInterval`, `Math.random` outside an infrastructure allowlist; `Date`/timers through an injected `Clock`; Jest fake timers), `.claude/rules/typescript-suppressions.md` (single-line `-- <reason>` suppressions only), `.claude/rules/general-unit-test.md` (no temporary files, no external processes, 85% line and 75% branch per file, no production file excluded).
- Python side: `quicken_helper/controllers/task_runner.py` and `quicken_helper/utilities/progress.py` hold `TaskRunner` and `CancellationToken`; the sidecar child wraps them. `docs/README.md` states Poetry creates the in-project `.venv`.
- Not to be edited: `quicken_helper/gui_viewers/merge_tab.py`, `convert_tab.py`, `app.py`, `scaling.py`.

## 2. Electron Facts (verified from official documentation)

- Web preferences (https://www.electronjs.org/docs/latest/api/structures/web-preferences): `contextIsolation` defaults to `true`, `nodeIntegration` to `false`, `sandbox` to `true` since Electron 20; `preload` "should be the absolute file path to the script". D7 still sets all three explicitly so a reviewer and a unit test can assert them.
- Sandboxed preload (https://www.electronjs.org/docs/latest/tutorial/sandbox): `require` loads only `electron` (`contextBridge`, `crashReporter`, `ipcRenderer`, `nativeImage`, `webFrame`, `webUtils`); "No Node.js built-in modules or Node.js globals"; "you will not be able to use CommonJS modules to separate your preload script into multiple files"; split code must be bundled. ESM tutorial (https://www.electronjs.org/docs/latest/tutorial/esm): sandboxed preloads run without an ESM context. Implication: the preload is emitted as one bundled CommonJS file with `electron` external; the source stays ES-module TypeScript.
- contextBridge (https://www.electronjs.org/docs/latest/api/context-bridge): `exposeInMainWorld(apiKey, api)`; functions are proxied, other values copied and frozen; promises supported; prototypes and symbols dropped; thrown errors lose custom properties.
- IPC (https://www.electronjs.org/docs/latest/tutorial/ipc): `ipcRenderer.invoke` pairs with `ipcMain.handle`; errors thrown in a handler reach the renderer with "only the `message` property". Main-to-renderer uses `webContents.send`. Payloads use structured clone.
- Security (https://www.electronjs.org/docs/latest/tutorial/security): validate the `sender` of all IPC messages; do not expose `ipcRenderer` or pass its `event` to renderer callbacks (wrap as `(_event, value) => callback(value)`); CSP header via `session.webRequest.onHeadersReceived` "doesn't work for pages loaded via `file://`", where a `<meta http-equiv="Content-Security-Policy">` tag is used.
- Dialogs (https://www.electronjs.org/docs/latest/api/dialog): `showOpenDialog([window,] options)` resolves `{ canceled, filePaths }`; `showSaveDialog` resolves `{ canceled, filePath }` (empty string when canceled); options `title`, `defaultPath`, `filters`, `properties`.
- App lifecycle (https://www.electronjs.org/docs/latest/api/app): order `before-quit`, windows close, `will-quit`, `quit`; `preventDefault()` in `before-quit` or `will-quit` stops termination; `window-all-closed` is not emitted on an explicit quit; on Windows these events are not emitted on system shutdown or logoff; `app.exit()` skips them. `app.isPackaged` distinguishes development from packaged builds.
- Package facts (https://unpkg.com/electron/package.json, read 2026-12-03): current `electron` is 45.6.0, ships `"types": "electron.d.ts"`, depends on `@types/node` `^24.9.0`, has bins `electron` and `install-electron`, and has no `postinstall` script. The installation tutorial (https://www.electronjs.org/docs/latest/tutorial/installation) states the binary "is downloaded by default the first time you run Electron in development mode". `npm ci` therefore downloads no binary for this version, and `ELECTRON_SKIP_BINARY_DOWNLOAD` (which governed the older postinstall download) has no effect to rely on.
- Jest (https://jestjs.io/docs/jest-object): `jest.mock(name, factory, { virtual: true })` mocks a module that does not exist; `jest.advanceTimersByTimeAsync` runs pending promise callbacks before timers.

## 3. ajv Facts (verified)

- Draft 2020-12 needs the separate class: `import Ajv2020 from "ajv/dist/2020"` (https://github.com/ajv-validator/ajv/blob/master/docs/json-schema.md); drafts cannot be mixed in one instance (https://ajv.js.org/json-schema.html).
- Strict mode is on unless `strict: false`; unknown formats throw at compile time; `strictTypes` defaults to `"log"`; `validateFormats: false` opts out of format validation (https://ajv.js.org/strict-mode.html).
- Since v7 core includes no specification formats; `date-time`, `uri`, and others come from `ajv-formats` (https://ajv.js.org/guide/formats.html).
- `addSchema(schema, key)` and `compile` register schemas by `$id`; `getSchema(id)` retrieves them (https://ajv.js.org/guide/managing-schemas.html). Cross-file `$ref` resolves when every referenced schema is added to the same instance before compile.
- Contract tests read committed files under `contracts/sidecar-protocol/v1/` with `node:fs` `readdirSync`/`readFileSync` from the repository root; no file is written, so the temporary-file prohibition is not engaged.

## 4. Module Decomposition (recommended)

All paths are production sources under `desktop/`; tests mirror under `tests/desktop/` as `*.test.ts`. "Thin" marks host-bound wiring that imports `electron` values and contains no branching beyond construction.

### desktop/shared (no Node or Electron import, per D6)
- `protocol/json-rpc.ts`: JSON-RPC 2.0 envelope types (`JsonRpcRequest`, `JsonRpcSuccess`, `JsonRpcFailure`, `JsonRpcNotification`), pure guards `isResponse`, `isNotification`. Tested with literal inputs.
- `protocol/v1-methods.ts`: `PROTOCOL_VERSION = "1.0"`, a `MethodMap` type mapping each D3 method name to `{ params; result }`, `NotificationMap` for `task.progress` and `task.finished`, and the error code constants of D4. Types are hand-written (D2). If the toolchain child already created protocol types, this feature extends them instead.
- `ipc/channels.ts`: channel name constants and `RENDERER_METHOD_ALLOWLIST` (every D3 method except `system.handshake`, `system.ping`, `system.shutdown`, which the main process owns), with a pure `isAllowedMethod(name): name is RendererMethod`.
- `ipc/bridge-api.ts`: the `QuickenHelperApi` type of `window.quickenHelper` and the `InvokeOutcome` envelope (`{ ok: true; result } | { ok: false; error: { code; message; data? } }`), plus `SidecarStatus` (serializable projection of the lifecycle state).

### desktop/main
- `ndjson-framer.ts` (pure class): `push(chunk: string): string[]` buffers partial lines, splits on `\n`, strips a trailing `\r` (Python text-mode stdout on Windows writes `\r\n`), skips empty lines, and enforces a maximum buffered line length; `encode(message)` returns `JSON.stringify(message) + "\n"`. UTF-8 boundaries are handled by `stdout.setEncoding("utf8")` in the process manager. Tests: split, multi-line, CRLF, oversize.
- `json-rpc-client.ts`: correlates integer request ids in a pending map; `request(method, params, { timeoutMs })` returns `Promise<InvokeOutcome>`; per-request timeout through injected `Timers`; `handleLine(line)` parses, routes responses by id, emits notifications to listeners, logs and drops malformed lines and unknown ids; `rejectAll(reason)` on process exit. Seams: `write(line)`, `Timers`, `Logger`. Tests use a manual fake scheduler.
- `sidecar-lifecycle.ts`: state machine of section 5 over a `SidecarProcessFactory`. Seams: `spawnProcess(command, args, options) => ChildProcessLike` (stdin `Writable`, stdout and stderr `Readable`, `on("exit" | "error")`, `kill()`), `Timers`, `Clock`, `Logger`, `LifecycleConfig`, `onStatus(status)`. Tests build a fake child from `node:stream` `PassThrough` streams and an `EventEmitter`, script sidecar responses by writing NDJSON lines into the fake stdout, and drive time with the fake scheduler.
- `python-command.ts` (pure): `resolveSidecarCommand({ env, platform, appRoot, isPackaged, fileExists })` returns `{ command, args, cwd }` per section 6 decision 5. Packaged resolution is a stub that returns an explicit "not yet packaged" error until child 6.
- `ipc-handlers.ts`: `registerIpcHandlers({ ipcMain, isTrustedSender, client, lifecycle, dialogs })` registers `handle` for invoke, dialog, and status channels; rejects untrusted senders, unknown channels, and methods outside `RENDERER_METHOD_ALLOWLIST` with an `InvokeOutcome` error (code -32601) instead of a thrown error, because thrown errors lose the code. Test seam: a fake `ipcMain` recording `handle` registrations and invoking them with a fake event.
- `notification-forwarder.ts`: subscribes to client notifications and lifecycle status and calls an injected `send(channel, payload)` bound to `webContents.send`; drops sends after the window is destroyed.
- `dialog-adapter.ts`: maps the bridge's `openFile`/`saveFile` options to `dialog.showOpenDialog`/`showSaveDialog` through an injected `DialogPort` and normalizes canceled results to `null`. Tests use a fake port.
- `window-options.ts` (pure): `buildWindowOptions(preloadPath)` with `contextIsolation: true`, `nodeIntegration: false`, `sandbox: true`, `webSecurity: true`; `buildContentSecurityPolicy()` returns the policy string of section 6 decision 3; `isTrustedSender(frameUrl, expectedUrl)`; navigation guard predicate.
- `system-timers.ts` and `system-clock.ts`: the only files in the ESLint determinism allowlist; one-line adapters over global timers and `Date.now`, tested under `jest.useFakeTimers()`.
- `index.ts` (thin): `app.whenReady`, construct the adapters, `new BrowserWindow(buildWindowOptions(...))`, `loadFile`, wire `will-navigate` and `setWindowOpenHandler` to deny, register handlers, start the lifecycle, and on `before-quit` call `preventDefault()` once, await `lifecycle.stop()`, then `app.quit()` again.

### desktop/preload
- `create-bridge.ts` (pure): `createBridge(ipc: { invoke; on; removeListener })` returns `QuickenHelperApi`: `invoke(method, params)`, `onNotification(listener)` and `onStatus(listener)` returning an unsubscribe function, `getStatus()`, `openFile(options)`, `saveFile(options)`. Listeners receive only the payload, never the IPC event. Imports only `shared` and `import type` from `electron`. Tests pass a fake `ipcRenderer`.
- `index.ts` (thin): `contextBridge.exposeInMainWorld("quickenHelper", createBridge(ipcRenderer))`.

### desktop/renderer
- `api/quicken-helper-client.ts`: typed wrapper over `window.quickenHelper` with `MethodMap`-typed `call<M>()`, a `getQuickenHelperApi(globalObject)` accessor that fails fast when the bridge is absent, and narrowing of notification payloads. Tested in `jsdom` with a fake global object.
- `api/sidecar-status-store.ts`: subscribes to `onStatus`, holds the latest `SidecarStatus`, and exposes `subscribe`/`getSnapshot` for `useSyncExternalStore`; a small `SidecarStatusBanner` component renders `starting`, `ready`, `degraded`, `restarting`, and `fatal`. Component test with React Testing Library.

## 5. Lifecycle State Machine (D8)

States (discriminated union on `kind`): `stopped`, `starting { attempt }`, `handshaking { attempt }`, `ready { protocolVersion; sidecarVersion; methods }`, `degraded { missedPings }`, `restarting { attempt; reason }`, `fatal { reason; detail }`, `stopping`.

| From | Event | To |
|---|---|---|
| stopped | `start()` | starting (attempt 1) |
| starting | process spawned | handshaking |
| starting | spawn `error` (for example ENOENT) | restarting, or fatal at the limit |
| handshaking | handshake result with major `1` | ready |
| handshaking | major mismatch or error -32001 | fatal `protocol_version_mismatch` (no restart; send `system.shutdown`, then kill after the kill timeout) |
| handshaking | handshake timeout or exit | restarting, or fatal at the limit |
| ready | ping ok | ready (first ok ping resets the restart counter) |
| ready | ping timeout | degraded (missedPings 1) |
| degraded | ping ok | ready |
| degraded | second consecutive ping timeout | restarting (kill current process) |
| ready, degraded | unexpected exit | restarting, or fatal at the limit |
| restarting | backoff elapsed | starting (attempt n+1) |
| any non-terminal | `stop()` | stopping, then stopped |
| fatal | `stop()` | stopped |

- Restart limit: at most three consecutive restart attempts; the fourth failure enters `fatal`. The counter resets only on the first successful health ping after `ready`, not on handshake success, so a sidecar that handshakes and then crashes at once still reaches `fatal` instead of looping.
- Defaults (in `LifecycleConfig`, documented in the module and the spec): handshake timeout 15000 ms (cold Python start with the package imports on Windows can take several seconds); ping interval 10000 ms; ping timeout 5000 ms; two consecutive missed pings before restart (one slow GC or long synchronous step should not restart); restart backoff 1000 ms times the attempt number; shutdown: send `system.shutdown`, end stdin, wait 3000 ms for exit, then `kill()`; default per-request timeout 30000 ms (long-running methods return `task_id` at once per D3, so 30 s bounds only short calls).
- Pending requests are rejected with a shell error outcome on exit; a `task.finished` for a lost task never arrives, so the renderer treats the `restarting` status as cancellation of in-flight tasks.
- stderr lines are forwarded to the logger only (D1).

## 6. Open Design Choices and Recommended Resolutions

1. Error transport over IPC: return an `InvokeOutcome` envelope rather than throwing, because Electron passes only `message` for thrown errors and the JSON-RPC `code` must reach the renderer.
2. Status surface: add `getStatus()` and `onStatus(listener)` to `window.quickenHelper` (still one object, D7) rather than injecting a fake protocol notification, so protocol notification types stay schema-pinned.
3. CSP: the shell always loads the built renderer with `loadFile`, so the policy is a `<meta http-equiv>` tag in the renderer `index.html` (header injection does not apply to `file://`): `default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'`. `buildContentSecurityPolicy()` holds the string and a test asserts the `index.html` meta value equals it. Loading the Vite dev server in the shell is deferred, because the dev preamble needs a relaxed policy.
4. Build of main and preload: Vite library builds (already approved by the toolchain child) emitting CommonJS `main.cjs` and `preload.cjs` with `electron` and Node built-ins external; the preload bundle satisfies the sandbox single-file rule. Root `package.json` `main` points at the built `main.cjs`. No new bundler dependency.
5. `QUICKEN_HELPER_PYTHON` default: when unset in development, use the Poetry in-project interpreter `<appRoot>/.venv/Scripts/python.exe` on Windows (`.venv/bin/python` elsewhere) when it exists, else `python` on `PATH`; args `["-m", "quicken_helper.sidecar"]`, `cwd` = app root, `windowsHide: true`, `shell: false`. Reason: the in-project venv has the package and its dependencies installed; a bare `python` often does not.
6. Sender validation: `isTrustedSender` requires the sender to be the main window's `webContents` and the frame URL to equal the loaded `index.html` file URL.
7. Electron type usage outside `index.ts`: `import type` only; a dependency-cruiser rule forbids non-type-only imports of `electron` from any `desktop/main` or `desktop/preload` file other than `index.ts` (`dependencyTypesNot: ["type-only"]`, which requires `tsPreCompilationDeps` not `false`). The plan verifies the rule with a deliberate-violation check.
8. Mocking `electron` in Jest: not needed, because only the excluded-from-logic `index.ts` files import it. The two thin `index.ts` files are tested with `jest.mock("electron", factory)` (the package exists, so `virtual` is unnecessary; its Node entry exports a path string, so an unmocked import is useless in tests).
9. `ajv-formats`: add it only if the merged schemas use the `format` keyword (check with a search of `contracts/sidecar-protocol/v1/` at plan time); otherwise keep `strict: true` with no formats. If added, state it in the pull request body per the epic constraint.
10. Type-to-schema pinning: for every method and notification, a test builds a typed fixture (`const p: MethodMap["session.load_qif"]["params"] = ...`) and validates it with ajv; a set-equality test checks the `MethodMap` keys against the method schema files and `RENDERER_METHOD_ALLOWLIST` against `MethodMap` minus `system.*`; every file under `examples/` validates against its schema.
11. Test timers: unit tests inject a manual fake scheduler implementing `Timers`; `system-timers.ts` alone is tested under `jest.useFakeTimers()`. This keeps tests free of the banned globals.

## 7. Files This Feature Edits Upstream

- `package.json`: devDependencies `electron`, `ajv` (and conditionally `ajv-formats`); scripts `build:desktop`, `desktop:start`; `main` field.
- `.dependency-cruiser.cjs`: the electron type-only rule of decision 7.
- Jest config (from the toolchain child): one explicit per-file `coverageThreshold` entry (lines 85, branches 75) per new production file. Jest checks glob keys per matched file and errors when a path key matches no file (https://jestjs.io/docs/configuration), so explicit path keys also catch renames. Type-only files (`json-rpc.ts` types, `v1-methods.ts`, `bridge-api.ts`) are omitted only if they contain no executable code; the constants and guards above are executable, so those files keep entries.
- ESLint config: add `system-timers.ts` and `system-clock.ts` to the determinism allowlist.
- `desktop/renderer/index.html`: CSP meta tag; `desktop/shared/`: protocol types and channel constants.

## 8. Requirements Mapping

- AC lifecycle tests: `tests/desktop/main/sidecar-lifecycle.test.ts` with a `PassThrough` fake child cover start, handshake success, major mismatch, error -32001, handshake timeout, two missed pings, restart limit, counter reset, and shutdown with and without a clean exit.
- AC preload and allowlist: `create-bridge.test.ts` asserts the exposed key set; `preload/index.test.ts` asserts one `exposeInMainWorld("quickenHelper", ...)` call; `ipc-handlers.test.ts` asserts rejection of a non-allowlisted method, an unknown channel, and an untrusted sender.
- AC contract tests: `tests/desktop/contracts/protocol-v1.contract.test.ts` per decision 10.
- AC boundaries and coverage: sections 6.7 and 7.
- No numeric population is proposed for a `spec.md` criterion; "three consecutive attempts" is the epic constant of D8, not a derived count, so no numeric derivation record is required.

## 9. Risks and CI-Only Failure Classes

- Binary download: with Electron 45 `npm ci` downloads no binary and no test launches Electron, so the TypeScript CI job needs no binary. If a lower Electron major with a postinstall download is pinned, set `ELECTRON_SKIP_BINARY_DOWNLOAD=1` in the job. The orchestrator confirms the pinned major at plan time.
- `@types/node`: `electron` depends on `@types/node ^24.9.0` while D6 targets Node 22 LTS; a root `@types/node` pin at 22 can produce two copies and conflicting globals. Pin the root `@types/node` compatible with the electron dependency or confirm `npm ls @types/node` shows one copy.
- Windows paths: build `appRoot`, venv, and preload paths with `node:path` in `python-command.ts`; tests pass `platform` explicitly and use `path.win32`/`path.posix` so they pass on any runner. No drive-letter literal is compared with `path.isAbsolute` under the host platform.
- Line endings: `.gitattributes` normalizes to LF; CRLF framer tests build `\r\n` in string literals rather than committed fixtures.
- Contract tests depend on `contracts/` from the sidecar child; the feature branch must contain the wave 0 merge before the plan's contract task.
- Windows shutdown or logoff emits no `before-quit`; the sidecar then sees stdin EOF when the parent dies. The sidecar child's reader should exit on EOF (cross-child note, not a change here).

## Automation Feasibility

No step needs human interaction. `electron` and `ajv` are owner-authorized development dependencies; `ajv-formats`, if needed, is a development dependency stated in the pull request body per the epic constraint. No test launches Electron or opens a display, and no step needs the Electron binary.

## Rejected Alternatives

- Throwing errors from `ipcMain.handle`: loses the JSON-RPC code.
- Unsandboxed ESM preload: contradicts D7 `sandbox: true`.
- Header-only CSP through `onHeadersReceived`: does not apply to `file://` pages.
- Code generation of protocol types from schema: rejected by D2.

## Pre-Mortem

- Review checklists: a reviewer flags a suppression without `-- <reason>`, a `require` in source, or a banned timer global outside the allowlist; mitigation: the plan restricts timers to `system-timers.ts` and `system-clock.ts` and lists the allowlist edit as a task.
- Coverage: a new file without its own `coverageThreshold` entry, or branch coverage under 75% in `sidecar-lifecycle.ts`; mitigation: one task adds explicit per-file entries, and the lifecycle tests enumerate every row of the transition table.
- Mirror parity: not applicable; the feature edits no mirrored harness file and no fact stated in the execution-environment brief (the TypeScript CI job belongs to the toolchain child).
- File size: `sidecar-lifecycle.ts` and its test can approach 500 lines; mitigation: keep the JSON-RPC client and framer separate and split lifecycle tests by concern (handshake, health, restart, shutdown).
- Test isolation: shared fake streams or listeners leak between tests; mitigation: build fakes per test and call `jest.resetAllMocks()` in `afterEach`; no temporary files, contract tests only read committed files.
- CI-only behavior: Windows-only path assumptions, CRLF fixtures, an `@types/node` duplicate, or an Electron postinstall download; mitigation per section 9.
- Evidence: gate artifacts written outside `.dev/active/0046-desktop-electron-shell/evidence/<kind>/` or with composed timestamps; mitigation: the plan names canonical evidence paths and clock-read stamps.
