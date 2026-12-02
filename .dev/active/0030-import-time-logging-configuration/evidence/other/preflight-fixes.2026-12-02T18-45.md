# Preflight Fixes — Issue #30

Timestamp: 2026-12-02T18-45
Plan: .dev/active/0030-import-time-logging-configuration/plan.2026-12-02T13-27.md

## Fixes

1. [P4-T3] | validator-blind unsatisfiable literal (scope wording) | The acceptance condition required the changed set outside `FEATURE` to be exactly the product files. The worktree already holds `.claude/agent-memory/task-researcher/MEMORY.md` (modified) and untracked `.claude/agent-memory/` entries written by agents, which `git diff --name-only BASE` and `git status --porcelain` list, so the condition could not pass. The changed set is now evaluated outside `FEATURE` and `.claude/agent-memory/`. The asserted product file set is unchanged.

## Substantive defects returned (not fixed in place)

- [P2-T1] and spec D5/AC2: the unregistered fresh-module execution raises `AttributeError` in `dataclasses._is_type` for `quicken_helper.controllers.data_session` (probe run on the current tree, scratch helper recorded as `SCRATCH/issue-30-d5-probe.py`). Temporary registration of the fresh object in `sys.modules` for the duration of its execution, restored afterward, executes all 78 modules without error (`SCRATCH/issue-30-d5-probe2.py`). Returned to the planner because the correction changes the spec D5 and AC2 design wording.
