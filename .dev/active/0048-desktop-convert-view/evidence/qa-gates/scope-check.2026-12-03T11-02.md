# Scope check

Timestamp: 2026-12-03T11-02
Command: git diff --name-status BASE; git status --porcelain; git diff --name-only BASE -- <never-edited paths>; Grep over desktop/renderer/convert and tests/desktop/renderer for the forbidden tokens; wc -l (BASE is the merge base of origin/epic/gui-modernization-integration and HEAD)
EXIT_CODE: 0
Output Summary: Changed tracked files outside the feature folder are exactly app.tsx, jest.config.cjs, and app.status-banner.test.tsx (the entry, the threshold map, and the entry test disposition). New files are untracked and listed by porcelain status. The never-edited diff lists nothing. No forbidden token appears in desktop/renderer/convert/. Every new file is below 500 logical lines.

## git diff --name-status BASE
- M .dev/active/0048-desktop-convert-view/plan.2026-12-03T01-04.md
- M desktop/renderer/app.tsx
- M jest.config.cjs
- M tests/desktop/renderer/app.status-banner.test.tsx

## git status --porcelain (new files outside the feature folder)
- desktop/renderer/convert/ (convertTypes.ts, convertApi.ts, convertParams.ts, convertErrors.ts, convertState.ts, convertApiAdapter.ts, ConvertView.tsx, ConvertForm.tsx, ProgressPanel.tsx, LogPane.tsx, ConvertViewHost.tsx)
- tests/desktop/renderer/convert/ (convertParams, convertErrors, convertState, convertApiAdapter, convertContract, ConvertView, ConvertView.errors)
- tests/desktop/renderer/app.convert.test.tsx
- tests/desktop/support/convert-view-harness.tsx

## Never-edited paths (quicken_helper/gui_viewers, contracts, desktop/shared, desktop/main, desktop/preload, desktop/renderer/api)
git diff --name-only BASE over those paths: empty.

## Token search
Tokens: from 'electron', from "electron", require(, node:, window.quickenHelper, setTimeout, Date.now, tmp, fetch(, @ts-ignore, eslint-disable.
- desktop/renderer/convert/: no match.
- tests/desktop/renderer/ (new test files): no match. The only match under that tree is the pre-existing tests/desktop/renderer/api/quicken-helper-client.test.ts, which asserts the shell client error text and is not part of this change.

## Logical line counts (wc -l)
convertTypes 85, convertApi 50, convertParams 173, convertErrors 208, convertState 437, convertApiAdapter 84, ConvertView 193, ConvertForm 265, ProgressPanel 119, LogPane 21, ConvertViewHost 24; tests: convertParams 240, convertErrors 326, convertState 637, convertApiAdapter 282, convertContract 129, ConvertView 478, ConvertView.errors 313, app.convert 49, convert-view-harness 161; app.tsx 59, jest.config.cjs 140. All below 700; every production file below 500.
