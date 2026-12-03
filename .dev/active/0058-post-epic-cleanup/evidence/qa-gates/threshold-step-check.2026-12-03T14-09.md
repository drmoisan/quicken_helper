# Threshold Step Check

Timestamp: 2026-12-03T14-09
Command: sh SCRATCH/issue-58-threshold.sh
EXIT_CODE: 0
Output Summary: 5 of 5 cases as expected. The Python of step `Enforce Python coverage thresholds` (31 lines) was extracted from `.github/workflows/ci.yml` between the line ending in `<<'PY'` and the `PY` terminator, dedented, and run in `SCRATCH/threshold/<case>/` against a `CLAUDE.md` variant and a synthetic `artifacts/python/coverage.json`.

## Cases

| Case | Input | Expected | Observed |
|---|---|---|---|
| (a) | real `CLAUDE.md` copy; totals 90% line and branch | exit 0, `threshold 85%` and `threshold 75%` | exit 0; `Line coverage 90.00% (threshold 85% from CLAUDE.md)`, `Branch coverage 90.00% (threshold 75% from CLAUDE.md)` |
| (b) | heading renamed to `## Coverage Notes` | exit 1 with the heading message | exit 1; `CLAUDE.md has no '## Coverage Thresholds' heading.` |
| (c) | both threshold lines moved under a later `## Later Section` | exit 1 | exit 1; `CLAUDE.md does not state a line of the form '- Line coverage >= NN%'.` |
| (d) | real copy plus a decoy `- Line coverage >= 10%` in a later `## Decoy Section` | exit 0, still `threshold 85%` | exit 0; `threshold 85%` and `threshold 75%` |
| (e) | real copy; totals 50% line and branch | exit 1 | exit 1; `Coverage is below the thresholds stated in CLAUDE.md.` |

## Related checks

- `git diff BASE -- CLAUDE.md`: empty.
- `actionlint .github/workflows/ci.yml`: exit 0, no findings.
