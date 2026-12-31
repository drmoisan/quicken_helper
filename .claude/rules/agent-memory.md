---
paths:
  - ".claude/agent-memory/**"
description: Owner rule for committing agent memory notes.
---

# Agent Memory

This rule states the owner rule for agent memory notes under `.claude/agent-memory/<agent>/` (issue #1273).

## Owner Rule

- Agent memory notes are committed together with the work that produced them.
- When the notes are on a different branch or checkout than the work, they are committed periodically.
- Agent memory notes are never left uncommitted at the end of a stage.

## How the Rule Is Applied

- The coordinator commits memory, never a worker. The item `orchestrator` commits on the item branch, `epic-planner` and `epic-orchestrator` commit on `epic/<epic-slug>-integration`, and `parallel-planner` and `parallel-orchestrator` commit on `parallel/<slug>-plan`. The commit points are listed in `## Agent Memory Commit Points` of the `orchestrate` skill.
- Each commit point runs `.claude/lib/agent-memory/Invoke-AgentMemoryCommitCheck.ps1` before staging. In ignored mode (the checkout ignores `.claude/agent-memory/`) the commit point records "ignored, nothing to commit" and continues. A privacy finding or an invalid `config/agent-memory.json` stages nothing and halts.
- A standalone main session on the trunk never commits memory to `main`; it commits memory through the `documentationandmemories` consolidation branch.
- Write no personal data, user name, home path, or destination-specific name into a note. The commit check scans every listed note before it is staged.
- This rule is a standing repository rule, not an owner directive: it is not recorded in `owner_directives` and needs no relay (`## Standing Repository Rules` in the `owner-directives` skill).
