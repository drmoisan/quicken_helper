# Code Review: Desktop Electron Shell (#46)

---

**Review Date:** 2026-12-03
**Reviewer:** feature-review agent
**Feature Folder:** `.dev/active/0046-desktop-electron-shell`
**Feature Folder Selection Rule:** The folder named in the delegation and matching the branch issue number 46.
**Base Branch:** `origin/epic/gui-modernization-integration` (merge base `9168b6d15f647ae19904dc9e2b4b0d12f832f307`)
**Head Branch:** `feature/desktop-electron-shell-46` (reviewed head `011ae8e45984f7a13e32b5025f4437bc899614fa`; no pull request yet)
**Review Type:** First review

---

## Executive Summary

The branch adds the Electron desktop shell of epic #44: the sidecar lifecycle state machine (D8) with injected timers, an NDJSON framer and JSON-RPC client, IPC handlers that check sender, method allowlist, params, and lifecycle state and never reject (D7, decisions 1, 6, 13, 18), a sandboxed preload bridge exposing only `window.quickenHelper`, window options with the CSP and navigation denial, Python command resolution, a renderer client, status store, and status banner, ajv contract tests pinning the hand-written protocol types to the v1 schemas (D2), a dependency-cruiser rule restricting Electron value imports to the two entries, and a Vite library configuration for the main and preload bundles. Evidence reviewed: the full diff from `9168b6d` to `011ae8e` except the generated `package-lock.json` body; `sidecar-lifecycle.ts`, `lifecycle-status.ts`, `ipc-handlers.ts`, `window-options.ts`, both entries, `vite.desktop.config.ts`, and the configuration diffs in full; `tests/desktop/main/index.test.ts` and the test titles of the IPC, contract, restart, preload, and window tests; the baseline, deviation, task-check, final-QC, coverage, build, and self-review records; `artifacts/typescript/coverage/coverage-summary.json`; the built `dist/renderer/index.html` and `dist/desktop/*.cjs`; and `artifacts/pr_context.summary.txt` (generated 2026-12-03 09:48:01 UTC at the reviewed head).

**What changed:**
- Production (`desktop/main/`): `sidecar-lifecycle.ts`, `lifecycle-status.ts`, `json-rpc-client.ts`, `ndjson-framer.ts`, `ipc-handlers.ts`, `notification-forwarder.ts`, `dialog-adapter.ts`, `window-options.ts`, `python-command.ts`, `console-logger.ts`, `system-timers.ts`, `system-clock.ts`, `ports.ts` (type-only), `index.ts` (entry).
- Production (other layers): `desktop/preload/create-bridge.ts`, `desktop/preload/index.ts`; `desktop/shared/ipc/{channels,bridge-api}.ts`, `desktop/shared/protocol/{json-rpc,v1-methods}.ts`; `desktop/renderer/api/{quicken-helper-client,sidecar-status-store}.ts`, `desktop/renderer/components/sidecar-status-banner.tsx`; modified `desktop/renderer/app.tsx` and `index.html` (CSP meta tag).
- Tests: 26 test files and 7 support files under `tests/desktop/`.
- Configuration: `package.json` (`main`, `build:desktop`, `desktop:start`, three development dependencies), `package-lock.json`, `tsconfig.json`, `jest.config.cjs` (22 per-file entries), `eslint.config.mjs` (two allowlist entries), `.dependency-cruiser.cjs` (one rule), `vite.desktop.config.ts` (new).

**Top 3 risks:**
1. The renderer build referenced by the new entry uses root-absolute asset URLs, so `loadFile` does not load the renderer script and `npm run desktop:start` shows an empty window (Major, blocking).
2. No test exercises the built renderer under `file://` (D10 forbids launching Electron), so the asset-path defect passed every gate; a configuration-level test is the available guard.
3. The Ajv contract tests relax three Ajv strict sub-options for the merged schemas; recorded and justified, but a schema regression in those categories would not be reported by the TypeScript side (Info).

**PR readiness recommendation:** **Not Ready** — one blocking finding (finding 1) must be remediated before the pull request.

---

## Findings Table

