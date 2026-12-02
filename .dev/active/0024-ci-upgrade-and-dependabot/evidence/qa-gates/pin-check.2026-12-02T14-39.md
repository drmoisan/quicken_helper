# SHA Pin Check (issue #24, AC-4 first part)

Timestamp: 2026-12-02T14-39
Command: env -u VIRTUAL_ENV poetry run python SCRATCH/issue-24-check-workflows.py --extract-pin-check SCRATCH/issue-24-pin-check-step.sh; bash SCRATCH/issue-24-pin-check-step.sh (both inside sh SCRATCH/issue-24-workflow-tools.sh, from the repository root)
EXIT_CODE: 0
Output Summary:
- Extraction: exit 0; printed "Extracted the run: block of 'Require commit-SHA pinned actions'." The pipeline that ran is the committed `run:` block of that step in `.github/workflows/ci.yml`.
- Pin check: exit 0; printed `Every action reference is pinned to a full commit SHA.`
- Fail-before reference: `evidence/baseline/pin-check-baseline.2026-12-02T14-34.md` (exit 1, five unpinned references).
- Extraction negative path: run against the BASE version of `ci.yml` in a scratch directory (sh SCRATCH/issue-24-extract-negative.sh), the extraction printed "Step 'Require commit-SHA pinned actions' not found in .github/workflows/ci.yml." and exited 1.

Plan task: [P1-T4]
