# AC Verification

Timestamp: 2026-12-03T09-41
Command: SCRATCH/check-titles.cjs (each named test of `## Acceptance Traceability` and `### Design Decisions Test Map` is an `it` title under `tests/desktop/`: 86 checked, 0 missing); full Jest run `final-qc-jest.2026-12-03T09-38.md` (202 passed, 0 failed); evidence files named per row
EXIT_CODE: 0
Output Summary: BASE `9168b6d15f647ae19904dc9e2b4b0d12f832f307`, branch `feature/desktop-electron-shell-46` plus working tree. AC sources: `spec.md` `## Acceptance Criteria` (AC-1 to AC-18 in order), `user-story.md` acceptance criteria (US-1 to US-9 in order), `issue.md` (IS-1 to IS-5 in order). Every row below is PASS. AC-17 and AC-18 are outside the executor scope and stay unchecked for the orchestrator. All named tests pass in the full run.

## Spec acceptance criteria

| AC | Status | Test or evidence |
|---|---|---|
| AC-1 Lifecycle start, handshake success and mismatch (incl. -32001), handshake timeout, second missed ping restarts | PASS | `start() publishes starting then handshaking`, `accepts protocol versions 1.0 and 1.4`, `refuses major 2 with protocol_version_mismatch`, `refuses error -32001 with protocol_version_mismatch`, `handshake timeout at handshakeTimeoutMs and not before`, `second consecutive missed ping kills and restarts` (sidecar-lifecycle handshake and health tests) |
| AC-2 At most three restarts, then fatal `restart_limit_reached`; counter resets on first ok ping, not on handshake | PASS | `fatal restart_limit_reached after the third restart attempt`, `backs off 1000, 2000, 3000 ms before each attempt`, `handshake success does not reset the counter`, `first ok ping resets the counter` |
| AC-3 Graceful shutdown, no kill within timeout, kill after timeout | PASS | `stop() during ready`, `does not kill a sidecar that exits within shutdownKillTimeoutMs`, `kills a sidecar that does not exit after shutdownKillTimeoutMs`, `before-quit prevents default once, awaits stop, then quits` |
| AC-4 Command resolution error enters fatal without restart; every transition publishes a status | PASS | `command resolution error enters fatal without spawn`, `projects every state to the SidecarStatus shape`, status sequences asserted with `harness.states()` |
| AC-5 `resolveSidecarCommand` cases | PASS | `uses QUICKEN_HELPER_PYTHON trimmed when set`, `uses the .venv interpreter on win32`, `uses the .venv interpreter on linux`, `falls back to python without a .venv interpreter`, `returns sidecar_not_packaged when packaged` |
| AC-6 Preload exposes once, only the API members, listeners never get the IPC event | PASS | `exposes quickenHelper once`, `exposes exactly the six members`, `onNotification passes only the CHANNEL_NOTIFICATION payload`, `onStatus passes only the CHANNEL_STATUS payload` |
| AC-7 Allowlist and untrusted sender return error outcomes, no request written, exactly four channels | PASS | `rejects a method outside the allowlist with -32601`, `rejects an untrusted sender on CHANNEL_INVOKE` / `CHANNEL_GET_STATUS` / `CHANNEL_OPEN_FILE` / `CHANNEL_SAVE_FILE` (each asserts no collaborator call), `registers exactly the four renderer-to-main channels`, `isAllowedMethod rejects system methods and unknown names` |
| AC-8 NDJSON framer cases | PASS | The six `ndjson-framer.test.ts` tests (split chunk, several messages, CRLF, empty lines, oversize line, encode) |
| AC-9 JSON-RPC client cases | PASS | `correlates out-of-order responses by id`, `times out at timeoutMs and not before`, `logs malformed lines at warn and drops them`, `logs unknown ids at warn and drops them`, `dispatches notifications`, `rejectAll resolves every pending request with sidecar_exited` |
| AC-10 Window options and CSP meta equality | PASS | `sets the four webPreferences security values`, `index.html CSP meta equals buildContentSecurityPolicy` |
| AC-11 Contract tests in strict mode, set equality | PASS | The six `protocol-v1.contract.test.ts` tests; strict-mode options recorded in `deviation-ajv-strict.2026-12-03T09-00.md` |
| AC-12 Boundary rules pass, including the Electron value-import rule, with a deliberate-violation check | PASS | `npm run lint:arch` 0 violations (`final-qc-typescript-static.2026-12-03T09-38.md`); `boundary-violation-check.2026-12-03T09-21.md` (value import rejected, type-only accepted) |
| AC-13 Renderer client and store tests in jsdom; banner states | PASS | `throws naming window.quickenHelper when the bridge is absent`, `call returns the invoke outcome`, `updates on onStatus`, `dispose unsubscribes`, `renders starting`, `renders ready`, `renders degraded`, `renders restarting`, `renders fatal with its reason` |
| AC-14 Per-file 85/75 coverage with per-file thresholds; entries are thin wiring | PASS | `coverage-per-file.2026-12-03T09-38.md` (22 PASS at 100/100); `build-and-thresholds.2026-12-03T09-32.md` (entry list); `index.ts` files covered by `tests/desktop/main/index.test.ts` and `tests/desktop/preload/index.test.ts` |
| AC-15 Banned time APIs only in the two adapters; ESLint passes | PASS | `scope-check.2026-12-03T09-39.md` Grep; `npm run lint` exit 0 |
| AC-16 No display, Electron launch, or real process in tests | PASS | `scope-check.2026-12-03T09-39.md` isolation Greps; Electron and `node:child_process` mocked in the entry tests |
| AC-17 Tk modules unchanged and Python CI jobs pass | Not evaluated (orchestrator) | Executor evidence: `git diff --name-only BASE -- quicken_helper pyproject.toml poetry.lock` is empty; the Python CI result belongs to the orchestrator. Left unchecked. |
| AC-18 PR body lists `electron` and `ajv` (and `ajv-formats` when added) | Not evaluated (orchestrator) | Executor evidence: `pr-statements.2026-12-03T09-39.md`; the pull request body belongs to the orchestrator. Left unchecked. |

