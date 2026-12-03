# Pytest Coverage Baseline (Phase 0 baseline)

Timestamp: 2026-12-03T07-31
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov=quicken_helper --cov-branch --cov-report=term-missing
EXIT_CODE: 0
Output Summary: 1177 passed, 0 failed (15.43s, pytest -n auto through the launcher, integration and golden lanes excluded). Repository totals: line 95.36% (statements 4637, missed 215), branch 92.85% (branches 1384, partial 57); combined terminal column 95%. 83 measured files under `quicken_helper`.

- Task: [P0-T2]
- Pass type: full
- Tier: CURRENT
- Saved report: `artifacts/python/coverage.json` copied to `SCRATCH/issue-45-coverage-phase0.json`.
- Comparison helper: `SCRATCH/issue-45-coverage-compare.py` compares per file (covered and total line and branch counts as exact fractions, `\` normalized to `/`) and in totals, printing one `FAIL` line per drop or missing file.
- Self-comparison: `poetry run python SCRATCH/issue-45-coverage-compare.py SCRATCH/issue-45-coverage-phase0.json SCRATCH/issue-45-coverage-phase0.json` exited 0 and printed `FAIL count: 0` with no `FAIL` line.
- In-scope Python files: none (this feature changes no `.py` file); the per-file baseline for all 83 files is the saved JSON.
