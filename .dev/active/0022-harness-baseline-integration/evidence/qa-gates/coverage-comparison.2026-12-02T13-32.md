# Coverage Comparison

Timestamp: 2026-12-02T13-32
Task: [P4-T4]
Command: diff of the per-file rows of `evidence/baseline/pytest-coverage-baseline.2026-12-02T13-20.md` and the `SCRATCH/issue-22-coverage-summary.py` output of the [P4-T2] run (`evidence/qa-gates/final-qc-pytest.2026-12-02T13-31.md`)
EXIT_CODE: 0
Output Summary:
- Baseline (greatest `pytest-coverage-baseline.*.md`, 2026-12-02T13-20): line 64.29% (2789/4338), branch 44.13% (594/1346).
- Post-change (greatest `final-qc-pytest.*.md`, 2026-12-02T13-31): line 64.29% (2789/4338), branch 44.13% (594/1346).
- Thresholds stated in `CLAUDE.md`: line 64%, branch 44% (interim). Repo-wide line and branch figures are at or above both.
- Repo-wide delta: line +0.00, branch +0.00.
- Per-file delta: all 79 files under `quicken_helper/` show +0.00 line and +0.00 branch; the row diff of the two tables exits 0 (no per-file drop, no per-file change). The full per-file table is in `evidence/qa-gates/final-qc-pytest.2026-12-02T13-31.md`.
- Changed production files: none. New/changed-code coverage: N/A (AC-23 result in `evidence/qa-gates/scope-check.*.md`).
- Note: several files under `quicken_helper/` are below the interim figures individually (for example 17 files below 64% line coverage, including `qif_file_parser_emitter.py` at 15.07% and four files at 0.00%); each is unchanged from the baseline, and they are and are tracked by `.dev/potential/2026-12-02-coverage-threshold-increase.md`. No production file is excluded from measurement.
