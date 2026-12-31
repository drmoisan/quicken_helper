---
name: child-worktree-recovery
description: 'Recover the uncommitted work of a stopped epic or parallel child worktree from the coordinator main session; use when a child subagent stopped before committing and its worktree holds modified, staged, or untracked files that the coordinator must commit and push under a short-lived receipt.'
allowed-tools:
  - Read
  - Grep
  - Glob
  - "Bash(pwsh -NoProfile -File .claude/lib/child-recovery/Invoke-ChildWorktreeRecovery.ps1 *)"
  - "Bash(git -C * add -- *)"
  - "Bash(git -C * commit -F *)"
  - "Bash(git -C * push -u origin *)"
  - "Bash(git -C * status *)"
  - "Bash(git -C * log *)"
  - "Bash(git worktree list*)"
---

# Child Worktree Recovery (issue #1274)

Use this skill from the main session at the coordinator root when an epic child or a parallel item stopped abnormally (a subagent stop, a timeout, or an account switch) and its worktree holds work that was never committed. The skill plans one recovery commit, writes a short-lived receipt, and prints the add, commit, and push commands. The commands then pass the preimplementation gate through its child recovery leg.

## When to Use

- The child's record in `artifacts/orchestration/epic-orchestrator-state.json` (`features[]`) or `artifacts/orchestration/parallel-orchestrator-state.json` (`items[]`) has a non-terminal `merge_status` (`worktree_created`, `pr_open`, `ci_green`, or `merge_conflict`) and a non-empty `branch_name`.
- The child worktree holds modified, staged, deleted, or untracked files.
- Resuming the child with a bound delegation (see `## Resuming a Stopped Child (issue #1274)` of the `epic-run` skill) is not preferred, or the resumed child cannot commit the earlier work itself.

## Procedure

1. From the coordinator root, run `pwsh -NoProfile -File .claude/lib/child-recovery/Invoke-ChildWorktreeRecovery.ps1 -IssueNumber <N>`.
2. The script reads the coordinator checkpoint (epic first, then parallel), selects the one record for `<N>`, and resolves the child worktree by its `branch_name` through `Resolve-AgentTargetWorktree` with policy `FailClosedOnIdentity`. The recorded `worktree_path` is never read.
3. It reads `git status --porcelain=v1 -z --untracked-files=all` (ignored files are not listed), excludes `.claude/agent-memory/`, and builds two sorted sets: the full path set (every changed, staged, deleted, and untracked path, including the source of a staged rename), recorded as the receipt's `paths`, and the add operand set, recorded as `add_paths`, which omits the paths already staged as final (a staged deletion and the source of a staged rename). The unchanged source of a staged copy is in neither set.
4. It scans the content of every listed path that exists with the host-token pattern set `child-recovery-host-tokens-v1` (ids `HT1` to `HT6`, the same ids as the cleanup preservation scan). A finding prints `CHILD_RECOVERY_PRIVACY_FINDING: <path> <pattern id>` and writes nothing; the matched text is never printed. Remove the finding from the child worktree and run the script again.
5. On success it writes `artifacts/orchestration/recovery/recovery.issue-<N>.json` (the receipt) and `artifacts/orchestration/recovery/recovery.issue-<N>.message.txt` (the commit message, with a `wip(` subject naming the issue) at the coordinator root, overwriting an earlier receipt for the same issue, and prints the commands in order:
   - `git -C '<W>' add -- <add_paths>`, each path single-quoted; this line is omitted when every path is already staged as final (an empty `add_paths`)
   - `git -C '<W>' commit -F '<coordinator root>/artifacts/orchestration/recovery/recovery.issue-<N>.message.txt'`
   - `git -C '<W>' push -u origin <branch>`

   The `-C` value of every line and the `-F` path are single-quoted, with an embedded apostrophe written as `'\''`, so a root that contains a space passes one argument to git.
6. Run the printed commands unchanged, one per Bash call, within 60 minutes of the receipt's `created_at`.

## Receipt and Gate Leg

The receipt records `schema_version` 1, the issue, the branch, the child HEAD SHA (`worktree_head_sha`), the full path set as `paths`, the add operand set as `add_paths` (which omits the paths already staged as final), a `paths_sha256` computed over `paths`, the message file path relative to the coordinator root, the scan result, and `created_at`. No field holds an absolute path.

The gate's child recovery leg admits the add only when its operands equal the receipt `add_paths` (with an empty `add_paths` every add is denied), and the commit only with `-F` or `--file` naming the receipt message file and a staged index equal to the receipt `paths`. It denies a stale receipt (older than 60 minutes), a receipt dated in the future, a moved HEAD, a branch mismatch, a scan that is not clean, and any other option or command shape, and the deny text then ends with `Child recovery leg not applied: CHILD_RECOVERY_<CODE>: <detail>`.

## Exit Codes

| Exit | Meaning |
|---|---|
| 0 | Planned; the receipt and message file are written and the commands are printed. |
| 1 | Unexpected error (`CHILD_RECOVERY_UNEXPECTED`). |
| 2 | Checkpoint, record, worktree, or write failure (`CHILD_RECOVERY_CHECKPOINT_MISSING`, `CHILD_RECOVERY_CHECKPOINT_INVALID`, `CHILD_RECOVERY_RECORD_NOT_FOUND`, `CHILD_RECOVERY_RECORD_AMBIGUOUS`, `CHILD_RECOVERY_RECORD_TERMINAL`, `CHILD_RECOVERY_BRANCH_MISSING`, `CHILD_RECOVERY_WORKTREE_UNRESOLVED`, `CHILD_RECOVERY_WORKTREE_IS_SESSION_ROOT`, `CHILD_RECOVERY_WRITE_FAILED`). |
| 3 | Privacy finding (`CHILD_RECOVERY_PRIVACY_FINDING`). |
| 4 | Nothing to commit (`CHILD_RECOVERY_NOTHING_TO_COMMIT`). |

## After the Commit

- Archive a superseded child checkpoint before a resumed child writes a new one: move it to `artifacts/orchestration/handoff/orchestrator-state.issue-<N>.<yyyy-MM-ddTHH-mm>.json` (UTC stamp read from the clock).
- Resume the child with a bound delegation, or continue the coordinator's fan-in for the pushed branch.

## Parallel Items

A parallel coordinator root is not epic scope, so the gate's recovery leg does not apply to a parallel item. The script still plans the receipt and commands, but the commands are decided by the item worktree's own checkpoint and may be denied when that checkpoint is not ready (PA-3).

## Limits

The step-aside and the recovery leg are a policy-level control, not a security control. Any writer of `artifacts/orchestration/` can author a receipt; the receipt binds the commit to a HEAD, a path list, a staged index, and a freshness window, not to its author. The Codex gate has no subagent transcript identity, so the bound-child step-aside is Claude only.
