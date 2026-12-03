# coverage-per-file

Timestamp: 2026-12-03T11-02
Command: sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest --coverage (summary read from artifacts/typescript/coverage/coverage-summary.json of the final-qc-jest run)
EXIT_CODE: 0
Output Summary: see the tables; compared with SCRATCH/issue-48-jest-phase0.json

Repository totals (lines / branches / statements / functions): post 100 / 100 / 100 / 100; Phase 0 baseline 100 / 100 / 100 / 100

| File | Lines % | Branches % | Statements | Baseline lines % | Baseline branches % |
|---|---|---|---|---|---|
| desktop/main/console-logger.ts | 100 | 100 | 10 | 100 | 100 |
| desktop/main/dialog-adapter.ts | 100 | 100 | 20 | 100 | 100 |
| desktop/main/index.ts | 100 | 100 | 47 | 100 | 100 |
| desktop/main/ipc-handlers.ts | 100 | 100 | 47 | 100 | 100 |
| desktop/main/json-rpc-client.ts | 100 | 100 | 46 | 100 | 100 |
| desktop/main/lifecycle-status.ts | 100 | 100 | 22 | 100 | 100 |
| desktop/main/ndjson-framer.ts | 100 | 100 | 36 | 100 | 100 |
| desktop/main/notification-forwarder.ts | 100 | 100 | 10 | 100 | 100 |
| desktop/main/python-command.ts | 100 | 100 | 11 | 100 | 100 |
| desktop/main/sidecar-lifecycle.ts | 100 | 100 | 176 | 100 | 100 |
| desktop/main/system-clock.ts | 100 | 100 | 2 | 100 | 100 |
| desktop/main/system-timers.ts | 100 | 100 | 4 | 100 | 100 |
| desktop/main/window-options.ts | 100 | 100 | 15 | 100 | 100 |
| desktop/preload/create-bridge.ts | 100 | 100 | 39 | 100 | 100 |
| desktop/preload/index.ts | 100 | 100 | 3 | 100 | 100 |
| desktop/renderer/api/quicken-helper-client.ts | 100 | 100 | 22 | 100 | 100 |
| desktop/renderer/api/sidecar-status-store.ts | 100 | 100 | 29 | 100 | 100 |
| desktop/renderer/app.tsx | 100 | 100 | 14 | 100 | 100 |
| desktop/renderer/components/sidecar-status-banner.tsx | 100 | 100 | 18 | 100 | 100 |
| desktop/renderer/convert/ConvertForm.tsx | 100 | 100 | 24 | n/a (new file) | n/a (new file) |
| desktop/renderer/convert/ConvertView.tsx | 100 | 100 | 67 | n/a (new file) | n/a (new file) |
| desktop/renderer/convert/ConvertViewHost.tsx | 100 | 100 | 8 | n/a (new file) | n/a (new file) |
| desktop/renderer/convert/LogPane.tsx | 100 | 100 | 2 | n/a (new file) | n/a (new file) |
| desktop/renderer/convert/ProgressPanel.tsx | 100 | 100 | 11 | n/a (new file) | n/a (new file) |
| desktop/renderer/convert/convertApiAdapter.ts | 100 | 100 | 24 | n/a (new file) | n/a (new file) |
| desktop/renderer/convert/convertErrors.ts | 100 | 100 | 61 | n/a (new file) | n/a (new file) |
| desktop/renderer/convert/convertParams.ts | 100 | 100 | 38 | n/a (new file) | n/a (new file) |
| desktop/renderer/convert/convertState.ts | 100 | 100 | 104 | n/a (new file) | n/a (new file) |
| desktop/renderer/convert/convertTypes.ts | 100 | 100 | 5 | n/a (new file) | n/a (new file) |
| desktop/renderer/main.tsx | 100 | 100 | 2 | 100 | 100 |
| desktop/renderer/mount.tsx | 100 | 100 | 10 | 100 | 100 |
| desktop/shared/clock.ts | 100 | 100 | 6 | 100 | 100 |
| desktop/shared/ipc/channels.ts | 100 | 100 | 12 | 100 | 100 |
| desktop/shared/protocol/json-rpc.ts | 100 | 100 | 13 | 100 | 100 |
| desktop/shared/protocol/v1-methods.ts | 100 | 100 | 7 | 100 | 100 |

desktop/renderer/convert/convertApi.ts holds types only and has no executable statements; it does not appear in the summary.
Files below threshold or below baseline: none
