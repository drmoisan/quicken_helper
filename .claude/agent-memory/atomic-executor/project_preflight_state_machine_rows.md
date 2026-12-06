---
name: preflight-state-machine-rows
description: Preflight design check on state-machine specs - check every source-state of "any"/multi-state rows and multi-state guards, plus wiring between composed modules
metadata:
  type: project
---

In the issue #46 (desktop-electron-shell) preflights, round one returned per-row lifecycle gaps (exit while handshaking, exit from degraded). Round two then found gaps the same pass could have caught: the `any non-terminal | stop()` row tested only from `ready`; the `ready or degraded` invoke guard tested only in `ready`; the client `rejectAll` tested directly but never through the lifecycle on process exit; and an "increasing integer ids" rule with no assertion.

**Why:** a plan can return to the planner only once, so a gap left for round two halts planning.

**How to apply:** in round one, expand every multi-state row and multi-state guard into one test per distinctive source state (especially states that hold pending timers). For each invariant on a composed module, also check that a test proves the composing module invokes it.
