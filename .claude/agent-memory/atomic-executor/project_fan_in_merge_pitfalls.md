---
name: fan-in-merge-pitfalls
description: Fan-in merge cycles here - dirty agent-memory blocks git merge, contracts JSON is not Prettier-formatted, whole-index diff --check fails on integration content
metadata:
  type: project
---

Facts observed while resolving the #64 vs #67 fan-in merge (2026-12-05):

- An uncommitted planner edit to `.claude/agent-memory/...` that the integration side also changes makes `git merge` refuse. Save it as a patch under SCRATCH, restore the file, merge, and re-insert it afterwards (the patch context usually shifts, so re-insert by Edit).
- `contracts/sidecar-protocol/v1/*.json` is outside `npm run format:check` scope and neither parent matches Prettier output, so a "Prettier check passes" acceptance on the schema cannot hold; verify JSON parse and the `$defs` key union instead, and do not reformat.
- `git diff --cached --check` over a whole merge index exits 2 on trailing whitespace that the integration side brought (categories XML, #67 audit Markdown); scope the check to the resolved files.
- The file-size policy covers code extensions only (`FileSizePolicy.psm1`); a 1300-line JSON schema is not a stop.

**Why:** each looked like a stop condition or failing acceptance but was environmental.
**How to apply:** at preflight of a merge-resolution plan, flag Prettier-on-contracts and whole-index whitespace acceptances as trivial fixes; set aside dirty memory files before `git merge`. See [[launcher-queue-timeout]].
