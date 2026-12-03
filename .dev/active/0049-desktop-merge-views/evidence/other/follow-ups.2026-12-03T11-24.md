# Follow-ups (Issue #49)

Timestamp: 2026-12-03T11-24
Command: review of spec MD14, the latest upstream-fallbacks artifact (upstream-fallbacks.2026-12-03T10-38.md), and the execution record
EXIT_CODE: 0
Output Summary: There is one required follow-up (MD14, list export) and one observation from implementation. No upstream-field fallback was applied, because no field was ABSENT.

| ID | Follow-up | Source | Reason |
|---|---|---|---|
| FU-1 | Add list export to the Merge views (Tk per-list "Export…", `_export_listbox`). This requires a protocol method or bridge write path that D3 does not provide. | spec MD14; `## Parity Table` row "Per-list Export…" | The sandboxed renderer has no file write path, and D3 has no export method. The control is omitted in this feature. |
| FU-2 | Decide how `useSidecarTask` should resolve an in-flight task when the sidecar restarts. Today the hook waits for a `task.finished` notification, which a restarted sidecar never sends for a task of the previous process. The task does stay cancellable, and the actions stay disabled while the status is `restarting`. | implementation observation ([P1-T4], [P2-T2]) | The protocol and the status store expose no task-invalidation signal on restart. Resolving such tasks as failed needs an upstream decision about which signal to use. |

## Upstream-field fallbacks

None. The latest upstream-fallbacks artifact records no ABSENT field. Its reconciled substitutions all state "None required".
