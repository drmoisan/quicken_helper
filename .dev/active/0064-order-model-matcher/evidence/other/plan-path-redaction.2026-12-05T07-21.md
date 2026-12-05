# Plan Host-Path Redaction Before Commit

Timestamp: 2026-12-05T07-21
Command: env -u VIRTUAL_ENV poetry run python -m scripts.privacy.check_private_data --mode staged
EXIT_CODE: 1
Output Summary: The first staged scan reported PRV001 user-profile-path 6 times, all in remediation-plan.2026-12-05T06-20.md (`## Execution Terms` WT definition and the five `### Command Forms` paths). The literal worktree path was replaced by the plan's own token `WT`, and the WT definition now describes the path without spelling it. No task, acceptance condition, or command shape changed; every task stays checked. The scan was re-run after re-staging (result in the commit report).