| Severity | File | Location | Finding | Recommendation | Rationale | Evidence |
|---|---|---|---|---|---|---|
| Major | `vite.config.ts` (consumed by `desktop/main/index.ts`) | `vite.config.ts` (no `base` key); `desktop/main/index.ts` lines 31 and 71 | The new main entry loads the built renderer with `window.loadFile(<appRoot>/dist/renderer/index.html)`. The renderer build uses the Vite default `base: "/"`, so the built `dist/renderer/index.html` contains `<script type="module" crossorigin src="/assets/index-<hash>.js">`. Under `file://` a root-absolute URL resolves against the file-system root (for example `file:///C:/assets/...`), not `dist/renderer/assets/`, so the renderer script is not loaded: no React root, no `SidecarStatusBanner`, and the development entry `npm run desktop:start` (spec `## Implementation Strategy`, Rollout) shows an empty window while the sidecar runs. Spec decision 3 states that the shell loads the built renderer with `loadFile`. | Set `base: "./"` in `vite.config.ts` so asset URLs are relative to `index.html`, rebuild, and confirm `dist/renderer/index.html` references `./assets/...`. Add a unit test that pins the relative base (for example load the resolved Vite configuration in a test under `tests/desktop/contracts/` and assert `base === "./"`). | Without the fix the user-story scenario "Application start and sidecar failure" cannot be observed in the shell, although the unit tests of each module pass. | Reviewer read of `dist/renderer/index.html` built at this head (contains the CSP tag added by this branch and `src="/assets/index-0dRcJvxs.js"`); `vite.config.ts` has `root`, `plugins`, and `build.outDir` only; `build-and-thresholds.2026-12-03T09-32.md` records the build without checking asset paths |
| Minor | `tests/desktop/main/index.test.ts` | lines 167-175 | The entry test calls `jest.useFakeTimers()` in `beforeEach`. Spec decision 11 states that only the `system-timers.ts` and `system-clock.ts` tests use `jest.useFakeTimers()`, and no deviation record covers the entry test. The use is sound: the entry wires the real `systemTimers`, and fake timers keep the handshake timeout from scheduling a real timer. | Add a deviation record under `evidence/other/` (or a short spec note) stating why the entry test uses Jest fake timers. | Keeps the spec and the tests consistent for later epic children that copy this pattern. | Code read; spec decision 11 |
| Info | `desktop/main/sidecar-lifecycle.ts` | `launch()` lines 211-213; `attach()` lines 253-255 | Spec `### Lifecycle state machine` lists "starting, spawn `error` (for example ENOENT), restarting". Node emits the spawn `error` event asynchronously after `spawn()` returns, by which time `launch()` has moved to `handshaking`, so the observed sequence is `starting`, `handshaking`, `restarting`. A synchronous throw from `spawn` goes from `starting` to `restarting` directly. The end state and restart counting match the spec. | None required; optionally note the intermediate `handshaking` status in the spec table. | Behaviorally equivalent; the renderer sees one extra transient status. | Code read; test `spawn error enters restarting` |
| Info | `tests/desktop/contracts/protocol-v1.contract.test.ts` | `createAjv` | Ajv is constructed with `strict: true, allowUnionTypes: true, strictTypes: false, strictRequired: false`, because the merged v1 schemas do not compile under full Ajv strict mode. `strictSchema` stays on, so unknown keywords and formats still throw. Recorded in `deviation-ajv-strict.2026-12-03T09-00.md`. | When the sidecar child next edits the schemas, consider adding sibling `type` keywords so `strictTypes` can be enabled. | The schemas are owned by the sidecar child and validated by its Python contract test. | Deviation record; code read |
| Info | `package.json` | `devDependencies` | `@types/node` `^24.19.4` is added in addition to the two dependencies listed in spec `## Dependencies`; spec decision 16 requires a root `@types/node` compatible with Electron's, and `npm ls @types/node --all` shows one version. It is listed in `pr-statements.2026-12-03T09-39.md`. | Include all three packages in the PR body (AC-18). | Epic owner constraint: new dependencies are stated in the PR body. | `dependency-check.2026-12-03T08-54.md` |
| Info | `artifacts/typescript/coverage/lcov.info` | untracked | The local `lcov.info` lists two files from an earlier selection run, while `coverage-summary.json` holds the full final run (25 files). Not committed (`artifacts/` is untracked). | None; CI regenerates both. | Avoids reading a selection run as a repository-wide figure. | `grep -c '^SF:'` returns 2 |

---

## Detailed Review Notes

### Production code

- `sidecar-lifecycle.ts`: a single `JsonRpcClient` spans restarts with a child-identity guard (`child === this.child`) on every stream and event callback, so late events from a replaced process are ignored. The restart counter resets only on `start()` and on an ok ping, as the spec requires; `planRestart` returns `limit_reached` when the count equals `maxRestartAttempts`, so the failure after the third restart enters `fatal`. `stop()` routes by state; a second call during `stopping` returns the same promise. The re-entrancy guard after the `starting` transition prevents a spawn after a listener-initiated stop (defect found and fixed during final QA).
- `ipc-handlers.ts`: the sender check precedes every other check; `settle` converts unexpected throws to -32603 outcomes so handlers never reject (decision 1); exactly four channels are registered (decision 18).
- `window-options.ts`: `contextIsolation`, `sandbox`, `webSecurity` on and `nodeIntegration` off; `isTrustedSender` compares both the `webContents` identity and the frame URL; navigation away from `index.html` and new windows are denied.
- `desktop/main/index.ts` and `desktop/preload/index.ts`: wiring only; every decision is delegated to a tested module. `preload.cjs` requires only `electron`, as a sandboxed preload must.
- `vite.desktop.config.ts`: separate CommonJS library builds per mode, Electron and Node built-ins external, so the preload is a single file.

### Tests

- Lifecycle tests drive time through `FakeScheduler`; the entry tests mock `electron` and `node:child_process` inside `jest.isolateModulesAsync` and exercise the quit sequence of decision 17.
- Contract tests route each example to its schema by file name, assert set equality of `MethodMap` keys with the method schema files, and of `RENDERER_METHOD_ALLOWLIST` with the non-`system.*` methods.
- Six inline suppressions, all in tests, each single-rule and single-line with a specific reason.

### Typed-Python review

No `.py` file is in the diff. Black, Ruff, Pyright, and pytest (1465 passed) are clean on the final tree.

---

## File Size Advisory

No covered file in the diff is at or above 700 logical lines; the largest is `desktop/main/sidecar-lifecycle.ts` at 466 and the largest test file `tests/desktop/contracts/protocol-v1.contract.test.ts` at 376. No Warning row applies. `config/file-size-baseline.json` is not changed.

---

## Verdict

One Major finding (finding 1) is blocking. One Minor and four Info findings are non-blocking. Recommendation: remediate finding 1, then open the pull request.
