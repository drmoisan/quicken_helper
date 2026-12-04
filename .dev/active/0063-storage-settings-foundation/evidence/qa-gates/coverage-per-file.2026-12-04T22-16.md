# coverage-per-file

Timestamp: 2026-12-04T22-16
Command: sh SCRATCH/issue-63-covcheck.sh --files <27 production files>; --compare-all phase0; --compare-all phase0-jest (coverage of final-qc-pytest.2026-12-04T22-15 and final-qc-jest.2026-12-04T22-16)
EXIT_CODE: 0
Output Summary:
- --files: 27 of 27 PASS against 85% line and 75% branch (quicken_helper/storage/ 10 modules, settings/ 6 modules including field_checks.py, credentials/ 4 modules, five sidecar files, scripts/privacy/sources.py, desktop/shared/protocol/v1-methods.ts)
- Lowest figures: storage/postgres_container.py line 99.12%, branch 95.00%; sidecar/foundation_services.py line 97.37%, branch 100.00%; every other file 100.00%/100.00%
- --compare-all phase0: 92 entries, drops=0, no FAIL line
- --compare-all phase0-jest: 48 entries, drops=0, no FAIL line
- Repo-wide: Python line 99.46%, branch 98.03% (Phase 0 99.38%, 97.76%); Jest line 100.00%, branch 100.00% (Phase 0 100.00%, 100.00%)
- No omit, exclude, or coveragePathIgnorePatterns entry added (pyproject.toml and jest.config.cjs diff against BASE has no added omit or exclude line)
