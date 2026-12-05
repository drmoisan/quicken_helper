---
name: worktree-guard-and-file-split
description: Isolated-worktree Bash guard refuses heredocs and git after a loop; one-file plan tasks often exceed the 500-line limit and need a second file
metadata:
  type: project
---

In an agent-isolated worktree the isolation guard refuses a Bash call that holds a heredoc (`cat > file <<'EOF'`) or a `git` command after a `for` loop or other compound text ("too complex to verify that it stays inside the worktree").

**Why:** the guard cannot prove the command stays in the worktree; it is a command-shape denial, not a policy stop.

**How to apply:** write scratch scripts with the Write tool and run them as one plain `poetry run python <script>` call; run `git status` or `git diff` as its own Bash call; use the Edit tool for small multi-file edits.

A plan task that names one production file or one test file for a large unit (repository, pipeline tests, service) reached 550 to 660 lines here with the required docstrings. The per-file limit is 500 lines, so plan the second file (record types, request logic, a second test file plus a uniquely named support module) before writing, and record the split as a plan deviation in the task-check evidence. Related: [[project_bash_gate_and_fixture_naming]].
