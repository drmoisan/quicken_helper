# Task Check P2-T5 (Issue #49)

Timestamp: 2026-12-03T11-15
Command: sh SCRATCH/issue-49-taskcheck.sh desktop/renderer/app.tsx tests/desktop/renderer/app.test.tsx jest.config.cjs; sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest tests/desktop/renderer/app.test.tsx tests/desktop/renderer/app.status-banner.test.tsx tests/desktop/renderer/mount.test.tsx tests/desktop/renderer/main.test.tsx
EXIT_CODE: 0
Output Summary: format 0, lint 0, type check 0; 4 suites, 9 tests passed.

- Changed files: desktop/renderer/app.tsx (ROOT), tests/desktop/renderer/app.test.tsx (ROOT_TEST), jest.config.cjs (JEST_CONFIG).
- ROOT edit: a private hook `useMergePort(store)` builds the port once per mount with `createMergeApi(getQuickenHelperApi(window), store)`. It does so only when the banner's status store exists and the bridge is present (MD19). `App` then renders `<MergeApiProvider api={port}><MergeView /></MergeApiProvider>` after the banner. No other line of ROOT changed apart from the doc comment of `App`.
- ROOT_TEST: one new test, `renders the Merge view with a fake client`. It asserts:
  - the Merge region is inside `main`
  - both tabs render, and Categories is disabled
  - the bridge status listener count is still 1, so the status store is reused
- ROOT-dependent tests, per their [P0-T1] dispositions:
  - app.status-banner.test.tsx, mount.test.tsx, and main.test.tsx are unchanged and pass.
  - The banner's `role="status"` queries and the `statusListeners.size` assertion of 1 still hold.
- JEST_CONFIG (MD20 applies):
  - The diff from BASE adds the array `mergeProductionFiles` of exactly eleven `desktop/renderer/merge/` production files and spreads it into the existing per-file map. The map's key form `./<file>` with `{ lines, branches }` is unchanged.
  - Apart from the new array and its comment, the only changed line is the map source, `shellProductionFiles.map` → `[...shellProductionFiles, ...mergeProductionFiles].map`, which is the line the eleven entries are added through. No existing entry, threshold, or other setting changed.
- Debug-only coverage view (not gate evidence): app.tsx is at 100% line and branch coverage.
