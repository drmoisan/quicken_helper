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

Issue #69 (2026-12-05) restarted three times: new-file branch coverage pulled the repo-wide branch figure below Phase 0, a new production module reached 530 lines (split out `shape_errors.py`), and the [P6-T6] AC audit found criteria worded "are stored" or "returns status not_imported" that were tested only at the parser or adapter level, with no sidecar handler test.

**Why:** each restart costs a full static, pytest, and Jest pass, and the launcher lock adds queue time.

**How to apply:** in each implementation task check, (1) run the selection with `--cov=<dotted module>` for every modified file whose Phase 0 figure is 100% and close every missing line, (2) count logical lines of each new file with `grep -c ""` before the task check, and (3) read the spec's logging, error, and rollout statements beside the numbered criteria, and (4) before final QA, match each criterion's verb ("stored", "returns status") to a test at that layer, so that the AC audit adds no test after the gates. Related: [[project_jest_full_coverage_compare]], [[project_worktree_guard_and_file_split]], [[project_commenting_rule_touched_code]].
