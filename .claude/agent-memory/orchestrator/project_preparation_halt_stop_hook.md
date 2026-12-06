---
name: preparation-halt-stop-hook
description: A preparation run halted with blocked_reason validator_failed keeps failing the orchestrator stop hook; the halt is correct and the checkpoint must not be falsified.
metadata:
  type: project
---

The stop hook `validate-orchestrator-output.ps1` applies preparation completion rules (blocked_reason `none`, next_step `S5_atomic_execution`) even when the run legitimately halts after a second substantive preflight (issue #64, epic #62, 2026-12-03). It also blocks on every turn while a background preflight agent is still running.

**Why:** the one-planner-return rule requires `blocked_reason: "validator_failed"`; the hook has no halted-preparation exemption.

Issue #64 resume (2026-12-04): two owner-granted extra revisions (OD-13, OD-14) still did not clear; each preflight round resolved the prior defects and surfaced new design-check gaps (per-operand boundary tests, perturbation direction, UI progress/cancel tests). Large C3 plans converge one defect class per round.

Issue #70 resume (2026-12-04): when the coordinator's prompt carries no `branch:` line, the stop hook falls back to the session root (`ORCHESTRATOR_CHECKPOINT_FALLBACK`) and reports a missing checkpoint on every turn, even after the item-worktree checkpoint is complete. Do not write a session-root checkpoint to silence it. A planner prompt asking for a whole-plan sweep (unnamed tests, later-task wiring, spec rules without a mapped test) plus an `## Acceptance Traceability` section cleared preflight in one round. Worker prompts must paste the hook's exact `Owner directives:` text block, listing every unexpired directive, or `OWNER_DIRECTIVE_RELAY_REQUIRED` denies the delegation. Use literal paths in git commands: `$W` triggers `TARGET_WORKTREE_NOT_DERIVABLE`.

Issue #64 second resume (2026-12-04): OD-19 and OD-20 cleared it (round 6 ALL CLEAR). The last substantive defect was task ordering (a repository task used value types created by a later task); ask the planner up front to sweep for any task check that depends on a later task's symbol. Preflight also renames test files whose base names collide with sibling epic children's plans (tests/ has no `__init__.py`).

Issue #63 execution resume (2026-12-04): the same hook re-fires on every turn end while a long background atomic-executor (P4 to P8) runs, listing S6/S7/S9, local_qc_gate, feature-review, collect_pr_context, and review PASS as missing. A background sh wait script that polls the plan's last checkbox gives a completion notification; reply briefly and keep the checkpoint truthful until the executor returns.

**How to apply:** keep the halted checkpoint truthful and report the halt; do not clear blocked_reason or advance next_step to silence the hook. To reduce rounds, ask the planner up front to name a failing test for every spec rule, parameter, and boundary, and to list every docstring that enumerates modules or counts, since the preflight design check surfaces these one round at a time.
