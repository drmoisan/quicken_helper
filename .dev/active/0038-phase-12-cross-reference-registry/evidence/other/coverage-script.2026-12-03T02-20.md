# Coverage Helper and Gate Scripts ([P0-T4])

Timestamp: 2026-12-03T02-20
Command: env -u VIRTUAL_ENV poetry run python SCRATCH/issue-38-coverage.py --help
EXIT_CODE: 0
Output Summary: Helper created at SCRATCH/issue-38-coverage.py (adapted from the issue #36 helper); `--help` prints the mode list and exits 0. Task-check and phase-gate scripts created.

## Helper Modes (`SCRATCH/issue-38-coverage.py`)

1. `--save <label>`: copies `artifacts/python/coverage.json` to `SCRATCH/issue-38-cov-<label>.json`.
2. `--table`: one row per `quicken_helper/` file as `<path> | <covered_lines>/<num_statements> | <covered_branches>/<num_branches>`, plus `TOTAL`.
3. `--totals`: repository line and branch totals with two-decimal percentages and PASS/FAIL against 85% line and 75% branch; exit 1 on FAIL.
4. `--files`: line and branch percentages of `quicken_helper/controllers/cross_reference_registry.py`, `quicken_helper/controllers/match_session.py`, and `quicken_helper/controllers/category_match_session.py` against 85% and 75%; exit 1 on any FAIL or missing file.
5. `--pct <label>`: saved and current line and branch percentages of the two modified files; FAIL when a current figure is below the saved one; exit 1 on any FAIL.
6. `--compare <label> <diff file>`: issue #36 rule (a covered line or executed branch of the saved report that still exists and is now missing prints FAIL; lines and branches inside deleted hunks are counted as REMOVED); a file absent from the saved report prints `NEW <path>`; exit 1 on any FAIL.
7. `--changed-lines <diff file> --new <path>`: prints `FAIL <path>:<line>` for every added diff line and every line of the `--new` file listed in `missing_lines`; exit 1 on any.
8. `--help`: prints the mode list.

## Scripts

- `SCRATCH/issue-38-taskcheck.sh <cov modules> "<lint files>" <test files...>`: Black check, Ruff `--no-fix`, Pyright on the task files, then the launcher pytest run of the selection with `--cov=<module> --cov-branch --cov-report=term-missing` (module figure informational). Retries a launcher exit 75 up to ten times.
- `SCRATCH/issue-38-phasegate.sh <test files...>`: Black check over `.`, Ruff `--no-fix`, Pyright repository-wide, then one launcher pytest run over the de-duplicated union. Retries a launcher exit 75 up to ten times.
- Supporting: `SCRATCH/issue-38-static.sh` (repository-wide static stages) and `SCRATCH/issue-38-full.sh <label>` (full launcher pytest run with coverage, then `--save`, `--totals`, `--table`).
