# Remediation Baseline - Coverage Reference ([P0-T4], cycle 1)

Timestamp: 2026-12-02T19-34
Command: poetry run python SCRATCH/issue-30-remediation-coverage.py --save cycle1-start; poetry run python SCRATCH/issue-30-remediation-coverage.py --targets
EXIT_CODE: 1 (expected: `--targets` exits 1 because the four target files are below the floors at cycle start; no test suite ran in this task)
Output Summary:
- Orchestration Phase 0 baseline artifact: `FEATURE/evidence/baseline/pytest-coverage-baseline.2026-12-02T18-50.md`.
- Source used: `artifacts/python/coverage.json` of the full run recorded in `FEATURE/evidence/qa-gates/final-qc-pytest.2026-12-02T19-01.md`. `artifacts/test-execution/run-scope.pytest.json` records scope `full`, completed 2026-12-02T19:01:03Z, which is at or after the 19-01 stamp, so the report was saved as `SCRATCH/issue-30-cov-cycle1-start.json`.
- Rows (covered/total lines, covered/total branches; required; delta):
  - `quicken_helper/controllers/data_session.py`: 29/52, 0/4; required 34, 2; delta +5 lines, +2 branches.
  - `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py`: 38/269, 0/112; required 173, 50; delta +135 lines, +50 branches.
  - `quicken_helper/gui_viewers/merge_tab.py`: 287/490, 36/118; required 314, 52; delta +27 lines, +16 branches.
  - `quicken_helper/gui_viewers/probe_tab.py`: 23/130, 0/22; required 84, 10; delta +61 lines, +10 branches.
- Totals: lines 2880/4376 (65.81%), branches 605/1354 (44.68%).
- Mismatch with the plan's `### Target Files` table: none; the recomputed deltas equal the table values.