## User story acceptance criteria

| US | Status | Test or evidence |
|---|---|---|
| US-1 Banner shows `starting`, then `ready` after the handshake | PASS | `start() publishes starting then handshaking`, `accepts protocol versions 1.0 and 1.4`; `renders starting`, `renders ready`; `updates the banner on a status change` |
| US-2 Repeated exits show `restarting`, then `fatal` `restart_limit_reached` | PASS | `fatal restart_limit_reached after the third restart attempt`; `renders restarting`, `renders fatal with its reason` |
| US-3 Incompatible major version gives `fatal` `protocol_version_mismatch`, no restart | PASS | `refuses major 2 with protocol_version_mismatch`, `refuses error -32001 with protocol_version_mismatch` |
| US-4 Quit sends `system.shutdown` and kills a sidecar that does not exit | PASS | `stop() during ready`, `kills a sidecar that does not exit after shutdownKillTimeoutMs`, `before-quit prevents default once, awaits stop, then quits` |
| US-5 Renderer sees only `window.quickenHelper` with the six members | PASS | `exposes quickenHelper once`, `exposes exactly the six members`, `sets the four webPreferences security values` |
| US-6 Method outside the allowlist returns -32601 without reaching the sidecar | PASS | `rejects a method outside the allowlist with -32601` |
| US-7 Typed client fails fast without the bridge | PASS | `throws naming window.quickenHelper when the bridge is absent` |
| US-8 Notifications through `onNotification`, statuses through `onStatus` | PASS | `forwards a notification payload on CHANNEL_NOTIFICATION`, `forwards a status on CHANNEL_STATUS`, `onNotification passes only the CHANNEL_NOTIFICATION payload`, `narrows task.progress and task.finished notifications` |
| US-9 Canceled dialog returns `null` | PASS | `returns null for a canceled open`, `returns null for a canceled save`, `returns selected paths or null on CHANNEL_OPEN_FILE`, `openFile resolves the CHANNEL_OPEN_FILE result including null`, `saveFile resolves the CHANNEL_SAVE_FILE result including null` |

## Issue acceptance criteria

