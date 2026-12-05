---
name: final-qa-restart-causes
description: Three avoidable final-QA restarts seen in issue 66 - uncovered lazy closures in a modified 100% file, a new test file over 500 lines, and a spec logging level outside the numbered criteria
metadata:
  type: project
---

The final QA loop of issue #66 (2026-12-05) restarted three times for causes that a task check could have caught.

- A modified file that was at 100% in Phase 0 (`quicken_helper/sidecar/context.py`) gained nested lazy accessor functions whose bodies no test called. Per-file thresholds passed, but `--compare phase0` failed on the drop from 100%. Phase gates measure no coverage, so this surfaces only in the final run.
- A new test module reached 597 logical lines; the plan's scope task requires every new file below 500. Phase gates do not count lines.
- `spec.md` Implementation Strategy stated log levels (stopping statuses at `warning`) that no numbered criterion or plan task repeated; the code logged at `info`.

**Why:** each restart costs a full static, pytest, and Jest pass, and the launcher lock adds queue time.

**How to apply:** in each implementation task check, (1) run the selection with `--cov=<dotted module>` for every modified file whose Phase 0 figure is 100% and close every missing line, (2) count logical lines of each new file with `grep -c ""` before the task check, and (3) read the spec's logging, error, and rollout statements beside the numbered criteria. Related: [[project_jest_full_coverage_compare]], [[project_worktree_guard_and_file_split]], [[project_commenting_rule_touched_code]].
