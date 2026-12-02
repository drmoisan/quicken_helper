# Final QC Pytest

Timestamp: 2026-12-02T22-40
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov=quicken_helper --cov-branch --cov-report=term-missing; then env -u VIRTUAL_ENV poetry run python SCRATCH/issue-32-coverage.py --save final, --totals, --table
EXIT_CODE: 0
Output Summary: 832 passed, 0 failed (pytest exit 0). Line coverage 4021/4376 = 91.89%; branch coverage 1187/1354 = 87.67% (report counts from `artifacts/python/coverage.json`). `--totals`: Line PASS (margin 86%), Branch PASS (margin 76%), overall PASS (exit 0). `--save final` rewrote `SCRATCH/issue-32-cov-final.json`.

Pass type: full
Tier: CURRENT
Restart reason: [P7-T4] token search matched `mkdir` in a module docstring of a created test file; the docstring was reworded and the final QA loop restarted at [P7-T1] (`final-qc-python-static.2026-12-02T22-40.md`).
Trigger files: tests/legacy/test_qif_writer_legacy_write.py
Duration seconds: 11

## Comparison with the Phase 0 baseline

- Phase 0: 562 passed, 0 failed; line 3403/4376 = 77.77%; branch 792/1354 = 58.49%.
- Final: 832 passed, 0 failed; line 4021/4376 = 91.89%; branch 1187/1354 = 87.67%.
- Statement and branch denominators are unchanged (4376 and 1354); no production file was added, removed, or excluded.

## `--table` output

The per-file `--table` output of this run is identical, line for line, to the table recorded in `final-qc-pytest.2026-12-02T22-38.md` (verified with `diff --strip-trailing-cr`; the only change between the runs is a docstring). TOTAL: `4021/4376 | 1187/1354`.
