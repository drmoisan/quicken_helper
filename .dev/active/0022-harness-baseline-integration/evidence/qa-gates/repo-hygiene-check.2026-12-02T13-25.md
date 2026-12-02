# Repository Hygiene Check (AC-22)

Timestamp: 2026-12-02T13-25
Task: [P2-T4]
Command: git rm --cached .coverage pyright.log pyright_errors.txt gui_errors.txt artifacts/orchestration/orchestrator-state.json artifacts/test-execution/run-scope.pytest.json; sh SCRATCH/issue-22-hygiene-check.sh (git ls-files, git check-ignore, on-disk test per path; git ls-files artifacts; git diff BASE -- .gitignore)
EXIT_CODE: 0
Output Summary:
- `.gitignore`: eleven repository-owned lines appended after `# END drm-copilot managed ignores` (`/artifacts/*`, `!/artifacts/claude-customizations/`, `/.claude/worktrees/`, `/.coverage`, `/.coverage.*`, `/coverage.xml`, `/htmlcov/`, `/.pytest_cache/`, `/pyright.log`, `/pyright_errors.txt`, `/gui_errors.txt`). `git diff BASE -- .gitignore` shows only added lines after the managed block; the managed block is unchanged.
- Untracked with `git rm --cached` (index only): `.coverage`, `pyright.log`, `pyright_errors.txt`, `gui_errors.txt`, `artifacts/orchestration/orchestrator-state.json`, `artifacts/test-execution/run-scope.pytest.json`. For each: `git ls-files` prints nothing, `git check-ignore` exits 0, and the file still exists on disk (`artifacts/orchestration/orchestrator-state.json` remains the live checkpoint).
- `git ls-files artifacts` prints only `artifacts/claude-customizations/push-down-20261202T122632Z.json` and `artifacts/claude-customizations/push-down-20261202T125222Z.json`; both push-down records are tracked.
- Git printed an informational LF-to-CRLF working-copy warning for `.gitignore`; not a finding.
- Task check: changed paths `.gitignore` and the six index removals; selection no selected tests (no test reads `.gitignore` or these files); format, lint, and type steps not applicable.
