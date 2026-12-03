---
name: researcher-no-clock
description: task-researcher has no Bash or clock tool, so the UTC stamp in a research filename cannot be read from the clock and must be flagged
metadata:
  type: project
---

The task-researcher tool set is Read, Grep, Glob, WebFetch, and Write; none reads the system clock. Delegations still ask for a `<yyyy-MM-ddTHH-mm>` UTC stamp read from the clock.

**Why:** the evidence-and-timestamp skill forbids composing or estimating stamps, so an unflagged estimate would look like a clock reading.

**How to apply:** derive a lower bound from the newest artifact stamp in the feature folder (plan files are America/New_York; convert to UTC), use a stamp after it, state in the artifact and the final message that it is not a clock reading, and ask the orchestrator to rename the file if needed. Related: [[coverage-branch-margin]].
