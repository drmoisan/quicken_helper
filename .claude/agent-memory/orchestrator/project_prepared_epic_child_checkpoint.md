---
name: prepared-epic-child-checkpoint
description: A prepared epic child run starts with no checkpoint; the first write needs lifecycle_ready, route metadata, issue_adoption, and receipts for the preparation-run agents before any delegation passes the gates.
metadata:
  type: project
  scope: general
---

A prepared epic child (executing a plan that epic-planner prepared) starts in a fresh worktree with no `artifacts/orchestration/orchestrator-state.json`, because the preparation run's checkpoint was untracked and is lost.

**Why:** On issue #50 (gui-modernization epic, 2026-12-03) the first executor delegation was denied with `PREIMPLEMENTATION_GATE_BLOCKED` until the checkpoint carried `route_id` and the boolean `lifecycle_ready: true`. The stop hook then required `required_agents`/`required_skills`/`required_mcp_tools` matching the route, an `issue_adoption` object (origin `epic_decomposition`, `potential_record` under `.dev/potential/promoted/`, `feature_folder_record` verified with `git cat-file -t HEAD:<folder>`), empty `local_execution_overrides` and `delegation_bypasses`, and full-shape `delegation_receipts` (step, agent_id, skill_source, started_at, completed_at, result_signal, artifact_paths) plus model-routing receipts for the preparation-run agents.

Preparation runs need it too: on #63 (2026-12-03) the first atomic-executor preflight delegation was denied with `PREIMPLEMENTATION_GATE_BLOCKED` until `lifecycle_ready: true` was added. A halted preparation run (`validator_failed` after the second preflight) keeps the stop hook blocking on every turn; that is expected and the checkpoint must not be falsified to silence it.

**How to apply:** Write all of these in the first checkpoint write of a prepared child run, before the first delegation. A review that returns AWAITING_CI for a workflow change can be resolved before the PR by `gh workflow run CI --ref <branch>` (the workflow has `workflow_dispatch`), then a re-review.
