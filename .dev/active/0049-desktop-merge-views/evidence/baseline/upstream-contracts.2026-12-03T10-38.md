# Upstream Contracts Record (Issue #49, [P0-T1])

Timestamp: 2026-12-03T10-38
Command: git ls-files contracts/sidecar-protocol/v1 desktop tests/desktop; Read of the method, notification, common, and errors schemas and examples; Read of desktop/shared/ipc/bridge-api.ts, desktop/shared/protocol/v1-methods.ts, desktop/shared/ipc/channels.ts, desktop/renderer/api/quicken-helper-client.ts, desktop/renderer/api/sidecar-status-store.ts, desktop/renderer/app.tsx, desktop/renderer/mount.tsx, package.json, jest.config.cjs, .dependency-cruiser.cjs, eslint.config.mjs, tsconfig.json
EXIT_CODE: 0
Output Summary: Upstream PRs #51, #52, and #53 are merged into the base (BASE = merge base of origin/epic/gui-modernization-integration and HEAD, equal to HEAD at task start). Every spec payload field reconciles to an upstream name; no field is ABSENT. ROOT = desktop/renderer/app.tsx; ROOT_TEST = tests/desktop/renderer/app.test.tsx; JEST_CONFIG = jest.config.cjs; MD20 applies.

## Contract Files

`contracts/sidecar-protocol/v1/`: `common.schema.json`, `envelope.schema.json`, `errors.schema.json`, `methods/` (16 method schemas: convert.run, match.categories.{list,pair,run,unpair}, match.transactions.{list,pair,run,unpair}, session.{load_excel,load_qif,save}, system.{handshake,ping,shutdown}, task.cancel), `notifications/` (task.finished, task.progress), `examples/` (56 request, response, finished, and error examples).

TypeScript types: `desktop/shared/protocol/v1-methods.ts` (`MethodMap`, `NotificationMap`, `ErrorCode`, `Transaction`, `BankTransaction`, `ExcelTransaction`, `TransactionPair`, `CategoryRow`, `CategoryPair`, `TaskFinishedParams`, `TaskError`, `TaskRef`) pinned to the schemas by `tests/desktop/contracts/protocol-v1.contract.test.ts`.

Long-running methods (result `TaskRef` `{ task_id }`, outcome by `task.finished`): `session.load_qif`, `session.load_excel`, `session.save`, `match.transactions.run`, `match.categories.run`. Direct methods (result in the response): `match.transactions.list`, `match.transactions.pair`, `match.transactions.unpair`, `match.categories.list`, `match.categories.pair`, `match.categories.unpair`, `task.cancel`.

## errors.schema.json

Error object `{ code, message, data? }`, `additionalProperties: false`. Codes: -32700, -32600, -32601, -32602, -32603, -32001 to -32007. `message` is a fixed constant per code (`parse error`, `invalid request`, `method not found`, `invalid params`, `internal error`, `protocol_version_mismatch`, `invalid_state`, `io_error`, `input_parse_error`, `task_not_found`, `task_cancelled`, `busy`). Detail text travels in `data` (example `error.32003.json` and `task.finished.failed.json` carry `data.detail`).

## Bridge and Client Types

