# Entry test disposition

Timestamp: 2026-12-03T10-58
Command: sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest tests/desktop/renderer/app.test.tsx tests/desktop/renderer/app.status-banner.test.tsx tests/desktop/renderer/app.convert.test.tsx tests/desktop/renderer/mount.test.tsx tests/desktop/renderer/main.test.tsx
EXIT_CODE: 0
Output Summary: Existing tests that import or name the entry (app.tsx): app.test.tsx, app.status-banner.test.tsx, mount.test.tsx, main.test.tsx. New: app.convert.test.tsx.

| Test file | Disposition | Reason |
|---|---|---|
| tests/desktop/renderer/app.test.tsx | unchanged | Unaffected: renders `App` without the bridge, so the host renders nothing. |
| tests/desktop/renderer/app.status-banner.test.tsx | updated | The case "renders the banner when the bridge is present" counts status listeners while mounted. The mounted Convert view adds one status subscription, so the expected count changed from 1 to 2 with a comment; no assertion was removed (the zero count after unmount is unchanged). |
| tests/desktop/renderer/mount.test.tsx | unchanged | Unaffected: no bridge in the jsdom window. |
| tests/desktop/renderer/main.test.tsx | unchanged | Unaffected: no bridge in the jsdom window. |
| tests/desktop/renderer/app.convert.test.tsx | new | Renders the entry over a fake bridge and asserts the Convert form and the Run button; asserts both are absent without the bridge. |

Note: a concurrent child that mounts further views in the same entry may add status subscriptions; its merge must reconcile the count in app.status-banner.test.tsx.
