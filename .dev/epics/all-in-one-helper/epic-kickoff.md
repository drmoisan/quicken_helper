# Epic Kickoff: all-in-one-helper

Planned by epic-planner on 2026-12-04T12:12:00Z. All child features are prepared: issues promoted, active
folders created, research complete, spec/user-story written, atomic plans approved, preflight
ALL CLEAR. Planning state: artifacts/orchestration/epic-planner-state.json (branch:
epic/all-in-one-helper-integration). Epic issue: #62.

Fast mode: `fast_mode: true` and `child_ci: integration_only` are recorded in the manifest
frontmatter. Children open no pull request and merge directly into the integration branch on local
final-QC evidence and a concurrent review; the integration pull request into `main` requires a
green `CI` run. `model_budget.fable_policy: available.`

Held: child 9 (return route to Quicken) is not part of this run; see
`.dev/potential/2026-12-03-quicken-return-route.md`.

Before the first child executes, read `## Execution Instructions` in
`.dev/epics/all-in-one-helper/epic.md`: the review templates under `.dev/templates/policy_audit/`
do not exist in this repository and must be staged, and plans #64, #66, and #68 share test file
base names that the later child renames at Phase 0.

## Invocation Prompt

Run `/epic-run all-in-one-helper` to execute this epic, or paste the prompt below.

Use the epic-orchestrator subagent to execute the prepared epic at
.dev/epics/all-in-one-helper/epic.md. The integration branch
epic/all-in-one-helper-integration already contains every prepared feature folder and approved atomic
plan; child features resume at atomic execution from their committed plan-path rather than
re-planning. Execute per the epic-orchestrate skill: wave-scheduled child orchestrator runs in
isolated worktrees, merge-on-green fan-in to the integration branch, and the final
integration-to-main PR. Fast mode: true. Child CI: integration_only. model_budget.fable_policy: available.
epic_issue_num: 62.

## Feature Summary

| issue_num | feature_folder | wave | complexity | plan-path |
| --- | --- | --- | --- | --- |
| 63 | .dev/active/0063-storage-settings-foundation | 0 | C3 | .dev/active/0063-storage-settings-foundation/plan.2026-12-03T12-07.md |
| 67 | .dev/active/0067-category-configuration | 1 | C3 | .dev/active/0067-category-configuration/plan.2026-12-03T12-08.md |
| 64 | .dev/active/0064-order-model-matcher | 1 | C3 | .dev/active/0064-order-model-matcher/plan.2026-12-03T12-07.md |
| 65 | .dev/active/0065-amazon-export-adapter | 2 | C2 | .dev/active/0065-amazon-export-adapter/plan.2026-12-03T12-08.md |
| 66 | .dev/active/0066-llm-categorizer-rules | 2 | C4 | .dev/active/0066-llm-categorizer-rules/plan.2026-12-03T12-08.md |
| 68 | .dev/active/0068-split-builder-review-screen | 3 | C3 | .dev/active/0068-split-builder-review-screen/plan.2026-12-03T12-08.md |
| 69 | .dev/active/0069-target-walmart-sync-receipts | 2 | C4 | .dev/active/0069-target-walmart-sync-receipts/plan.2026-12-03T12-09.md |
| 70 | .dev/active/0070-probe-view-grocery-baseline | 3 | C3 | .dev/active/0070-probe-view-grocery-baseline/plan.2026-12-03T12-09.md |