- Bridge `QuickenHelperApi` (`desktop/shared/ipc/bridge-api.ts`, exposed by `desktop/preload/` as `window.quickenHelper`): `invoke(method: RendererMethod, params: unknown): Promise<InvokeOutcome<unknown>>`; `onNotification(listener: (n: ProtocolNotification) => void): () => void`; `onStatus(listener: (s: SidecarStatus) => void): () => void`; `getStatus(): Promise<SidecarStatus>`; `openFile(options: OpenFileOptions): Promise<string[] | null>`; `saveFile(options: SaveFileOptions): Promise<string | null>`.
- Dialog options: `OpenFileOptions { title?, defaultPath?, filters?: readonly FileFilter[], multiple? }`; `SaveFileOptions { title?, defaultPath?, filters? }`; `FileFilter { name: string; extensions: readonly string[] }` with extensions written without a dot (`qif`, `xlsx`).
- `onNotification` returns an unsubscribe function `() => void`.
- D4 errors: `invoke` does not reject. It resolves `InvokeOutcome` = `{ ok: true, result }` or `{ ok: false, error: InvokeError { code, message, data? } }` (decision 1 of the shell: Electron passes only `message` for a thrown handler error). A rejection is not part of the contract and is treated by the merge views as internal error -32603.
- Renderer client: `QuickenHelperClient` (`desktop/renderer/api/quicken-helper-client.ts`) with `call`, `onTaskProgress`, `onTaskFinished`, `onInFlightTasksCancelled`; `getQuickenHelperApi(window)` and `hasQuickenHelperApi(window)`.
- Sidecar status: `SidecarStatus` discriminated on `state` (`stopped`, `stopping`, `starting`, `handshaking`, `ready`, `degraded`, `restarting`, `fatal`). The renderer exposes it through `createSidecarStatusStore(api)` (`desktop/renderer/api/sidecar-status-store.ts`): `subscribe(onChange)`, `getSnapshot(): StatusSnapshot | null` (`StatusSnapshot` adds `unavailable`; null before the first status), `dispose()`. Changes arrive through `onStatus`; the initial value through `getStatus`. React consumes it with `useSyncExternalStore`.

## Root, Tests, and Configuration

- `ROOT` = `desktop/renderer/app.tsx` (component `App`, props `title`, `statusStore?`). `ROOT_TEST` = `tests/desktop/renderer/app.test.tsx`.
- `package.json` scripts: `format` (`prettier --write ...`), `format:check` (`prettier --check desktop tests/desktop ...`), `lint` (`eslint desktop tests/desktop ...`), `typecheck` (`tsc --noEmit`), `lint:arch` (`depcruise --config .dependency-cruiser.cjs desktop`), `arch:violation-fixture`, `test:unit` (`node run-jest.cjs`), `test:unit:coverage` (`node run-jest.cjs --coverage`), `build:renderer`, `build:desktop`, `desktop:start`. Check forms: `npx prettier --check <files>`, `npx eslint <files>`, `npx tsc --noEmit`, `npx depcruise --config .dependency-cruiser.cjs desktop`.
- `JEST_CONFIG` = `jest.config.cjs`. `testEnvironment: "node"`; `.tsx` renderer tests opt into jsdom with a `@jest-environment jsdom` docblock; `ts-jest` with `jsx: react-jsx`. `collectCoverage` is not set (selection runs collect no coverage; `--coverage=false` is not needed). `coverageDirectory: artifacts/typescript/coverage`; `coverageReporters: ["text", "json-summary", "lcov"]` (json-summary present). `coverageThreshold` holds a glob key `./desktop/**/*.{ts,tsx}` and explicit `./desktop/...` per-file entries built from the array `shellProductionFiles`; there is no `global` key, so MD20 applies: eleven explicit entries are added in [P2-T5] in the `./desktop/...` key form.
- React Testing Library (`@testing-library/react` 16, `@testing-library/dom`, `@testing-library/jest-dom`) and `jest-environment-jsdom` are installed. `@testing-library/user-event` is not installed, so tests use `fireEvent`.
- dependency-cruiser rule `renderer-only-renderer-and-shared` and `renderer-no-node-builtins` apply to `desktop/renderer/merge/`.

## ROOT-Dependent Tests and Dispositions for [P2-T5]

| Test file | Names ROOT | Disposition |
|---|---|---|
| `tests/desktop/renderer/app.test.tsx` (ROOT_TEST) | imports `App` | Unchanged existing test (no bridge, so no Merge view is rendered and the heading assertion holds); the new test `renders the Merge view with a fake client` is added. |
| `tests/desktop/renderer/app.status-banner.test.tsx` | imports `App` | Unchanged: the merge wiring reuses the same status store (no second `onStatus` listener, so `statusListeners.size` stays 1), and the merge views render no `role="status"` element and render `role="alert"` only while an alert exists. |
| `tests/desktop/renderer/mount.test.tsx` | imports `mountApp`, which renders `App` | Unchanged: jsdom has no bridge, so the heading assertion holds. |
| `tests/desktop/renderer/main.test.tsx` | mocks `mount` | Unchanged: `mount` is mocked. |
| `tests/desktop/main/index.test.ts`, `tests/desktop/main/python-command.test.ts` | match the text search only (main-process `app` object) | Unaffected. |

## Reconciliation Table (spec `## Required Upstream Payload Fields`)

| Method / notification | Spec name | Upstream name |
|---|---|---|
| `session.load_qif` | `path` (param) | `path` |
| `session.load_qif` | `result.transaction_count` | `result.transaction_count` (in `task.finished`) |
| `session.load_qif` | `result.parse_stats.transactions_parsed`, `.lines_read`, `.transactions_skipped`, `.errors[]` | `result.stats.transactions_parsed`, `.lines_read`, `.transactions_skipped`, `.errors[]` (`stats` may be null) |
| `session.load_excel` | `path` (param) | `path` |
| `session.load_excel` | `result.transaction_count` (groups), `result.row_count` | `result.transaction_count`, `result.row_count` (also `group_count`) |
| `match.transactions.run` | `min_score` (optional param) | `min_score` (not sent, MD15) |
| `match.transactions.run` | `result.pair_count`, `result.unmatched_bank_count`, `result.unmatched_excel_count` | same names |
| `match.transactions.list` | `bank[]`: `date`, `amount`, `payee`, `memo`, `category` | same names (`date` is `string \| null`) |
| `match.transactions.list` | `excel[]`: `id` | `txn_id` |
| `match.transactions.list` | `excel[]`: `date`, `amount`, `memo`, `split_count` | same names |
| `match.transactions.list` | `excel[]`: `first_split.memo`, `first_split.category` | `splits[0].memo`, `splits[0].category` (empty when `splits` is empty) |
| `match.transactions.list` | (details) rationale | `excel[].rationale` |
| `match.transactions.list` | `pairs[]`: `bank_index`, `excel_index` | same names |
| `match.transactions.list` | `explain_bank_index` (param) | `include_reasons: true` (param; the list carries every unmatched bank row's reason) |
| `match.transactions.list` | `result.reason` | `bank[].nonmatch_reason` of the row whose `index` equals the stored bank index |
| `match.transactions.pair` | `bank_index`, `excel_index` | same names |
| `match.transactions.unpair` | `bank_index` and/or `excel_index` | same names |
| `match.categories.run` | `threshold` (optional param) | `threshold` (not sent, MD15) |
| `match.categories.run` | `result.pair_count` | `result.pair_count` |
| `match.categories.run` | `result.qif_count`, `result.excel_count` | `result.unmatched_qif_count`, `result.unmatched_excel_count`; the QIF and Excel totals are `unmatched + pair_count` |
| `match.categories.list` | `qif[]`, `excel[]`: `index`, `name`; `pairs[]`: `excel_index`, `qif_index` | same names |
| `match.categories.pair` | `excel_index`, `qif_index` | same names |
| `match.categories.unpair` | `excel_index` | same name |
| `session.save` | `target` `"qif"` | `target` `"merged_qif"` |
| `session.save` | `target` `"excel_categories"` | `target` `"normalized_excel"` |
| `session.save` | `path` | `output_path` |
| `session.save` | `only_matched`, `overwrite` | same names |
| `session.save` | `result.path`, `result.transaction_count` | `result.output_path`, `result.transactions_written` (nullable) |
| `task.cancel` | `task_id` | `task_id` |
| `task.finished` | `error.code`, `error.message`, `error.data` | same names; `message` is the fixed code name, detail in `data.detail` |
| Bridge (D7) | `onNotification(listener)` returns unsubscribe | returns `() => void` (MD18 path kept for a port that returns nothing) |
| Bridge (D7) | `openFile({ title, filters })` returning `string` or `null` | returns `string[] \| null`; the first path is used |
| Bridge (D7) | `saveFile({ title, defaultPath, filters })` returning `string` or `null` | same shape |
| Bridge (D7) | `invoke(method, params)` rejecting with a D4 error | resolves `InvokeOutcome` `{ ok: false, error }` |
| Shell API client | status values `starting`, `ready`, `restarting`, `fatal` | `SidecarStatus.state` (eight values) plus `unavailable` and null through `SidecarStatusStore`; actions are enabled only at `ready` |

No spec field is `ABSENT`; `FEATURE/evidence/other/upstream-fallbacks.<timestamp>.md` records that no fallback applies.
