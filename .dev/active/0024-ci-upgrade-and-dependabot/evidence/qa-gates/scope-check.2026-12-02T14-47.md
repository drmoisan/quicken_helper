# Scope Check (issue #24)

Timestamp: 2026-12-02T14-47
Command: sh SCRATCH/issue-24-scope-check.sh (calls env -u VIRTUAL_ENV poetry run python SCRATCH/issue-24-check-manifest.py)
EXIT_CODE: 0
Output Summary:
- git fetch origin: exit 0. BASE (git merge-base origin/main HEAD): bae53ceae864a79bf55cc52921b126c4b7af3856.
- AC-27: `git diff --name-only origin/main...HEAD -- quicken_helper tests` prints nothing; `git status --porcelain -- quicken_helper tests` prints nothing. PASS.
- AC-28: `git diff --name-only origin/main...HEAD -- .push-down-manifest.json` prints nothing. The 52 changed paths (`git diff --name-only BASE` plus the `git status --porcelain --untracked-files=all` path column) were compared with the 706 keys of `.push-down-manifest.json`: 0 paths are keys. PASS.
- AC-12: `git diff --name-only --diff-filter=A origin/main...HEAD -- .github/workflows` prints nothing; `git status --porcelain -- .github/workflows` lists only ` M .github/workflows/ci.yml` and ` M .github/workflows/devcontainer-ci.yml` (no added or untracked file). PASS.
- Spec `### Non-goals`: `git status --porcelain -- .devcontainer` and `git diff --name-only origin/main...HEAD -- .devcontainer` print nothing. PASS.
- AC-30: after `git fetch origin`, `git rev-parse origin/master` is 0e9231c90d88d84508eff287546f5eee3204db7a, equal to the [P0-T2] value in `evidence/baseline/refs-and-workflows.2026-12-02T14-34.md`. PASS.
- Changed paths outside the feature folder: `.github/dependabot.yml`, `.github/workflows/ci.yml`, `.github/workflows/devcontainer-ci.yml`, `CLAUDE.md`, `docs/developer-tooling.md`, `pyproject.toml`, the three `.dev/potential/` entries, `.dev/potential/promoted/2026-12-02-ci-upgrade-and-dependabot.md` (committed before execution), and four `.claude/agent-memory/` files that were modified or untracked before execution began (not written by this run).
- The checks ran on the uncommitted working tree; the orchestrator re-runs the history-based checks on the committed head.

Plan task: [P3-T3]
