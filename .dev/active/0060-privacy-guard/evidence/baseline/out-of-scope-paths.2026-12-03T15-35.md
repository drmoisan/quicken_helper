# out-of-scope-paths

Timestamp: 2026-12-03T15-35
Command: git status --porcelain --untracked-files=all; git diff --cached --name-only (paths outside FEATURE listed)
EXIT_CODE: 0
Output Summary: 14 pre-existing out-of-scope paths outside FEATURE: 13 under .claude/agent-memory/ (4 modified, 9 untracked) and 1 under .dev/epics/ (untracked). No other out-of-scope change.
git diff --cached --name-only printed nothing: no path is staged.
These paths stay unstaged and are excluded from the [P8-T3] scope rule. Path list (status code and path):

## Output (p0-oos-filtered, last 15 lines, sanitized)

```text
 M .claude/agent-memory/atomic-executor/MEMORY.md
 M .claude/agent-memory/atomic-executor/project_jest_full_coverage_compare.md
 M .claude/agent-memory/atomic-planner/feedback_plan_design_traps.md
 M .claude/agent-memory/feature-review/project_review_validator_format.md
?? .claude/agent-memory/atomic-executor/project_git_grep_pcre_windows.md
?? .claude/agent-memory/atomic-executor/project_hypothesis_storage_writes.md
?? .claude/agent-memory/atomic-executor/project_progress_hook_preflight_traps.md
?? .claude/agent-memory/epic-orchestrator/MEMORY.md
?? .claude/agent-memory/epic-orchestrator/project_epic_run_quirks.md
?? .claude/agent-memory/epic-planner/MEMORY.md
?? .claude/agent-memory/epic-planner/project_preparation_delegation_gaps.md
?? .claude/agent-memory/orchestrator/MEMORY.child-45.md
?? .claude/agent-memory/orchestrator/project_epic_child_potential_entry_receipt.md
?? .dev/epics/gui-modernization/epic-status.md
--- cached:
```

 M .claude/agent-memory/atomic-executor/MEMORY.md
 M .claude/agent-memory/atomic-executor/project_jest_full_coverage_compare.md
 M .claude/agent-memory/atomic-planner/feedback_plan_design_traps.md
 M .claude/agent-memory/feature-review/project_review_validator_format.md
?? .claude/agent-memory/atomic-executor/project_git_grep_pcre_windows.md
?? .claude/agent-memory/atomic-executor/project_hypothesis_storage_writes.md
?? .claude/agent-memory/atomic-executor/project_progress_hook_preflight_traps.md
?? .claude/agent-memory/epic-orchestrator/MEMORY.md
?? .claude/agent-memory/epic-orchestrator/project_epic_run_quirks.md
?? .claude/agent-memory/epic-planner/MEMORY.md
?? .claude/agent-memory/epic-planner/project_preparation_delegation_gaps.md
?? .claude/agent-memory/orchestrator/MEMORY.child-45.md
?? .claude/agent-memory/orchestrator/project_epic_child_potential_entry_receipt.md
?? .dev/epics/gui-modernization/epic-status.md
--- cached:
