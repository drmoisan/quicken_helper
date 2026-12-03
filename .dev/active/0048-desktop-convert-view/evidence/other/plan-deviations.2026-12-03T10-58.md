# Plan deviations

Timestamp: 2026-12-03T10-58
Command: n/a (record of deviations from the plan, binding per the delegation prompt: conform to the merged code)
EXIT_CODE: 0
Output Summary: Eleven deviations recorded; none adds a new method name, dependency, or edit to a never-edited path.

1. Entry file: the renderer entry is `desktop/renderer/app.tsx` (component `App`). The edit is one import and one render, `ConvertViewHost`.
2. Host component: `desktop/renderer/convert/ConvertViewHost.tsx` builds the adapter from the preload bridge through `hasQuickenHelperApi` and `getQuickenHelperApi` of `desktop/renderer/api/quicken-helper-client.ts` (read-only use). It renders nothing outside the desktop shell. It is an added production file because the entry must stay at one import and one render.
3. Adapter source: `convertApiAdapter.ts` maps the bridge object `QuickenHelperApi` (`desktop/shared/ipc/bridge-api.ts`), not `QuickenHelperClient`, because the client exposes no dialogs and no status.
4. Interface shape: `ConvertApi.invoke` resolves to an outcome `{ ok, result | error }` (the bridge `InvokeOutcome` form) instead of rejecting with `code`, `message`, and `data`. The view also handles a rejected promise as a transport failure.
5. Status: the bridge exposes status; the adapter maps `ready` and `degraded` to `ready`, `fatal` to `fatal`, every other state to `starting`; a failed `getStatus` maps to `fatal`. The G10 fallback (report `ready`) is not needed.
6. Dialog default extension: the bridge dialogs have no default-extension option; the adapter drops it (G8 fallback).
7. Error data names: `-32602` is read from `data.field` or `data.param`; the overwrite case from `data.reason` of `exists` or `output_exists`; failed-task text from `data.detail` then `message` (G3, G4, G6).
8. Result shape: the sidecar result has `output_path`, `transactions_written`, `stats` (object or null) and no `output_format`; the writer log line uses the submitted format (G5).
9. View split: the size contingency of [P2-T3] was taken in advance. `ConvertForm.tsx` (component `ConvertFormFields`), `ProgressPanel.tsx`, and `LogPane.tsx` exist; see deviation-view-split.
10. Test files: the view tests are split into `ConvertView.test.tsx` and `ConvertView.errors.test.tsx` because one file would exceed the 800-line hard limit; shared fakes and helpers are in `tests/desktop/support/convert-view-harness.tsx`. The entry test is `tests/desktop/renderer/app.convert.test.tsx` because `app.test.tsx` already exists.
11. Logging: per the coordinator instruction, no logging code and no logging test were added; every error code, including generic ones, is surfaced in the view.
12. Contract test: schemas are imported as JSON modules (no Node module in the test), and the options for dialogs (`INPUT_DIALOG_OPTIONS`, `outputDialogOptions`) and `parseChoice` live in `convertParams.ts`.
