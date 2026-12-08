---
name: lock-compare-groups
description: Adding a Poetry dev dependency rewrites `groups` of shared locked packages; lock-diff assertions must compare name and version only
metadata:
  type: project
---

`poetry.lock` entries carry `groups = [...]`. Adding a dev dependency whose transitive packages are already locked for another group (for example `typing-extensions`, locked as `["lint"]`, pulled in by `referencing` for `jsonschema`) changes that entry's `groups` without changing its version.

**Why:** a plan acceptance of "the lock comparer prints ADDED lines only" fails if the comparer diffs whole entries (found in issue #47 preflight, 2026-12-03).

**How to apply:** at preflight, check that any lock-diff helper compares package name to version only; flag whole-entry comparisons. Related: [[preflight-coverage-compare]].
