# Deviation: Preload Reply and Payload Shape Checks

Timestamp: 2026-12-03T09-25
Task: [P3-T1]

## Plan text

`createBridge(ipc)` unwraps each channel reply, and `onNotification` and `onStatus` listen through the wrapper `(_event, value) => listener(value)`. The plan states `import type` only from `electron`.

## Observed constraint

`ipcRenderer.invoke` returns a value of type `any` in the merged Electron typings, and the IPC port of the bridge types it `unknown` so that no `any` value enters the preload. Turning `unknown` into `SidecarStatus`, `string[] | null`, `string | null`, `InvokeOutcome<unknown>`, or `ProtocolNotification` requires either a type assertion, which `@typescript-eslint/no-unsafe-type-assertion` (enabled in the recorded ESLint configuration) rejects, or a runtime type guard. Typing the listener payload through channel-specific `on` overloads was tried; the test fake `ipcRenderer` (listener arguments typed `unknown[]`) is then not assignable to the port, because function-typed listener parameters are compared strictly.

## Conformed implementation

- `desktop/preload/create-bridge.ts` checks the shape of every reply with type guards (`isInvokeOutcome`, `isSidecarStatus`, `isPathListOrNull`, `isPathOrNull`). A reply that is not an InvokeOutcome rejects with `<channel> returned a malformed reply.`; a successful reply whose `result` has the wrong shape rejects with `<channel> returned a malformed result.`. The planned unwrap rules are unchanged for well-formed replies: `invoke` returns the outcome unchanged, and the other three resolve to `result` or reject with `<channel> failed with code <code>: <message>`.
- The listener wrapper is `(_event, value) => { if (isPayload(value)) listener(value); }`: it passes only the payload, as planned, and drops a payload that is not a v1 notification (`task.progress` or `task.finished` with object params) or a SidecarStatus. The main-process forwarder sends only those shapes, so a well-formed run behaves as planned.
- The port types the listener event `unknown`, so `create-bridge.ts` needs no import from `electron`; `desktop/preload/index.ts` keeps the only (value) Electron import of the preload layer, which the `electron-value-import-outside-entry` rule permits.

## Tests

Added beyond the plan list: `invoke rejects a malformed reply`, `getStatus rejects a malformed reply or result`, `openFile rejects a result that is not a path list`, and `drops a listener payload that does not have the channel shape`. Every planned test title is present.
