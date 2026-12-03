# Preflight Fixes

Timestamp: 2026-12-03T04-42
Plan: .dev/active/0042-phase-12-configurable-pipelines/plan.2026-12-02T23-07.md
Command: preflight review of the plan against the tree (no command run against tracked files)
EXIT_CODE: 0
Output Summary: four trivial defects fixed in task text and preamble; three substantive defects returned to the planner (not fixed here).

## Fixes

1. `### Test Selections`, [P1-T1], [P1-T5], [P2-T4], [P4-T4], `## Rule-to-Test Map`, `## Acceptance Traceability` (validator-blind check soundness): every "Glob for `.hypothesis`" check is replaced by `test -d .hypothesis` at the worktree root, expected exit 1. Reason: Hypothesis writes a `.gitignore` containing `*` inside `.hypothesis/` (`StorageDirectory.create_if_missing` in `hypothesis/configuration.py`), so a gitignore-respecting Glob can report nothing while the directory exists. The asserted outcome (no `.hypothesis` directory) is unchanged.
2. [P1-T1] (citation correction): the `ci.yml` `Install dependencies` steps run `poetry install --with dev,lint` (static job) and `poetry install --with dev` (test job); the task text named only the second form.
3. [P4-T1] (literal command form): the final static stages run Ruff and Pyright repository-wide, matching the AC-28 commands, instead of "over `quicken_helper/` and `tests/`".
4. `## Open Questions / Notes` (stale statement): `user-story.md` `## Non-Goals` no longer conflicts with AC-32; it names `hypothesis` as the only new dependency. The note is corrected.
5. No other text was changed. No task was added, removed, or reordered.
