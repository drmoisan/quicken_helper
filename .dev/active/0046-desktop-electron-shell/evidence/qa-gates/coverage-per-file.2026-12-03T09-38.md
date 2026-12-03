# Coverage Per File

Timestamp: 2026-12-03T09-38
Command: node SCRATCH/issue-46-coverage.mjs --files <the 22 per-file threshold entries of jest.config.cjs>; node SCRATCH/issue-46-coverage.mjs --compare phase0
EXIT_CODE: 0
Output Summary: Both commands read `artifacts/typescript/coverage/coverage-summary.json` from the full run in `final-qc-jest.2026-12-03T09-38.md`. Thresholds: lines >= 85%, branches >= 75% (`## Coverage Thresholds` of `CLAUDE.md`). All 22 files PASS (`--files` exit 0). The Phase 0 comparison reports no repo-wide or per-file drop (`--compare` exit 0). Type-only modules without a coverage entry: `desktop/main/ports.ts`, `desktop/shared/ipc/bridge-api.ts`.

## Per-file threshold entries (final run)

| File | Phase 0 lines / branches | Final lines | Final branches | Result |
|---|---|---|---|---|
| `desktop/main/console-logger.ts` | new file | 100 | 100 | PASS |
| `desktop/main/dialog-adapter.ts` | new file | 100 | 100 | PASS |
| `desktop/main/index.ts` | new file | 100 | 100 | PASS |
| `desktop/main/ipc-handlers.ts` | new file | 100 | 100 | PASS |
| `desktop/main/json-rpc-client.ts` | new file | 100 | 100 | PASS |
| `desktop/main/lifecycle-status.ts` | new file | 100 | 100 | PASS |
| `desktop/main/ndjson-framer.ts` | new file | 100 | 100 | PASS |
| `desktop/main/notification-forwarder.ts` | new file | 100 | 100 | PASS |
| `desktop/main/python-command.ts` | new file | 100 | 100 | PASS |
| `desktop/main/sidecar-lifecycle.ts` | new file | 100 | 100 | PASS |
| `desktop/main/system-clock.ts` | new file | 100 | 100 | PASS |
| `desktop/main/system-timers.ts` | new file | 100 | 100 | PASS |
| `desktop/main/window-options.ts` | new file | 100 | 100 | PASS |
| `desktop/preload/create-bridge.ts` | new file | 100 | 100 | PASS |
| `desktop/preload/index.ts` | new file | 100 | 100 | PASS |
| `desktop/renderer/app.tsx` | 100 / 100 | 100 | 100 | PASS |
| `desktop/renderer/api/quicken-helper-client.ts` | new file | 100 | 100 | PASS |
| `desktop/renderer/api/sidecar-status-store.ts` | new file | 100 | 100 | PASS |
| `desktop/renderer/components/sidecar-status-banner.tsx` | new file | 100 | 100 | PASS |
| `desktop/shared/ipc/channels.ts` | new file | 100 | 100 | PASS |
| `desktop/shared/protocol/json-rpc.ts` | new file | 100 | 100 | PASS |
| `desktop/shared/protocol/v1-methods.ts` | new file | 100 | 100 | PASS |

## Phase 0 comparison (`--compare phase0`)

| Entry | Phase 0 lines | Final lines | Phase 0 branches | Final branches | Result |
|---|---|---|---|---|---|
| total | 100 | 100 | 100 | 100 | OK |
| `desktop/renderer/app.tsx` | 100 | 100 | 100 | 100 | OK |
| `desktop/renderer/main.tsx` | 100 | 100 | 100 | 100 | OK |
| `desktop/renderer/mount.tsx` | 100 | 100 | 100 | 100 | OK |
| `desktop/shared/clock.ts` | 100 | 100 | 100 | 100 | OK |

The first final-QA pass (2026-12-03T09-34) had every per-file entry PASS but the total at 99.83 lines and 98.65 branches, which `--compare` reported as a drop; the remediation and restart are recorded in `final-qc-jest.2026-12-03T09-38.md`.
