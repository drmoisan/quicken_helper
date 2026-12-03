# Upstream reconciliation

Timestamp: 2026-12-03T10-39
Command: Read of contracts/sidecar-protocol/v1/{methods/convert.run.schema.json,errors.schema.json,common.schema.json,examples/*}, desktop/shared/{ipc/bridge-api.ts,protocol/v1-methods.ts}, desktop/renderer/{app.tsx,mount.tsx,main.tsx,api/*}, jest.config.cjs, package.json, quicken_helper/sidecar/{payloads.py,handlers_session.py,tasks.py}
EXIT_CODE: 0
Output Summary: Ten G rows reconciled; five toolchain facts recorded. Four rows differ from the spec; each is absorbed in one of convertTypes.ts, convertParams.ts, convertErrors.ts, convertApiAdapter.ts. No source file was edited. No new method name is introduced.

## G rows (spec `## Required Upstream Payload Fields`)

| # | Result | Detail | Absorbing file |
|---|---|---|---|
| G1 | matches | `convert.run` params schema has `input_path`, `output_path`, `output_format`, `csv_profile`, `explode_splits`, `date_from`, `date_to`, `payee_queries`, `payee_match_mode`, `payee_case_sensitive`, `payee_combine`, `encoding`, `overwrite`; `additionalProperties: false`. | none |
| G2 | matches | Enums in schema equal the spec constants (`csv`,`qif`; `default`,`quicken-windows`,`quicken-mac`; six match modes; `any`,`all`). No handshake `capabilities`; constants apply. | none |
| G3 | differs | The sidecar answers `-32602` with `data = {param, reason}` (`quicken_helper/sidecar/payloads.py`), not `data.field`. Fallback applied: `describeError` reads `data.field` and, when absent, `data.param`. | convertErrors.ts |
| G4 | differs | The overwrite check answers `-32003` with `data = {path, reason: "exists"}` (`handlers_session.py`, `check_output_free`), not `output_exists`. Fallback applied: `reason` equal to `exists` or containing `output_exists`, or a message containing `output_exists`, starts the confirm flow; the path comes from `data.path`, then the submitted path. | convertErrors.ts |
| G5 | differs | Result schema has `output_path`, `transactions_written`, `stats` (object or null); no `output_format`. Fallback applied: a missing field is omitted from the log; the writer line uses the submitted format; `stats: null` omits parse lines. | convertTypes.ts (result shape), convertErrors.ts / convertState.ts via the result type |
| G6 | differs | Failed `error` carries `data = {detail, step}` (`tasks.py`) and a fixed `message` (`io_error`, `input_parse_error`). Fallback applied: banner text uses `data.detail` when it is a string, else `message`; `data.step` adds a step prefix. | convertErrors.ts |
| G7 | matches | `task.progress` has `task_id`, `fraction` (number or null), `message`. | none |
| G8 | differs | Bridge dialogs are `openFile(OpenFileOptions): Promise<string[] \| null>` and `saveFile(SaveFileOptions): Promise<string \| null>`; options `title`, `defaultPath`, `filters`, `multiple`; no default-extension option. Fallback applied: the adapter takes the first returned path, maps title and filters, drops the default extension (carried as the `defaultPath` extension hint only when no path is set: dropped). | convertApiAdapter.ts |
| G9 | matches | `task.cancel` result `{task_id, cancel_requested: true}`; `-32005` answered for an unknown task; the view ignores it and any rejected cancel. | none |
| G10 | differs | The bridge exposes `getStatus()` and `onStatus()` with states `stopped`, `stopping`, `starting`, `handshaking`, `ready`, `degraded`, `restarting`, `fatal`. Adapter maps `ready` and `degraded` to `ready`, `fatal` to `fatal`, all others to `starting`. A rejected `getStatus` maps to `fatal`. | convertApiAdapter.ts |

(The G row count is ten; G3, G4, G5, G6, G8, G10 are listed as differing and are absorbed as stated.)

## Toolchain facts

1. Renderer application entry: `desktop/renderer/app.tsx` (component `App`; mounted by `mount.tsx` via `main.tsx`). The shell has no `desktop/renderer/index.tsx` or `src/` layout; deviation from the plan's generic wording is recorded in plan-deviations.
2. Existing tests that import or name the entry: `tests/desktop/renderer/app.test.tsx`, `tests/desktop/renderer/app.status-banner.test.tsx`, `tests/desktop/renderer/mount.test.tsx`, `tests/desktop/renderer/main.test.tsx`.
3. Jest `coverageThreshold` form: a glob key `./desktop/**/*.{ts,tsx}` (85 lines, 75 branches read from CLAUDE.md) plus a per-file map built from the array `shellProductionFiles`. Every new production file is therefore already held to both thresholds by the glob; per-file entries are added for the convert files.
4. Coverage reporter writing the JSON summary: `json-summary` to `artifacts/typescript/coverage/coverage-summary.json` (also `text` and `lcov`).
5. Launcher suite name for Jest: `jest` (`sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest`; coverage via `--coverage`). Root scripts: `format:check`, `lint`, `typecheck`, `lint:arch` (dependency-cruiser), `test:unit`, `test:unit:coverage`.

Shell client signature: the adapter maps the bridge object `QuickenHelperApi` (`desktop/shared/ipc/bridge-api.ts`, as returned by `getQuickenHelperApi(window)` of `desktop/renderer/api/quicken-helper-client.ts`), because `QuickenHelperClient` exposes neither dialogs nor status.
