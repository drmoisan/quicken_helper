# Coverage threshold map

Timestamp: 2026-12-03T10-58
Command: n/a (edit of jest.config.cjs per [P2-T6]; checked by the task check artifact task-check.P2-T6)
EXIT_CODE: 0
Output Summary: [P0-T1] recorded a per-file map (array shellProductionFiles feeding perFileThresholds, plus the glob key). The skip branch does not apply. A second array, convertViewProductionFiles, was added and merged into perFileThresholds with the same thresholds read from CLAUDE.md; no existing entry changed and no file is excluded.

Entries added (line and branch thresholds from CLAUDE.md):
- desktop/renderer/convert/ConvertForm.tsx
- desktop/renderer/convert/ConvertView.tsx
- desktop/renderer/convert/ConvertViewHost.tsx
- desktop/renderer/convert/LogPane.tsx
- desktop/renderer/convert/ProgressPanel.tsx
- desktop/renderer/convert/convertApiAdapter.ts
- desktop/renderer/convert/convertErrors.ts
- desktop/renderer/convert/convertParams.ts
- desktop/renderer/convert/convertState.ts
- desktop/renderer/convert/convertTypes.ts

desktop/renderer/convert/convertApi.ts holds types only (no executable statements) and has no entry, as for desktop/shared/ipc/bridge-api.ts.
