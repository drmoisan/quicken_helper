---
name: epic-child-potential-entry-receipt
description: Epic children prepared by epic-planner lack a new_potential_entry receipt, so the large-route completion stop hook cannot be satisfied truthfully
metadata:
  type: project
---

Epic gui-modernization (#44) children were prepared with the potential entry authored by epic-planner, so the child checkpoint has a potential_to_issue receipt but no new_potential_entry receipt. The large-route completion check (OrchestratorStateRoutingContract.psm1) then reports `Checkpoint missing successful MCP receipt: new_potential_entry.` on every stop, and issue_adoption cannot waive it because potential_to_issue already holds a receipt (rule 8).

**Why:** observed 2026-12-03 on child #45 (PR #51 merged into the integration branch); the stop hook kept blocking after the merge was confirmed.

**How to apply:** do not fabricate a receipt or call the tool after the fact. Record the gap in the checkpoint `accepted_deviations`, return the bounded epic result, and raise it with the epic planner flow so preparation children call new_potential_entry themselves.
