# Coverage Helper Script (P0-T4)

Timestamp: 2026-12-02T21-52
Command: env -u VIRTUAL_ENV poetry run python SCRATCH/issue-32-coverage.py --check-claude-md
EXIT_CODE: 1
Output Summary: The check fails against the current CLAUDE.md, as expected: printed threshold values `64` (Line) and `44` (Branch); the whole lines `- Line coverage >= 85%` and `- Branch coverage >= 75%` are absent; the section holds the `interim` token and the stale potential-entry token. CHECK-CLAUDE-MD: FAIL. This shows the check can fail.

## Script

- Location: `SCRATCH/issue-32-coverage.py` (scratch, not committed). It reads `artifacts/python/coverage.json` relative to the repository root and normalizes file keys by replacing `\` with `/`.

## Modes

- `--save <label>`: copies the report to `SCRATCH/issue-32-cov-<label>.json`.
- `--table`: one row per file under `quicken_helper/` as `<path> | <covered_lines>/<num_statements> | <covered_branches>/<num_branches>`, then a `TOTAL` row.
- `--totals`: `covered_lines/num_statements` and `covered_branches/num_branches` with percentages to two decimals (Python `:.2f`, as the CI step prints) computed from the counts, then `PASS` or `FAIL` against 86% line and 76% branch; exits 1 on `FAIL`.
- `--compare <source>`: a saved label, or a baseline artifact whose `--table` rows are parsed; prints one `FAIL` line per file whose covered lines or covered branches dropped, whose denominators differ, or that is missing; exits 1 on any `FAIL`.
- `--residual`: in-scope modules (spec `## Scope`) with missed branches and missed lines, sorted by missed branches, then missed lines, descending.
- `--check-claude-md`: applies the CI expression `^- {metric} coverage >= (\d+(?:\.\d+)?)%` (MULTILINE) for `Line` and `Branch`, prints both values and the CI comparison against the report totals, and exits 1 unless the `## Coverage Thresholds` section holds the whole lines `- Line coverage >= 85%` and `- Branch coverage >= 75%`, holds no `interim` token, holds no `.dev/potential/2026-12-02-coverage-threshold-increase.md` token, and the totals meet both values.

## Run Output (P0-T4)

```text
Line threshold value: 64
Branch threshold value: 44
Whole line '- Line coverage >= 85%': absent
Whole line '- Branch coverage >= 75%': absent
'interim' token in section: True
stale potential-entry token in section: True
CI comparison: Line coverage 77.77% (threshold 64%)
CI comparison: Branch coverage 58.49% (threshold 44%)
CI step outcome: pass
CHECK-CLAUDE-MD: FAIL
```

The report read here is the pre-existing local report (research measurement); [P0-T5] replaces it with the `Phase 0 baseline` run.
