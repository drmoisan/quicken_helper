---
name: launcher-queue-timeout
description: run-test-suite.sh exits 75 (TEST_EXECUTION_QUEUE_TIMEOUT) when another repository's suite holds the machine-wide lock; retry, it is not a test failure
metadata:
  type: project
---

The test launcher allows one suite per machine across all repositories. When another repo's pytest holds the lock, `run-test-suite.sh pytest` waits 90 s and exits 75 with `TEST_EXECUTION_QUEUE_TIMEOUT`.

**Why:** observed during issue #32 (2026-12-02): three consecutive task-check attempts exited 75 while a sibling repo's agent ran its suite; the run succeeded after the lock was released.

**How to apply:** in scratch task-check and phase-gate scripts, loop the launcher call while the exit code is 75 (bounded, for example 10 attempts), and record the retries in the evidence as queue timeouts, not failures. Exit 75 is distinct from `TEST_EXECUTION_POLICY_BLOCKED:`, which is a stop condition. See also [[bash-gate-and-fixture-naming]].
