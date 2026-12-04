# out-of-scope-paths

Timestamp: 2026-12-04T12-28
Command: git status --porcelain; git diff --cached --name-only
EXIT_CODE: 0
Output Summary:
- git status --porcelain: 11 entries, every one inside FEATURE (the plan file and the ten Phase 0 baseline artifacts).
- git diff --cached --name-only: no output (nothing staged).
- Pre-existing paths outside FEATURE: none.
- BASE (merge base of epic/all-in-one-helper-integration and HEAD) equals HEAD at the start of execution.
