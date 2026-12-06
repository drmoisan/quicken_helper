---
name: git-grep-pcre-windows
description: Git for Windows `git grep -P` silently misses backslash and inline-flag patterns; count privacy-style matches with a SCRATCH Python script instead
metadata:
  type: project
---

During the issue 60 preflight, `git grep -P` on this Windows checkout returned no match for a doubled-backslash literal and for an inline `(?i:...)` group, while a `[\\]+` class and a Python scan found the same line.

**Why:** a negative count from `git grep -P` nearly hid a known PRV001 line, so the tree-scan prediction was wrong until it was re-checked.

**How to apply:** when a preflight or task must count pattern matches that involve backslashes or inline flags, write a SCRATCH Python script that reads `git ls-files -z --cached --others --exclude-standard` and prints paths and counts only (the owner privacy rule forbids printing values). Related: [[qif-round-trip-pitfalls]].
