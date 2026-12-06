---
name: pytest-dir-after-file-collapse
description: pytest collects only the listed files of a directory when files inside it are passed before the directory; list directories first in selections
metadata:
  type: project
---

When a pytest selection passes `tests/orders/adapters/test_x.py` before `tests/orders`, pytest (8.4 here) collects only the explicitly listed files from that directory, so the run silently executes far fewer tests (issue 69: 196 instead of 681).

**Why:** the task-check evidence then records an incomplete selection as passing; it was caught only because the phase-gate count differed.

**How to apply:** in task-check and gate selections, pass directories before (or instead of) files inside them, and compare the passed count against an earlier run of the same union. Related: [[launcher-queue-timeout]].
