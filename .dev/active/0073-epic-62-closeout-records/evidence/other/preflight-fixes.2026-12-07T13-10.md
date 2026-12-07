# Preflight fixes

Timestamp: 2026-12-07T13-10
Plan: .dev/active/0073-epic-62-closeout-records/plan.2026-12-07T07-58.md

- P1-T1: the task and acceptance named child pull requests 63 to 70; the children were fast-mode direct merges with no pull request, and the order differed from the status page. Reworded to features, in status-page order; the existence check now includes the ancestor check; the stale "Not opened" section of the page is named for correction.
- P1-T2: acceptance "resolves on origin/main" is replaced by existence plus ancestor of origin/main, because several ids in the page are not ancestors of origin/main; the reference merge is pull request 57.
- P2-T5: the path `.dev/templates/policy_audit/` does not exist in the repository; the checklist source is now the committed self-review precedent and the policy-audit-template-usage skill.
