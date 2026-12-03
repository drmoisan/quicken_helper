# Epic Kickoff: gui-modernization

Planned by epic-planner on 2026-12-03T07:23:00Z. All child features are prepared: issues promoted, active
folders created, research complete, spec/user-story written, atomic plans approved, preflight
ALL CLEAR. Planning state: artifacts/orchestration/epic-planner-state.json (branch:
epic/gui-modernization-integration).

Epic issue: #44. The integration-to-main pull request uses #44 as its canonical issue number.

## Invocation Prompt

Run `/epic-run gui-modernization` to execute this epic, or paste the prompt below.

Use the epic-orchestrator subagent to execute the prepared epic at
.dev/epics/gui-modernization/epic.md. The integration branch
epic/gui-modernization-integration already contains every prepared feature folder and approved atomic
plan; child features resume at atomic execution from their committed plan-path rather than
re-planning. Execute per the epic-orchestrate skill: wave-scheduled child orchestrator runs in
isolated worktrees, merge-on-green fan-in to the integration branch, and the final
integration-to-main PR. Epic issue: #44. Apply the `## Execution Instructions` section of the
epic manifest, including the #48 decision that the Convert view adds no logging and surfaces
every error code to the user.

## Feature Summary

| issue_num | feature_folder | wave | complexity | plan-path |
| --- | --- | --- | --- | --- |
| 45 | .dev/active/0045-desktop-frontend-toolchain | 0 | C3 | .dev/active/0045-desktop-frontend-toolchain/plan.2026-12-03T01-04.md |
| 47 | .dev/active/0047-desktop-python-sidecar | 0 | C3 | .dev/active/0047-desktop-python-sidecar/plan.2026-12-03T01-04.md |
| 46 | .dev/active/0046-desktop-electron-shell | 1 | C3 | .dev/active/0046-desktop-electron-shell/plan.2026-12-03T01-04.md |
| 48 | .dev/active/0048-desktop-convert-view | 2 | C2 | .dev/active/0048-desktop-convert-view/plan.2026-12-03T01-04.md |
| 49 | .dev/active/0049-desktop-merge-views | 2 | C3 | .dev/active/0049-desktop-merge-views/plan.2026-12-03T01-04.md |
| 50 | .dev/active/0050-desktop-packaging-tk-retirement | 3 | C3 | .dev/active/0050-desktop-packaging-tk-retirement/plan.2026-12-03T01-04.md |

## Planning Notes

- Preflight clearance for each feature is recorded in
  `<feature_folder>/evidence/other/preflight-clearance.2026-12-03T07-23.md`.
- #46, #49, and #50 each cleared after one or two extra planner revisions directed by the
  coordinator (OD-2 and OD-5 for #46, OD-3 for #49, coordinator ratification for #50).
- Child checkpoints carry no `new_potential_entry` receipt because the epic planner authored the
  potential entries; this is accepted at the planner level.
- Per-child CI is kept (no `child_ci` opt-out) and fast mode is off.
