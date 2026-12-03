---
name: msys-path-to-python
description: A /c/Users/... path passed as a pytest or python argument (e.g. --cov-report=json:/c/...) is written under C:\c\..., outside SCRATCH
metadata:
  type: project
---

In Git Bash on this Windows host, an MSYS-style path such as `/c/Users/.../scratchpad/issue-N/x.json` passed inside an argument to Python, for example `--cov-report=json:$S/x.json`, is not translated. Python writes the file to `C:\c\Users\...`, outside SCRATCH, and the script cannot find it at the expected path.

**Why:** In issue #34, a task-check helper silently wrote its JSON coverage report to `C:\c\...`. Other sessions have left files in the same stray tree.

**How to apply:** In scratch scripts, pass the Windows form (`C:/Users/...`) for any path that Python opens. Keep `/c/...` only for paths used by shell commands such as `cd`, `cp`, and `grep`. Related: [[launcher-queue-timeout]].
