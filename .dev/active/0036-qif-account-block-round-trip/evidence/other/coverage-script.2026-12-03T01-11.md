# Coverage Helper and Scripts (Issue #36, [P0-T4])

Timestamp: 2026-12-03T01-11
Command: env -u VIRTUAL_ENV poetry run python SCRATCH/issue-36-coverage.py --help
EXIT_CODE: 0
Output Summary: helper created and `--help` exits 0; six modes listed below; two scripts created (plus a full-suite wrapper and a static-stage wrapper used by [P0-T5], [P4-T1], and [P4-T2]).

## Helper `SCRATCH/issue-36-coverage.py` (adapted from the issue #34 helper)

Reads `artifacts/python/coverage.json` and normalizes `\` to `/` in file keys.

1. `--save <label>`: copies the report to `SCRATCH/issue-36-cov-<label>.json`.
2. `--table`: one row per file under `quicken_helper/` as `<path> | <covered_lines>/<num_statements> | <covered_branches>/<num_branches>`, plus a `TOTAL` row.
3. `--totals`: covered/total lines and branches, percentages to two decimals, and `PASS` or `FAIL` against 85% line and 75% branch; exits 1 on `FAIL`.
4. `--files`: line and branch percentages of `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py`, `quicken_helper/data_model/q_wrapper/q_transaction.py`, and `quicken_helper/legacy/qif_writer.py` with `PASS` or `FAIL` against 85% and 75%; exits 1 on any `FAIL` or missing file.
5. `--compare <label> <diff file>`: unmodified files fail only when the covered line or branch count drops; modified files map unchanged lines through the `git diff -U0` hunks and print `FAIL <path>:<line>` or `FAIL <path>:<from>-><to>` for a previously covered line or executed branch that still exists and is now missing; lines and branches inside deleted hunks are counted under `REMOVED`; exit-arc endpoints keep their sign. Exits 1 on any `FAIL`.
6. `--changed-lines <diff file>`: prints `FAIL <path>:<line>` for every added line that the report lists as missing; exits 1 on any.

## Scripts

- `SCRATCH/issue-36-taskcheck.sh`: Black check, Ruff `--no-fix`, and Pyright on the task's files, then the launcher pytest run of the selection with `--cov=<dotted module> --cov-branch --cov-report=term-missing` (informational). Retries the launcher on exit 75 (queue timeout), at most 10 attempts.
- `SCRATCH/issue-36-phasegate.sh`: Black check over `.`, Ruff `--no-fix`, Pyright repository-wide, then the launcher pytest run over the phase's union (deduplicated). Same exit-75 retry.
- Supporting wrappers: `SCRATCH/issue-36-static.sh` (repository-wide static stages) and `SCRATCH/issue-36-full.sh` (full suite with coverage followed by `--save`, `--totals`, `--files`, `--table`).
