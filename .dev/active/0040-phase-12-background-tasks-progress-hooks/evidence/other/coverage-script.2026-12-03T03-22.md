# Coverage Helper and Scripts — Issue #40 [P0-T4]

Timestamp: 2026-12-03T03-22
Command: env -u VIRTUAL_ENV poetry run python SCRATCH/issue-40-coverage.py --help
EXIT_CODE: 0
Output Summary: `SCRATCH/issue-40-coverage.py` created from the issue #38 helper with the seven production files of issue #40; `--help` exits 0. Task-check and phase-gate scripts created.

## Coverage helper modes (`SCRATCH/issue-40-coverage.py`)

Reads `artifacts/python/coverage.json` and normalizes `\` to `/` in file keys.

1. `--save <label>`: copies the report to `SCRATCH/issue-40-cov-<label>.json`.
2. `--table`: per-file covered/total lines and branches for `quicken_helper/` plus a TOTAL row.
3. `--totals`: repository totals; exit 1 below 85% line or 75% branch.
4. `--files`: the seven production files, PASS/FAIL against 85% line and 75% branch; exit 1 on FAIL or a missing file.
5. `--pct <label>`: the five modified files, saved versus current line and branch percentages; FAIL on any drop.
6. `--compare <label> <diff file>`: per-line and per-branch comparison with a saved report through the diff hunks (REMOVED and NEW lines reported); FAIL when a previously covered line or branch is now missing, or when an unmodified file loses covered lines or branches.
7. `--changed-lines <diff file> --new <path> [--new <path>]`: every added diff line and every line of each new file that the report lists as missing is a FAIL.

File list:
- New: `quicken_helper/utilities/progress.py`, `quicken_helper/controllers/task_runner.py`.
- Modified: `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py`, `quicken_helper/controllers/qif_loader.py`, `quicken_helper/controllers/data_session.py`, `quicken_helper/controllers/match_excel.py`, `quicken_helper/controllers/match_session.py`.

## Scripts

- `SCRATCH/issue-40-taskcheck.sh <cov modules|none> "<files>" <tests...>`: Black check, Ruff `--no-fix`, Pyright on the task files, then the launcher pytest run of the selection with `--cov=<module> --cov-branch --cov-report=term-missing` (informational); retries a launcher exit 75 up to 10 times.
- `SCRATCH/issue-40-phasegate.sh <tests...>`: Black check over `.`, Ruff `--no-fix`, Pyright repository-wide, then the launcher pytest run over the de-duplicated union; retries a launcher exit 75 up to 10 times.
- `SCRATCH/issue-40-static.sh`: the three static stages repository-wide (used for Phase 0 and the final static stage).
