# desktop-electron-shell — Spec

- **Issue:** #46
- **Parent (optional):** epic gui-modernization (epic issue #44), wave 1, complexity C3
- **Owner:** drmoisan
- **Last Updated:** 2026-12-03
- **Status:** Draft
- **Version:** 0.3

## Overview

The React renderer needs a desktop host that starts and supervises the Python sidecar and passes protocol messages between the renderer and the sidecar without exposing Node or Electron to the renderer. This feature implements epic decisions D7 (Electron security) and D8 (sidecar lifecycle), the TypeScript side of D2 (hand-written protocol types pinned to the schemas by `ajv` contract tests), and follows D6 (TypeScript layout) and D10 (testing scope) of `.dev/epics/gui-modernization/epic.md`. The design source is `.dev/active/0046-desktop-electron-shell/research/research.2026-12-03T06-10.md`.

### Upstream Contracts

This feature runs after both wave 0 children merge into the integration branch `epic/gui-modernization-integration`; the feature branch is cut from that branch after the merges.

- **desktop-python-sidecar** (`.dev/potential/2026-12-03-desktop-python-sidecar.md`; epic D1-D5): newline-delimited JSON-RPC 2.0 over the sidecar's standard input and output, standard error for logs only (D1); schemas and example messages under `contracts/sidecar-protocol/v1/` (`methods/`, `notifications/`, `errors.schema.json`, `examples/`) (D2); protocol version `1.0` and the v1 method and notification names (D3); error codes -32700, -32600, -32601, -32602, -32603 and -32001 to -32007 (D4); entry command `python -m quicken_helper.sidecar` (D5).
- **desktop-frontend-toolchain** (`.dev/potential/2026-12-03-desktop-frontend-toolchain.md`; epic D6, D11): root npm package (`package.json`, `package-lock.json`, Node 22 LTS), the `desktop/{shared,main,preload,renderer}` layout, Jest with `ts-jest` and `jsdom`, React Testing Library, `dependency-cruiser` with `.dependency-cruiser.cjs`, ESLint with the determinism ban, and the TypeScript CI job.

This feature edits the upstream-defined files instead of re-creating them: `package.json`, `.dependency-cruiser.cjs`, the Jest configuration, the ESLint configuration determinism allowlist, `desktop/shared/` protocol types when the toolchain child already defined them, the renderer root component, and `desktop/renderer/index.html`.

## Behavior

- An Electron main process under `desktop/main/` whose entry file is thin wiring over testable modules: sidecar process manager, newline-delimited JSON-RPC client, IPC handlers with a channel and method allowlist, notification forwarder, and file dialog adapter.
- The sidecar lifecycle of D8: start, handshake with protocol version check, health ping, bounded restart (three consecutive attempts), graceful shutdown with a kill timeout; timers and clock are injected.
- A sandboxed preload bridge under `desktop/preload/` that exposes the single typed object `window.quickenHelper` (D7).
- A renderer-side typed API client and sidecar status store under `desktop/renderer/api/`, and a status banner component.
- Contract tests that validate the v1 example messages and typed fixtures against `contracts/sidecar-protocol/v1/` with `ajv` (draft 2020-12).

## Inputs / Outputs

- Inputs:
  - Environment variable `QUICKEN_HELPER_PYTHON`: path of the Python executable used in development. When set and non-empty after trimming, it is used verbatim. Documented default when unset or empty: `<appRoot>/.venv/Scripts/python.exe` on Windows (`<appRoot>/.venv/bin/python` on other platforms) when that file exists, otherwise `python` resolved on `PATH`. Arguments are `["-m", "quicken_helper.sidecar"]`, working directory `<appRoot>`, `windowsHide: true`, `shell: false`.
  - `app.isPackaged`: when `true`, `resolveSidecarCommand` returns the error outcome `sidecar_not_packaged`; the packaged command is supplied by desktop-packaging-tk-retirement (D12).
  - Sidecar standard output (NDJSON responses and notifications) and standard error (log lines).
  - Renderer calls through `window.quickenHelper`.
- Outputs:
  - NDJSON requests written to the sidecar standard input.
  - `SidecarStatus` and protocol notifications sent to the renderer over the main-to-renderer channels.
  - Log lines through the injected `Logger`; sidecar standard error lines are forwarded to the logger only.
  - Build outputs `dist/desktop/main.cjs` and `dist/desktop/preload.cjs`.
- Config keys and defaults: `LifecycleConfig` in `desktop/main/sidecar-lifecycle.ts`, listed under `## Data & State`.
- Versioning: the shell accepts handshake `protocol_version` values with major `1` and refuses any other major (D3).

## API / CLI Surface

### `window.quickenHelper` (type `QuickenHelperApi`, `desktop/shared/ipc/bridge-api.ts`)

| Member | Signature | Notes |
|---|---|---|
| `invoke` | `(method: RendererMethod, params: unknown) => Promise<InvokeOutcome<unknown>>` | Renderer methods only; never throws for protocol errors. |
| `onNotification` | `(listener: (n: ProtocolNotification) => void) => () => void` | `task.progress` and `task.finished`; returns an unsubscribe function. |
| `onStatus` | `(listener: (s: SidecarStatus) => void) => () => void` | Returns an unsubscribe function. |
| `getStatus` | `() => Promise<SidecarStatus>` | Current lifecycle projection. |
| `openFile` | `(options: OpenFileOptions) => Promise<string[] \| null>` | `null` when canceled. Options: `title`, `defaultPath`, `filters`, `multiple`. |
| `saveFile` | `(options: SaveFileOptions) => Promise<string \| null>` | `null` when canceled. Options: `title`, `defaultPath`, `filters`. |

Listeners receive only the payload, never the IPC event. No other key is exposed on `window`.

### IPC channels (`desktop/shared/ipc/channels.ts`)

| Constant | Channel | Direction |
|---|---|---|
| `CHANNEL_INVOKE` | `quicken-helper:invoke` | renderer to main (`invoke`/`handle`) |
| `CHANNEL_GET_STATUS` | `quicken-helper:get-status` | renderer to main |
| `CHANNEL_OPEN_FILE` | `quicken-helper:open-file` | renderer to main |
| `CHANNEL_SAVE_FILE` | `quicken-helper:save-file` | renderer to main |
| `CHANNEL_NOTIFICATION` | `quicken-helper:notification` | main to renderer (`webContents.send`) |
| `CHANNEL_STATUS` | `quicken-helper:status` | main to renderer |

`RENDERER_METHOD_ALLOWLIST` holds every D3 method except `system.handshake`, `system.ping`, and `system.shutdown`, which the main process owns. `isAllowedMethod(name): name is RendererMethod` is the pure guard.

### `InvokeOutcome` envelope

```ts
type InvokeOutcome<T> =
  | { ok: true; result: T }
  | { ok: false; error: { code: number; message: string; data?: unknown } };
```

Shell-originated error outcomes use only D4 codes: -32601 for a method outside the allowlist; -32600 for an untrusted sender; -32602 for params that are not a JSON object; -32002 `invalid_state` when the sidecar is not `ready` or `degraded`; -32603 with `data.reason` of `request_timeout` or `sidecar_exited` for a timed-out or orphaned request. Sidecar error responses pass through unchanged. An unknown channel produces no envelope: the main process registers handlers for the four renderer-to-main channels only, so no handler exists for any other channel (decision 18).

### `SidecarStatus`

A serializable projection of the lifecycle state, discriminated on `state`: `{ state: "stopped" | "stopping" }`, `{ state: "starting" | "handshaking"; attempt }`, `{ state: "ready"; protocolVersion; sidecarVersion }`, `{ state: "degraded"; missedPings }`, `{ state: "restarting"; attempt; reason }`, `{ state: "fatal"; reason; detail }`.

### Protocol types (`desktop/shared/protocol/`)

`json-rpc.ts` holds `JsonRpcRequest`, `JsonRpcSuccess`, `JsonRpcFailure`, `JsonRpcNotification` and the guards `isResponse` and `isNotification`. `v1-methods.ts` holds `PROTOCOL_VERSION = "1.0"`, `MethodMap` (each D3 method name to `{ params; result }`), `NotificationMap` (`task.progress`, `task.finished`), and the D4 error code constants. Types are hand-written (D2).

## Data & State

### Lifecycle state machine (`desktop/main/sidecar-lifecycle.ts`)

States (discriminated union on `kind`): `stopped`, `starting { attempt }`, `handshaking { attempt }`, `ready { protocolVersion; sidecarVersion; methods }`, `degraded { missedPings }`, `restarting { attempt; reason }`, `fatal { reason; detail }`, `stopping`.

| From | Event | To |
|---|---|---|
| stopped | `start()` | starting (attempt 1) |
| starting | command resolution error | fatal `sidecar_not_packaged` or `python_not_resolved` (no restart) |
| starting | process spawned | handshaking |
| starting | spawn `error` (for example ENOENT) | restarting, or fatal `restart_limit_reached` at the limit |
| handshaking | handshake result with major `1` | ready |
| handshaking | other major, or error -32001 | fatal `protocol_version_mismatch` (no restart; send `system.shutdown`, kill after the kill timeout) |
| handshaking | handshake timeout or process exit | restarting, or fatal at the limit |
| ready | ping ok | ready (the first ok ping resets the restart counter) |
| ready | ping timeout | degraded (missedPings 1) |
| degraded | ping ok | ready |
| degraded | second consecutive ping timeout | restarting (kill the current process) |
| ready, degraded | unexpected exit | restarting, or fatal at the limit |
| restarting | backoff elapsed | starting (attempt n+1) |
| any non-terminal | `stop()` | stopping, then stopped |
| fatal | `stop()` | stopped |

Every transition publishes a `SidecarStatus` through the injected `onStatus` callback.

### Restart counter rule

The counter counts consecutive restart attempts. At most three consecutive restart attempts are made; the failure after the third restart attempt enters `fatal` with reason `restart_limit_reached`. The counter resets to zero only on the first successful health ping after `ready`, not on handshake success, so a sidecar that handshakes and then exits at once reaches `fatal` instead of looping.

### `LifecycleConfig` defaults

| Key | Default | Reason |
|---|---|---|
| `handshakeTimeoutMs` | 15000 | Cold Python start with package imports on Windows can take several seconds. |
| `pingIntervalMs` | 10000 | Detects a hung sidecar within tens of seconds at negligible cost. |
| `pingTimeoutMs` | 5000 | Long enough for a garbage-collection pause or short synchronous step. |
| `maxMissedPings` | 2 | One slow response does not trigger a restart. |
| `maxRestartAttempts` | 3 | D8. |
| `restartBackoffMs` | 1000 multiplied by the attempt number | Avoids a tight restart loop. |
| `shutdownKillTimeoutMs` | 3000 | Bounds quit time when the sidecar does not exit. |
| `requestTimeoutMs` | 30000 | Long-running methods return `task_id` at once (D3), so this bounds only short calls. |

### Data flow and invariants

- The NDJSON framer buffers partial lines, splits on `\n`, strips a trailing `\r`, skips empty lines, and rejects a buffered line longer than the configured maximum (default 16 MiB) by logging and discarding it.
- The JSON-RPC client assigns increasing integer ids, correlates responses by id, logs and drops malformed lines and unknown ids, and rejects every pending request with the `sidecar_exited` outcome on process exit.
- On `restarting`, the renderer treats in-flight tasks as cancelled, because `task.finished` for a lost task never arrives.
- No persistence, caching, migration, or backfill is introduced.

## Design Decisions

| # | Decision | Choice | Reason |
|---|---|---|---|
| 1 | Error transport over IPC | Handlers return `InvokeOutcome`; they do not throw. | Electron passes only `message` for a thrown handler error, so the JSON-RPC `code` would be lost. |
| 2 | Status surface | `getStatus()` and `onStatus()` on `window.quickenHelper`. | Keeps one exposed object (D7) and keeps protocol notification types pinned to the schemas. |
| 3 | Content Security Policy | `<meta http-equiv="Content-Security-Policy">` in `desktop/renderer/index.html` with `default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'`; `buildContentSecurityPolicy()` returns the same string. | The shell loads the built renderer with `loadFile`; header injection does not apply to `file://`. Loading the Vite dev server in the shell is deferred because its preamble needs a relaxed policy. |
| 4 | Main and preload build | Vite library builds to `dist/desktop/main.cjs` and `dist/desktop/preload.cjs` (CommonJS, `electron` and Node built-ins external); root `package.json` `main` points at `dist/desktop/main.cjs`. | A sandboxed preload cannot load split CommonJS or ESM modules and must be one bundle; Vite is already approved by the toolchain child, so no new bundler is added. Source stays ES-module TypeScript. |
| 5 | `QUICKEN_HELPER_PYTHON` default | In-project `.venv` interpreter when present, else `python` on `PATH` (see `## Inputs / Outputs`). | Poetry creates the in-project `.venv` with the package and its dependencies installed; a bare `python` often lacks them. |
| 6 | Sender validation | `isTrustedSender` requires the main window's `webContents` and a frame URL equal to the loaded `index.html` file URL. | Electron security guidance requires validating the sender of every IPC message. |
| 7 | Electron imports | `import type` only outside `desktop/main/index.ts` and `desktop/preload/index.ts`, enforced by a dependency-cruiser rule with `dependencyTypesNot: ["type-only"]` (requires `tsPreCompilationDeps` not `false`). | Keeps logic modules free of Electron values so they are testable without Electron. |
| 8 | Electron in Jest | Only the entry `index.ts` tests call `jest.mock("electron", factory)`. | Electron's Node entry exports a path string, so an unmocked import is unusable in tests; no other module imports Electron values. |
| 9 | `ajv-formats` | Added only if the merged schemas under `contracts/sidecar-protocol/v1/` use the `format` keyword (checked by a search at plan time); otherwise `strict: true` with no formats. If added, it is stated in the pull request body. | Ajv core includes no specification formats, and strict mode throws on an unknown format. |
| 10 | Type-to-schema pinning | Typed fixtures per method and notification validated with ajv; set-equality of `MethodMap` keys with the method schema files; `RENDERER_METHOD_ALLOWLIST` equals `MethodMap` keys minus `system.*`. | D2 forbids code generation; contract tests are the pin. |
| 11 | Test timers | A manual fake scheduler implementing `Timers` in unit tests; only `system-timers.ts` and `system-clock.ts` use `jest.useFakeTimers()`. | Keeps tests free of the globals banned by the ESLint determinism rule. |
| 12 | IPC channel names | The `quicken-helper:` prefixed names in `## API / CLI Surface`. | A fixed prefix makes the allowlist and sender checks unambiguous. |
| 13 | Shell error codes | Only D4 codes, mapped as in `## API / CLI Surface`; no new codes. | The renderer handles one code set for shell and sidecar errors. |
| 14 | Command resolution failure | Enters `fatal` without restart. | A missing interpreter or packaged sidecar does not recover by restarting. |
| 15 | Lifecycle defaults | The `LifecycleConfig` values in `## Data & State`. | Reasons are stated per row. |
| 16 | Electron version | `electron` pinned with a caret range at the current stable major at plan time (45 at research time); the root `@types/node` is pinned compatible with Electron's own dependency so `npm ls @types/node` shows one copy. | Current Electron downloads no binary on `npm ci` and no test launches Electron; a duplicate `@types/node` produces conflicting globals. If a lower major with a postinstall download is pinned, the CI job sets `ELECTRON_SKIP_BINARY_DOWNLOAD=1`. |
| 17 | Quit sequence | `before-quit` calls `preventDefault()` once, awaits `lifecycle.stop()`, then calls `app.quit()` again. | Lets the sidecar receive `system.shutdown` before the shell exits. |
| 18 | Unknown IPC channels | `registerIpcHandlers` registers `handle` for exactly `CHANNEL_INVOKE`, `CHANNEL_GET_STATUS`, `CHANNEL_OPEN_FILE`, and `CHANNEL_SAVE_FILE`; no catch-all handler exists, and an unknown channel receives no `InvokeOutcome`. Amended in plan revision one (2026-12-03). | `ipcMain.handle` registers one channel per call and offers no handler for unregistered channels, and the preload bridge exposes no generic channel access, so an `InvokeOutcome` for an unknown channel has no producing code path. The registered channel set is the testable form of the channel allowlist. |

## Dependencies (for the PR body)

- `electron` (development dependency, owner-authorized): the desktop shell runtime and its type declarations for the main process and preload (D7, D8).
- `ajv` (development dependency, owner-authorized): validates v1 example messages and typed fixtures against the draft 2020-12 schemas in contract tests (D2).
- `ajv-formats` (development dependency, conditional): added only when the merged v1 schemas use the `format` keyword; stated in the pull request body when added.

## Constraints & Risks

- No display-bound end-to-end test, and no test launches Electron or spawns a real process (D10).
- `quicken_helper/gui_viewers/merge_tab.py`, `convert_tab.py`, `app.py`, and `scaling.py` are not edited; the Tk interface and its tests keep working.
- Rules `.claude/rules/typescript.md` and `.claude/rules/typescript-suppressions.md` apply: ES modules only, no `require` in source, discriminated unions for state, kebab-case file names, single-line suppressions with `-- <reason>`.
- No temporary files; contract tests and the CSP test read committed files with `node:fs` and write nothing.
- Windows paths: `python-command.ts` builds paths with `node:path`; tests pass `platform` explicitly and use `path.win32` or `path.posix`.
- Line endings: CRLF framer tests build `\r\n` in string literals, not in committed fixtures.
- Contract tests depend on `contracts/` from the sidecar child; the feature branch contains the wave 0 merges before the contract task runs.
- Windows system shutdown or logoff emits no `before-quit`; the sidecar then sees end of input on standard input. Exiting on end of input belongs to the sidecar child; this feature records the dependency only.
- File size: `sidecar-lifecycle.ts` and its tests may approach the 500-line guidance; tests are split by concern (handshake, health, restart, shutdown).

## Implementation Strategy

- Scope: new TypeScript production and test files under `desktop/` and `tests/desktop/`, plus edits to the upstream files listed under `### Upstream Contracts`. No Python file changes.
- Production files:
  - `desktop/shared/protocol/json-rpc.ts`, `desktop/shared/protocol/v1-methods.ts` (extended instead of re-created if the toolchain child defined them).
  - `desktop/shared/ipc/channels.ts`, `desktop/shared/ipc/bridge-api.ts`.
  - `desktop/main/ports.ts` (type-only interfaces `Timers`, `Clock`, `Logger`, `ChildProcessLike`, `SpawnProcess`, `DialogPort`).
  - `desktop/main/ndjson-framer.ts`, `json-rpc-client.ts`, `sidecar-lifecycle.ts`, `python-command.ts`, `ipc-handlers.ts`, `notification-forwarder.ts`, `dialog-adapter.ts`, `window-options.ts`, `console-logger.ts`.
  - `desktop/main/system-timers.ts`, `desktop/main/system-clock.ts`: the only files on the ESLint determinism allowlist; one-line adapters over the global timers and `Date.now`.
  - `desktop/main/index.ts` (thin): `app.whenReady`, adapter construction, `new BrowserWindow(buildWindowOptions(preloadPath))`, `loadFile`, `will-navigate` and `setWindowOpenHandler` denial, handler registration, lifecycle start, and the quit sequence of decision 17.
  - `desktop/preload/create-bridge.ts` (pure, `import type` from `electron` only); `desktop/preload/index.ts` (thin): `contextBridge.exposeInMainWorld("quickenHelper", createBridge(ipcRenderer))`.
  - `desktop/renderer/api/quicken-helper-client.ts` (`getQuickenHelperApi(globalObject)` fails fast when the bridge is absent; `call<M extends RendererMethod>()` typed by `MethodMap`), `desktop/renderer/api/sidecar-status-store.ts` (`subscribe`/`getSnapshot` for `useSyncExternalStore`), `desktop/renderer/components/sidecar-status-banner.tsx`.
- Test files under `tests/desktop/` mirror each production file as `*.test.ts` or `*.test.tsx`; lifecycle tests are split into `sidecar-lifecycle.handshake.test.ts`, `.health.test.ts`, `.restart.test.ts`, and `.shutdown.test.ts`; contract tests are in `tests/desktop/contracts/protocol-v1.contract.test.ts`; shared fakes (fake child from `node:stream` `PassThrough` and `EventEmitter`, manual fake scheduler, fake `ipcMain`, fake `ipcRenderer`) live under `tests/desktop/support/`.
- Upstream file edits: `package.json` (devDependencies, scripts `build:desktop` and `desktop:start`, `main` field); `.dependency-cruiser.cjs` (decision 7 rule); Jest configuration (one explicit per-file `coverageThreshold` entry with lines 85 and branches 75 for each new production file; `ports.ts` is omitted only while it contains no executable code); ESLint configuration (allowlist entries); `desktop/renderer/index.html` (CSP meta tag); the renderer root component (renders `SidecarStatusBanner`); a Vite configuration file for the main and preload library builds beside the toolchain child's renderer configuration.
- Timers and clock are used only through the injected `Timers` and `Clock` interfaces; no production file other than the allowlisted adapters references `setTimeout`, `setInterval`, `Date.now`, or `Math.random`.
- Logging: `Logger` calls in the lifecycle (each transition at `info`, restarts and fatal at `warn` and `error`), the client (malformed lines and unknown ids at `warn`), and the forwarder of sidecar standard error.
- Rollout: development-only entry through `npm run desktop:start`; the Tk application stays the shipped interface until desktop-packaging-tk-retirement. No feature flag.

## Acceptance Criteria

- [x] Lifecycle tests use injected `child_process` fakes and a fake scheduler and cover start, handshake success, handshake major-version mismatch (including error -32001) entering `fatal` without restart, handshake timeout, and health failure in which a second consecutive missed ping triggers a restart.
- [x] Lifecycle tests show that at most three consecutive restart attempts are made before `fatal` with reason `restart_limit_reached`, and that the restart counter resets on the first successful ping after `ready` and not on handshake success.
- [x] Lifecycle tests cover graceful shutdown: `system.shutdown` is sent and standard input ended, a process that exits within the kill timeout is not killed, and a process that does not exit is killed after the kill timeout.
- [x] Lifecycle tests show that a command resolution error enters `fatal` without restart, and every transition publishes a `SidecarStatus`.
- [x] `resolveSidecarCommand` tests cover `QUICKEN_HELPER_PYTHON` set, unset with an in-project `.venv` interpreter present on Windows and on other platforms, unset without one (falls back to `python`), and `isPackaged` true.
- [x] Preload tests show `contextBridge.exposeInMainWorld` is called once with the key `quickenHelper`, the bridge exposes only the members listed under `## API / CLI Surface`, and listeners never receive the IPC event.
- [x] IPC handler tests show that a method outside `RENDERER_METHOD_ALLOWLIST` and an untrusted sender each return an `InvokeOutcome` error envelope with the code stated in `## API / CLI Surface`, that no sidecar request is written in those cases, and that `registerIpcHandlers` registers handlers for exactly the four renderer-to-main channels, so an unknown channel has no handler (decision 18).
- [x] NDJSON framer tests cover a message split across chunks, several messages in one chunk, CRLF line endings, empty lines, and an oversize line.
- [x] JSON-RPC client tests cover response correlation by id with out-of-order responses, request timeout returning the `request_timeout` outcome, malformed lines and unknown ids logged and dropped, notification dispatch, and rejection of pending requests on process exit.
- [x] Window option tests assert `contextIsolation: true`, `nodeIntegration: false`, `sandbox: true`, and `webSecurity: true`, and a test asserts that the CSP meta tag value in `desktop/renderer/index.html` equals `buildContentSecurityPolicy()`.
- [x] Contract tests validate every file under `contracts/sidecar-protocol/v1/examples/` and a typed fixture per method and notification with ajv draft 2020-12 in strict mode, and assert set-equality of `MethodMap` keys with the method schema files and of `RENDERER_METHOD_ALLOWLIST` with `MethodMap` keys minus `system.*`.
- [x] `dependency-cruiser` boundary rules pass, including the rule that forbids non-type-only `electron` imports outside `desktop/main/index.ts` and `desktop/preload/index.ts`, and a recorded deliberate-violation check shows that rule rejects a value import.
- [x] Renderer client and status store tests run in `jsdom` and cover the absent-bridge failure, typed calls, status subscription and unsubscription, and banner rendering of `starting`, `ready`, `degraded`, `restarting`, and `fatal`.
- [x] Every new TypeScript production file meets 85% line and 75% branch coverage with its own per-file `coverageThreshold` entry in the Jest configuration; `desktop/main/index.ts` and `desktop/preload/index.ts` contain only wiring over tested modules.
- [x] No production file outside `desktop/main/system-timers.ts` and `desktop/main/system-clock.ts` references `setTimeout`, `setInterval`, `Date.now`, or `Math.random`, and ESLint passes with the determinism rule.
- [x] No test requires a display, launches Electron, or spawns a real process (D10).
- [ ] `quicken_helper/gui_viewers/merge_tab.py`, `convert_tab.py`, `app.py`, and `scaling.py` are unchanged on the branch, and the existing Python CI jobs pass.
- [ ] The pull request body lists `electron` and `ajv`, and `ajv-formats` when added, with the reason for each.

## Definition of Done

- [ ] Acceptance criteria documented and mapped to tests or demos
- [ ] Behavior matches acceptance criteria in all documented environments
- [ ] Tests updated/added (unit/integration as applicable)
- [ ] Edge cases and error handling covered by tests
- [ ] Docs updated (README, .dev/active/... links)
- [ ] Telemetry/logging added or updated (if applicable)
- [ ] Toolchain pass completed (format → lint → type-check → test)
