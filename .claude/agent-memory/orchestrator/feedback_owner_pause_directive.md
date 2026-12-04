---
name: owner-pause-directive
description: An owner scheduling directive to pause (for example a reboot) is honored by stopping with user_requested_stop even though the completion stop hook keeps blocking.
metadata:
  type: feedback
---

When the owner issues a scheduling directive to pause, commit, and push (recorded in the main-session ledger `artifacts/orchestration/owner-directives.jsonl` and relayed to the executor by the pass-down hook), the orchestrator stops: it records the directive and its honored record, `blocked_reason: "user_requested_stop"`, a resume point (plan task and pushed WIP commit), and returns the bounded shape with `merge_status: paused`.

**Why:** On issue #63 (2026-12-04) OD-23 "pause ... push to origin. I need to reboot" arrived mid-execution; the completion stop hook (`ROUTING_CONTRACT_BLOCKED`) cannot pass on a paused run and fires on every turn end.

**How to apply:** Do not try to satisfy the completion gate during an owner pause; repeat the bounded return. Also note the stop hook fires on every turn end while a background agent runs; real elapsed time between those turns can be seconds, so check `date -u` before concluding a delegation has stalled, and use a background `sleep` to space out progress checks.
