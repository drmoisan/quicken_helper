# Build and Thresholds

Timestamp: 2026-12-03T09-32
Command: npm run build:desktop; git status --porcelain dist .gitignore; git check-ignore -v dist/desktop/main.cjs; Grep of each output for `require("electron")`; node -e (load jest.config.cjs and list coverageThreshold keys); git diff BASE -- package.json .gitignore
EXIT_CODE: 0
Output Summary: `build:desktop` ran the renderer build and the two CommonJS library builds of `vite.desktop.config.ts` (selected by `--mode main` and `--mode preload`, so each bundle is one file with no shared chunk). Electron stays external in both bundles. `dist/` output is ignored by the existing root-anchored `.gitignore` line `/dist/` (line 27), so `git status --porcelain` lists no `dist/` path and `.gitignore` is unchanged.

## Build outputs

| Output | Size |
|---|---|
| `dist/renderer/index.html` | 0.57 kB (CSP meta tag present: 1 match of `Content-Security-Policy`) |
| `dist/renderer/assets/index-<hash>.js` | 221.19 kB |
| `dist/desktop/main.cjs` | 38.37 kB |
| `dist/desktop/preload.cjs` | 6.77 kB |

## Electron kept external

```
dist/desktop/main.cjs:28:let electron = require("electron");
dist/desktop/preload.cjs:1:let electron = require("electron");
```

`main.cjs` also keeps `require("node:child_process")`, `require("node:fs")`, `require("node:path")`, and `require("node:url")`; `preload.cjs` requires only `electron`.

## Per-file coverage threshold entries

`jest.config.cjs` now has 23 `coverageThreshold` keys: the recorded glob `./desktop/**/*.{ts,tsx}` and 22 explicit per-file entries, each `{ lines: lineThreshold, branches: branchThreshold }`, which evaluate to `{ lines: 85, branches: 75 }` from `## Coverage Thresholds` of `CLAUDE.md` (see `evidence/other/deviation-jest-thresholds.2026-12-03T09-32.md`).

- `./desktop/main/console-logger.ts`
- `./desktop/main/dialog-adapter.ts`
- `./desktop/main/index.ts`
- `./desktop/main/ipc-handlers.ts`
- `./desktop/main/json-rpc-client.ts`
- `./desktop/main/lifecycle-status.ts`
- `./desktop/main/ndjson-framer.ts`
- `./desktop/main/notification-forwarder.ts`
- `./desktop/main/python-command.ts`
- `./desktop/main/sidecar-lifecycle.ts`
- `./desktop/main/system-clock.ts`
- `./desktop/main/system-timers.ts`
- `./desktop/main/window-options.ts`
- `./desktop/preload/create-bridge.ts`
- `./desktop/preload/index.ts`
- `./desktop/renderer/app.tsx`
- `./desktop/renderer/api/quicken-helper-client.ts`
- `./desktop/renderer/api/sidecar-status-store.ts`
- `./desktop/renderer/components/sidecar-status-banner.tsx`
- `./desktop/shared/ipc/channels.ts`
- `./desktop/shared/protocol/json-rpc.ts`
- `./desktop/shared/protocol/v1-methods.ts`

Exceptions (type declarations only; absent from `coverage-summary.json` of the coverage run over `tests/desktop`): `desktop/main/ports.ts` and `desktop/shared/ipc/bridge-api.ts`. Each contains only `interface` and `type` declarations and type-only imports or re-exports, so it compiles to no executable statement. No test in UPSTREAM reads `jest.config.cjs`, so no test is updated.

## git diff BASE -- package.json .gitignore

`.gitignore`: no change. `package.json`: added `"main": "dist/desktop/main.cjs"`; scripts `build:desktop` (`npm run build:renderer && vite build -c vite.desktop.config.ts --mode main && vite build -c vite.desktop.config.ts --mode preload`) and `desktop:start` (`npm run build:desktop && electron .`, not executed per D10); `vite.desktop.config.ts` added to the `format`, `format:check`, and `lint` script file lists; devDependencies `@types/node` `^24.19.4`, `ajv` `^8.20.0`, `electron` `^45.6.0` (from [P1-T1]). `tsconfig.json` `include` gains `vite.desktop.config.ts` so the new configuration is type-checked.

## Task check

Prettier (`npm run format:check`) exit 0; ESLint (`npm run lint`) exit 0; tsc exit 0; Jest `tests/desktop/contracts`: 2 suites, 9 tests passed, 0 failed, including `package main is dist/desktop/main.cjs`, `defines build:desktop and desktop:start`, and `electron devDependency uses a caret range`.
