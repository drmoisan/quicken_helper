---
name: preparation-potential-entry-receipt
description: Preparation-mode children whose potential entry was pre-committed by epic-planner cannot satisfy the new_potential_entry receipt; the stop hook keeps blocking.
metadata:
  type: project
---

In epic preparation mode, epic-planner commits each child's potential entry itself and instructs the child orchestrator not to create a new one. The `preparation` route in `config/orchestration-routing.json` still lists `new_potential_entry` in `required_mcp_tools`, and the orchestrator stop hook reports `ROUTING_CONTRACT_BLOCKED: Checkpoint missing successful MCP receipt: new_potential_entry.` The `issue_adoption` waiver does not apply because `potential_to_issue` runs in the child and holds a receipt.

**Why:** observed on issue #45 (epic gui-modernization, 2026-12-03); no truthful receipt or valid waiver exists for this case.

**How to apply:** record the origin in a free-form checkpoint key (for example `potential_entry_origin`), do not fabricate a receipt or create a duplicate entry, report the residual to the caller, and stop rather than looping on the stop hook. Related: [[preparation-mode-lifecycle-ready]].

Also observed: the preimplementation gate blocks the `atomic-executor` preflight delegation until the checkpoint carries `lifecycle_ready: true` (with `issue-num`, `feature-folder` under `.dev/active/`, and `route_id`).
