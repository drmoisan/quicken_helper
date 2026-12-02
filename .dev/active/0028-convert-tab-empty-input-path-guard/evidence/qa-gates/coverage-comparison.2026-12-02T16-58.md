# Coverage comparison against the Phase 0 baseline

Timestamp: 2026-12-02T16-58
Command: env -u VIRTUAL_ENV poetry run python SCRATCH/issue-28-coverage-summary.py (compared with coverage-record-baseline.2026-12-02T16-57.md)
EXIT_CODE: 0
Output Summary: No drop. Totals lines 2800 -> 2805 covered, branches 595 -> 599 covered. convert_tab.py lines 171 -> 180 covered, branches 26 -> 30 covered; missed lines 59 -> 59 and missed branches 30 -> 28, so every new line and branch is covered.

| Scope | Metric | Baseline covered/total | Final covered/total | Final percent |
|---|---|---|---|---|
| totals | lines | 2800/4346 | 2805/4355 | 64.41 |
| totals | branches | 595/1346 | 599/1348 | 44.44 |
| convert_tab.py | lines | 171/230 | 180/239 | 75.31 |
| convert_tab.py | branches | 26/56 | 30/58 | 51.72 |
