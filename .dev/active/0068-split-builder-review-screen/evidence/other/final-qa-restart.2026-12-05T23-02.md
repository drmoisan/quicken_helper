# Final QA restart — duplicate region name (P5)

Timestamp: 2026-12-05T23-02
Command: sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest tests/desktop/renderer/app.test.tsx tests/desktop/renderer/review
EXIT_CODE: 0
Output Summary: Finding fixed before the self-review; the final QA loop restarts from P5-T1. Jest selection after the fix: 8 suites, 70 tests passed, 0 failed.

## Finding

- Location: `desktop/renderer/review/ReviewView.tsx`, `ReviewView` return element (`<section aria-label="Review">`), and `desktop/renderer/orders/OrdersView.tsx`, `OrdersView` inner section `<section aria-label="Review">` (merged by child #64, not changed here).
- Rule: WAI-ARIA landmark guidance; when a page holds several landmarks of one role, each needs a unique accessible name. `app.tsx` mounts both views in one `main`, so the page held two `region` landmarks named `Review`, and an assistive-technology landmark list could not tell them apart. The spec (SB28) does not fix the region name; the plan text of P4-T2 ("one region named `Review`") required a single region for the view.
- Classification: accessibility defect against the landmark rule, not a spec deviation.

## Fix

- `ReviewView` region renamed to `Split review`, with a comment stating why. `OrdersView` is unchanged (outside this child's file set).
- New test `tests/desktop/renderer/app.test.tsx` `renders the Split review view with a region name distinct from the Orders review`: asserts the `Split review` region inside `main`, that the single region named `Review` is inside the `Orders` region (so the name occurs once), and that the status-listener count stays 2.
- Deviation from plan wording: P4-T2 names the region `Review`; the region is now `Split review`. No acceptance criterion of `spec.md` or `user-story.md` names the region.

## Restart

- Restart reason: tracked files changed after P5-T4 (`desktop/renderer/review/ReviewView.tsx`, `tests/desktop/renderer/app.test.tsx`).
- Trigger files: `desktop/renderer/review/ReviewView.tsx`, `tests/desktop/renderer/app.test.tsx`.
- Tier CURRENT: the restart is a full pass of P5-T1 to P5-T4.
