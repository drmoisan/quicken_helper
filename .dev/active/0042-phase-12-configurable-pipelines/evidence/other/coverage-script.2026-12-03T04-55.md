# Scratch Helpers ([P0-T4])

Timestamp: 2026-12-03T04-55
Command: sh SCRATCH/issue-42-p0t4.sh (git show BASE:poetry.lock, BASE:pyproject.toml, BASE:.gitignore into SCRATCH; python SCRATCH/issue-42-coverage.py --help; python SCRATCH/issue-42-lockdiff.py SCRATCH/issue-42-base-poetry.lock poetry.lock; python SCRATCH/issue-42-imports.py quicken_helper/utilities/progress.py)
EXIT_CODE: 0
Output Summary: coverage helper `--help` exited 0; the lock comparer over the saved base lock and the current lock printed no line (0 lines, exit 0); the import lister self-test on `progress.py` printed only `stdlib` lines (exit 0). BASE is the merge base of origin/main and HEAD.

## Coverage helper (`SCRATCH/issue-42-coverage.py`)

Reads `artifacts/python/coverage.json` and normalizes `\` to `/` in file keys. Six modes:

1. `--save <label>`: copies the report to `SCRATCH/issue-42-cov-<label>.json`.
2. `--table`: one row per file under `quicken_helper/` (covered/total lines, covered/total branches) and a TOTAL row.
3. `--totals`: repository totals; exit 1 below 85% line or 75% branch.
4. `--files`: `quicken_helper/controllers/pipeline.py` and `quicken_helper/controllers/conversion_pipeline.py`, plus `quicken_helper/controllers/conversion_io.py` when it exists; `PASS`/`FAIL` against 85% line and 75% branch; exit 1 on any `FAIL` or missing file.
5. `--compare-all <label>`: every file of the saved run; covered/total line and branch fractions compared exactly (`fractions.Fraction`); one `FAIL` line per drop or per file missing now; exit 1 on any `FAIL`.
6. `--totals-compare <label>`: repository line and branch totals not below the saved run; exit 1 otherwise.

## Scripts

- `SCRATCH/issue-42-taskcheck.sh <cov modules|none> "<files>" <tests...>`: Black check, Ruff `--no-fix`, Pyright on the task files, the launcher pytest run of the selection with `--cov=<module> --cov-branch --cov-report=term-missing` (informational; exit 75 retried up to 10 times as a queue timeout), then the count of `.hypothesis` lines in `git status --porcelain`.
- `SCRATCH/issue-42-phasegate.sh <tests...>`: Black check over `.`, Ruff `--no-fix`, Pyright repository-wide, one launcher pytest run over the de-duplicated union, then the count of `.hypothesis` lines in `git status --porcelain`.

## Import lister (`SCRATCH/issue-42-imports.py`)

Lists the imported module names of a file with `ast`; marks each `stdlib` (in `sys.stdlib_module_names` or `__future__`), `allowed` (`quicken_helper.utilities.progress`), or `OTHER`; exit 1 on any `OTHER`.

## Lock comparer (`SCRATCH/issue-42-lockdiff.py`)

Reads two `poetry.lock` files with `tomllib` and prints one `ADDED`, `REMOVED`, or `CHANGED` line per package name or version difference. Saved base files: `SCRATCH/issue-42-base-poetry.lock`, `SCRATCH/issue-42-base-pyproject.toml`, `SCRATCH/issue-42-base-gitignore.txt`.
