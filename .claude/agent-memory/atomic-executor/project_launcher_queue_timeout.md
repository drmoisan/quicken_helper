---
name: launcher-queue-timeout
description: run-test-suite.sh exits 75 (TEST_EXECUTION_QUEUE_TIMEOUT) when another repository's suite holds the machine-wide lock; retry inline, never from a scratch script
metadata:
  type: project
---

The test launcher allows one suite per machine across all repositories. When another repo's suite holds the lock, `run-test-suite.sh pytest` waits 90 s and exits 75 with `TEST_EXECUTION_QUEUE_TIMEOUT`.

**Why:** observed during issue #32 (2026-12-02) and again during issue #66 (2026-12-05), where Pester suites of another repository held the lock for about 50 minutes and each later run waited 5 to 15 minutes.

**How to apply:**

- Do not put the launcher call in a scratch script. The PreToolUse hook denies it with `TEST_EXECUTION_POLICY_BLOCKED: hidden wrapper suite launch`; scratch task-check and phase-gate scripts run the static stages only.
- Retry inline in one Bash call with no variable assignment: `for i in 1 2 ... 25; do <launcher call> > <log> 2>&1; grep -q TEST_EXECUTION_QUEUE_TIMEOUT <log> || break; done`, started with `run_in_background`. A foreground call is moved to the background after about 180 s.
- Do not create or edit files under a selected test directory while a queued run waits; pytest collects whatever is on disk when the lock is granted.
- Record the retries in the evidence as queue timeouts, not failures. Exit 75 is distinct from a launcher refusal of the suite itself, which is a stop condition. See also [[bash-gate-and-fixture-naming]].
- A plan with many launcher runs under contention does not fit one executor run; report progress at a phase boundary.
