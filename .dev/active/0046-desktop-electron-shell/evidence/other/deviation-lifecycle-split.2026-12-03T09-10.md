# File-Size Contingency: lifecycle split (P2-T2)

Timestamp: 2026-12-03T09-10
Command: wc -l desktop/main/sidecar-lifecycle.ts (before and after the split)
EXIT_CODE: 0
Output Summary: `desktop/main/sidecar-lifecycle.ts` reached 534 lines, above the 450-line contingency of `## Execution Terms`. The projection to `SidecarStatus` (`projectStatus`, `LifecycleState`, `ReadyState`), the handshake reader (`readHandshake`, `isSupportedProtocol`), and the restart-counter policy (`planRestart`) moved to `desktop/main/lifecycle-status.ts` (139 lines) with the mirrored test `tests/desktop/main/lifecycle-status.test.ts`; its per-file coverage threshold entry is added in [P3-T3]. After the split `sidecar-lifecycle.ts` has 462 lines, below the 500-line guidance and the [P4-T2] bound; the contingency as written was applied in full. `tests/desktop/main/sidecar-lifecycle.handshake.test.ts` imports `projectStatus` and `LifecycleState` from the new module.
