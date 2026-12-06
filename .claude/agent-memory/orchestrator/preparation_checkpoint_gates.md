---
name: preparation-checkpoint-gates
description: Checkpoint fields the hooks require during an epic preparation-mode run, and the unresolved new_potential_entry receipt gap
metadata:
  type: project
---

In epic preparation runs, the checkpoint must carry `lifecycle_ready: true` before any atomic-executor delegation; otherwise the preimplementation gate denies the Agent call with PREIMPLEMENTATION_GATE_BLOCKED. Agent receipts go in `delegation_receipts.agents[]` with `agent_name`, `step`, `agent_id`, `skill_source`, `started_at`, `completed_at`, `result_signal`, `artifact_paths`; promotion receipts stay in `delegation_receipts.promotion`.

The preparation route lists `new_potential_entry` as a required MCP tool, but epic-planner commits the potential entries itself and tells the child not to create one. No truthful receipt exists, and `issue_adoption` does not fit because the child creates the issue. The stop hook reports the missing receipt on every stop (observed 2026-12-03, issue #49).

**Why:** both gates cost several retries to discover.
**How to apply:** set `lifecycle_ready` and the full receipt shape on the first checkpoint write; report the `new_potential_entry` gap to the epic-planner rather than fabricating a receipt.
