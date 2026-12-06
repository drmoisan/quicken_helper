---
name: epic-resume-gate-target-mixed
description: executor relaunched directly by the epic main session cannot edit code in the child worktree (PREIMPLEMENTATION_GATE target-mixed); feature-folder edits still pass
metadata:
  type: project
---

On 2026-12-04, when child 63 was resumed by `/epic-run` launching the executor directly from the main checkout (HEAD on the epic integration branch), the preimplementation gate treated the session as epic scope. It denied an Edit of a test file in the child worktree with `PREIMPLEMENTATION_GATE_BLOCKED: target-mixed`. Commands with absolute SCRATCH operands plus a gated word (`pytest`, `poetry run python`) were denied with the epic checkpoint's `merge-in-progress` predicate. Write and Edit under `.dev/active/<feature>/`, `sh SCRATCH/*.sh` task checks, and `git add`/`commit` run inside a SCRATCH sh script all passed.

On 2026-12-05, resuming child 64 the same way, `git -C <child worktree> add -- <paths>` was denied with `target-mixed` before anything was staged, while a Write of a feature-folder evidence file passed. The delegation prompt forbade working around the gate, so routing `git add` through a SCRATCH sh script was not attempted.

**Why:** the epic checkpoint at the session root governs the session when no child orchestrator sits between the executor and the epic session.

**How to apply:** before starting code tasks in a resumed epic child, make one small no-op-safe code edit check early. If it is denied, report `BLOCKED at [P#-T#]` and recommend relaunch through the child `orchestrator` from the item worktree. Do not route edits through Bash. Write evidence with the Write tool, not `poetry run python` with SCRATCH paths. Related: [[epic-child-preflight-traps]].
