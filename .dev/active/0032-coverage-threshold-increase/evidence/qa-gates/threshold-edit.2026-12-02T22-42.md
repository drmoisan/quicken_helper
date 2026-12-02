# Threshold Edit

Timestamp: 2026-12-02T22-42
Command: Edit of `CLAUDE.md` `## Coverage Thresholds`; then sh SCRATCH/issue-32-threshold.sh (runs `env -u VIRTUAL_ENV poetry run python SCRATCH/issue-32-coverage.py --check-claude-md`, Black `--check .`, Ruff `check --no-fix`, Pyright, and the change-set listing)
EXIT_CODE: 0
Output Summary: `CLAUDE.md` edited. `--check-claude-md` exit 0: line threshold 85, branch threshold 75, both whole lines present, no `interim` token and no stale potential-entry token in the section; CI comparison against the [P7-T2] report: line 91.89% (threshold 85%), branch 87.67% (threshold 75%), outcome pass. Black 0 (`152 files would be left unchanged.`), Ruff 0 (`All checks passed!`), Pyright 0 (`0 errors`).

- Consumed artifacts: `final-qc-pytest.2026-12-02T22-40.md` (stamp 2026-12-02T22-40; `--totals` PASS: line 4021/4376 = 91.89%, branch 1187/1354 = 87.67%) and `coverage-comparison.2026-12-02T22-41.md` (no `FAIL`). This artifact's stamp, 2026-12-02T22-42, is later than both (AC-3).
- New section body: the spec `## API / CLI Surface` replacement text, with the plan's one wording change: `raised them from the interim 64% and 44%` became `raised them from 64% line and 44% branch`. The threshold lines are exactly `- Line coverage >= 85%` and `- Branch coverage >= 75%`. The `(interim threshold; ...)` suffixes and the link to the potential entry were removed.
- Change set: outside `tests/`, `FEATURE`, and `.claude/agent-memory/`, `git diff --name-only HEAD` lists only `CLAUDE.md`, and `git status --porcelain` lists no untracked path.
- No test reads `CLAUDE.md`, so no test run was repeated.
