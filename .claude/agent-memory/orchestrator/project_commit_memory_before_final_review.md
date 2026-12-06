---
name: commit-memory-before-final-review
description: Under review_mode concurrent, commit .claude/agent-memory changes before the final review and local final QC, because a later non-feature-folder commit makes the reviewed head stale
metadata:
  type: project
---

Under `review_mode: "concurrent"` (epic fast-mode children), a head is still "current" after the review only when every path changed since the reviewed head lies inside the checkpoint `feature-folder`. `.claude/agent-memory/` is outside it, so committing agent memory after the PASS review makes the head stale for the merge guard, and `local_qc_gate` must name the reviewed head with a `Head:` line in the committed evidence.

**Why:** the owner requires agent memory to be committed with the work ([[commit-agent-memory-with-work]]), and subagents (feature-review, atomic-executor) write memory during their runs. Issue #63 hit this after its re-audit PASS: the reviewer's memory edits were uncommitted at the reviewed head.

**How to apply:** commit all pending agent-memory edits (including the orchestrator's own) before launching the final review and the local final-QC pass, run both against that head, then commit only feature-folder files (review artifacts, `local-final-qc.<ts>.md`) afterward. If memory changes appear after the review, commit them and run a short delta review plus a fresh local final-QC pass at the new head. Issue #70 hit it again on its re-audit PASS, so state in every final-review and final-QC delegation prompt that the agent must not edit `.claude/agent-memory/` in that run, and say instead in the report what it would have recorded.