| IS | Status | Test or evidence |
|---|---|---|
| IS-1 Lifecycle tests with injected fakes cover start, handshake, mismatch, health, restart limit, shutdown | PASS | The four `sidecar-lifecycle.*.test.ts` files; spec decision 11 replaces Jest fake timers with the injected fake scheduler for these tests |
| IS-2 Preload exposes only `window.quickenHelper`; handlers reject a method outside the allowlist | PASS | `exposes exactly the six members`, `rejects a method outside the allowlist with -32601` |
| IS-3 Contract tests validate every v1 example | PASS | `protocol-v1.contract.test.ts` |
| IS-4 dependency-cruiser rules pass | PASS | `lint:arch` 0 violations; `boundary-violation-check` |
| IS-5 Coverage thresholds of `CLAUDE.md`; thin entries | PASS | `coverage-per-file.2026-12-03T09-38.md` |

## Design Decisions (spec `## Design Decisions` rows 1 to 18)

| Row | Status | Test or evidence |
|---|---|---|
| 1 Handlers return InvokeOutcome, never throw | PASS | `handlers resolve and never reject`, `returns -32603 dialog_failed when the dialog port rejects` |
| 2 Status surface on the bridge | PASS | `getStatus resolves the CHANNEL_GET_STATUS result`, `onStatus passes only the CHANNEL_STATUS payload` |
| 3 CSP meta tag equals `buildContentSecurityPolicy()` | PASS | `buildContentSecurityPolicy returns the spec CSP string`, `index.html CSP meta equals buildContentSecurityPolicy`; built `dist/renderer/index.html` keeps the tag |
| 4 Vite CommonJS builds, `main` field | PASS | `package main is dist/desktop/main.cjs`; `build-and-thresholds` (both bundles, `require("electron")` external) |
| 5 Development interpreter resolution | PASS | `uses the .venv interpreter on win32`, `uses the .venv interpreter on linux`, `falls back to python without a .venv interpreter` |
| 6 Trusted sender check | PASS | `isTrustedSender accepts the main webContents with the index.html URL`, `isTrustedSender rejects another webContents`, `isTrustedSender rejects another frame URL`, the four `rejects an untrusted sender on ...` tests |
| 7 Electron value imports only in the entries | PASS | `boundary-violation-check.2026-12-03T09-21.md` |
| 8 Electron mocked in tests | PASS | `jest.mock("electron"` Grep in `scope-check` (main and preload entry tests) |
| 9 Ajv draft 2020-12 strict | PASS | `compiles every schema in strict mode`; `deviation-ajv-strict` |
| 10 Method map and allowlist set equality | PASS | `method map keys equal the method schema files`, `renderer allowlist equals method map keys minus system methods`, both typed-fixture tests |
| 11 Injected scheduler instead of real timers | PASS | `useFakeTimers` Grep in `scope-check`; fake scheduler in every lifecycle and client timer test |
| 12 Channel names | PASS | `channel constants equal the spec channel names` |
| 13 D4 error codes | PASS | `D4 error code constants equal the spec values`; the -32600, -32601, -32602, -32002, and -32603 handler tests |
| 14 Command resolution failure is fatal without restart | PASS | `command resolution error enters fatal without spawn` |
| 15 Lifecycle defaults | PASS | `DEFAULT_LIFECYCLE_CONFIG equals the spec table` and the boundary-form timeout tests |
| 16 Dependency ranges | PASS | `electron devDependency uses a caret range`; `npm ls @types/node` in `dependency-check.2026-12-03T08-54.md` |
| 17 Quit sequence | PASS | `before-quit prevents default once, awaits stop, then quits` |
| 18 Exactly four renderer-to-main channels | PASS | `registers exactly the four renderer-to-main channels` |

## Check-off

- `spec.md`: AC-1 to AC-16 checked; AC-17 and AC-18 unchecked (orchestrator). The `## Definition of Done` checklist is not part of the AC-1 to AC-18 set and is left unchanged.
- `user-story.md`: US-1 to US-9 checked.
- `issue.md`: not edited; the plan limits check-off to `spec.md` and `user-story.md`. IS-1 to IS-5 are recorded here as PASS.
