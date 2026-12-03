# Deviation: `Clock` port reuses the merged shared `Clock`; `Timers` method name

Timestamp: 2026-12-03T09-04
Command: Grep desktop/shared for exported names (recorded in upstream-presence.2026-12-03T08-51.md)
EXIT_CODE: 0
Output Summary: The toolchain child (PR #51) already defines `Clock` (`now(): Date`) in `desktop/shared/clock.ts`. `desktop/main/ports.ts` re-exports that type (`export type { Clock }`) instead of declaring a second `Clock`, so one clock contract exists in the repository. The `Timers` port exposes `schedule(callback, delayMs): TimerHandle` with `TimerHandle.cancel()` rather than methods named `setTimeout`/`clearTimeout`, because the plan's [P4-T2] Grep for `setTimeout` must match only `system-timers.ts` and `system-clock.ts`, and the ESLint determinism selector `MemberExpression[property.name=/^(setTimeout|setInterval)$/]` would report any `timers.setTimeout(...)` call.

## Additional port types

`ports.ts` also holds the IPC port types `IpcInvokeEventLike`, `IpcInvokeHandler`, and `IpcMainLike`, so the support fake `tests/desktop/support/fake-ipc-main.ts` created in [P2-T1] can type itself before `ipc-handlers.ts` exists. `ERROR_MESSAGES` (the fixed D4 message per code from `errors.schema.json`) was added to `desktop/shared/protocol/v1-methods.ts` so shell error outcomes use the schema messages; its mirrored test gained `ERROR_MESSAGES holds the errors.schema.json message of every code`.
