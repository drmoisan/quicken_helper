# Coverage Helper Script ([P0-T4])

Timestamp: 2026-12-02T23-44
Command: env -u VIRTUAL_ENV poetry run python SCRATCH/issue-34-coverage.py --help
EXIT_CODE: 0
Output Summary: the helper `SCRATCH/issue-34-coverage.py` compiles and lists six modes.

## Modes

1. `--save <label>`: copies `artifacts/python/coverage.json` to `SCRATCH/issue-34-cov-<label>.json`.
2. `--table`: one row per file under `quicken_helper/` as `<path> | <covered_lines>/<num_statements> | <covered_branches>/<num_branches>`, plus a `TOTAL` row.
3. `--totals`: covered/total lines and branches with two-decimal percentages and `PASS` or `FAIL` against 85% line and 75% branch; exits 1 on `FAIL`.
4. `--files`: line and branch percentages of the eight modified production files with `PASS` or `FAIL` against 85% and 75%; exits 1 on any `FAIL` or missing file.
5. `--compare <label> <diff file>`: per-file comparison with the saved report. Unmodified files fail only on a lower covered line or branch count (`scaling.py` prints `EXPECTED F11`); modified files fail per line or per branch that was covered at the saved run, still exists through the `git diff -U0` line map, and is now missing; deleted lines and branches are counted as `REMOVED`; a percentage decrease without a `FAIL` prints `EXPECTED <item> <path>`; `utils.py` absent prints `DELETED`. Exits 1 on any `FAIL`.
6. `--changed-lines <diff file>`: prints `FAIL <path>:<line>` for each added line that the report lists as missing; exits 1 on any.

File keys are normalized from `\` to `/`. Scratch locations are recorded as `SCRATCH`.
