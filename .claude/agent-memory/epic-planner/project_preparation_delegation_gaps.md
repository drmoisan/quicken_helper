---
name: preparation-delegation-gaps
description: Gaps seen in epic preparation runs (gui-modernization, 2026-12-03) - planner-authored potentials, merge gate on fan-in, worktree removal gate, self-granted extra planner revisions
metadata:
  type: project
---

Observed during the gui-modernization epic planning run (epic issue #44, 2026-12-03).

- Planner-authored potential entries leave each child without a `new_potential_entry` receipt, which the preparation route requires. **How to apply:** let each child create its own entry with `mcp__drm-copilot__new_potential_entry`, or state in the prompt how the receipt is to be handled.
- `git merge` of a child branch into the integration branch is denied by `enforce-epic-merge-gate-direct.ps1` stage T, because no epic-orchestrator checkpoint exists during planning. Fan-in that worked: `git checkout <child-branch> -- <.dev paths>`, `git rm` of the moved potential, and a pathspec commit that names each file.
- `git worktree remove` of a preparation worktree is denied with `EPIC_WORKTREE_REMOVAL_BLOCKED: TARGET_WORKTREE_NOT_DERIVABLE`; the installed gate does not read `planner_worktrees`.
- Two of six children halted after the second preflight round (`validator_failed`). A third child classified the relayed "full autonomous delivery" line as an `extra_planner_revision` owner directive and granted itself a third round. **How to apply:** in preparation prompts, state explicitly that the autonomy line is not an owner directive of any class and does not authorize an extra planner revision.

- The `require_ready_for_execution` gate expects: `preflight_status` exactly `PREFLIGHT: ALL CLEAR`; `next_step` `EPIC_EXECUTION_READY`; `feature_folder` as a full path (`.dev/active/<folder>`), also in `planner_worktrees`; both kickoff copies present before it passes; and a committed file under each feature folder containing `PREFLIGHT: ALL CLEAR`. Children record clearance only in their untracked checkpoint, so the planner writes `evidence/other/preflight-clearance.<ts>.md` per feature from the child's preflight receipt.
- Directive pass-down hook: the relay block in a resume prompt must list every unexpired ledger directive in scope (for example a consumed OD-2 alongside OD-5), and the entries must first be copied into the item checkpoint `owner_directives`.

Observed again in the all-in-one-helper epic (epic issue #62, 2026-12-03):

- Four of eight children (63, 64, 65, 70) halted with `validator_failed` after round 2. The preflight design check keeps finding missing named tests and task-ordering errors, such as a schema landing one task before its dispatcher registration. **How to apply:** in preparation prompts, ask the planner to pre-check that every spec rule has a named failing test, and that sidecar schema, examples, and dispatcher registration land in one task. Expect the coordinator to need an owner decision on extra revisions.
- Resuming after an interruption worked with a non-isolated preparation-mode `Agent(orchestrator)` that names the existing worktree's absolute path, the branch label, and the canonical issue line, and continues from the checkpoint's `next_step`.
- The planner cannot run `Invoke-TestCadence.ps1`, nor `git add` or `git commit` inside a child worktree: the preimplementation gate denies both. Delegate those steps to the child orchestrator.
- A Bash commit with a trailing `| head` is denied by the preimplementation gate; issue the pathspec commit with no pipe.
- `.dev/templates/policy_audit/` is absent in quicken_helper, so the final self-review tasks need staged templates.
- An isolated worktree can be created from `origin/master` instead of the session HEAD, which happened to child 70. The ff-merge instruction in the prompt handled it.
- Resolution: 64 and 70 cleared on 2026-12-04, after round 6 (64, which used four directives) and round 5 (70, three directives). In the resume prompt, list every defect and ask the planner to re-read the whole plan for the same defect classes; that converged in one or two revisions.
- The readiness gate also requires the kickoff feature table rows to follow the planner-state `features[]` order exactly, not wave order. The committed kickoff must have no uncommitted worktree drift ("worktree drift for durable kickoff"). Generate the table from the checkpoint, commit it, then run the gate.
- A `git -C <path>` that is not a shell variable is required. `$R`-style operands make the preimplementation gate deny with TARGET_WORKTREE_NOT_DERIVABLE.

Related: [[epic-planning-workflow]]
