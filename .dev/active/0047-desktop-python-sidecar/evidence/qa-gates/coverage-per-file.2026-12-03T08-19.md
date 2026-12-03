Timestamp: 2026-12-03T08-19
Command: env -u VIRTUAL_ENV poetry run python SCRATCH/issue-47-coverage.py --files; --compare-all phase0; --totals-compare phase0 (over artifacts/python/coverage.json of the [P4-T2] full run)
EXIT_CODE: 0
Output Summary:
Thresholds (CLAUDE.md `## Coverage Thresholds`): line >= 85%, branch >= 75%, per file. No production file is excluded from measurement.

| File | Line (covered/total) | Branch (covered/total) | Phase 0 line | Phase 0 branch | Result |
|---|---|---|---|---|---|
| quicken_helper/data_model/excel/excel_transaction.py | 93/93 = 100.00% | 38/38 = 100.00% | 90/90 = 100.00% | 38/38 = 100.00% | PASS |
| quicken_helper/sidecar/__init__.py | 4/4 = 100.00% | 0/0 = 100.00% | new | new | PASS |
| quicken_helper/sidecar/__main__.py | 57/57 = 100.00% | 10/10 = 100.00% | new | new | PASS |
| quicken_helper/sidecar/framing.py | 86/86 = 100.00% | 10/10 = 100.00% | new | new | PASS |
| quicken_helper/sidecar/dispatcher.py | 93/93 = 100.00% | 24/24 = 100.00% | new | new | PASS |
| quicken_helper/sidecar/tasks.py | 129/129 = 100.00% | 30/30 = 100.00% | new | new | PASS |
| quicken_helper/sidecar/context.py | 77/77 = 100.00% | 8/8 = 100.00% | new | new | PASS |
| quicken_helper/sidecar/payloads.py | 178/178 = 100.00% | 40/40 = 100.00% | new | new | PASS |
| quicken_helper/sidecar/handlers_session.py | 74/74 = 100.00% | 8/8 = 100.00% | new | new | PASS |
| quicken_helper/sidecar/handlers_match.py | 88/88 = 100.00% | 8/8 = 100.00% | new | new | PASS |

| Total | Phase 0 | Final | Result |
|---|---|---|---|
| Line | 4422/4637 = 95.36% | 5211/5426 = 96.04% | OK (no drop) |
| Branch | 1285/1384 = 92.85% | 1423/1522 = 93.50% | OK (no drop) |

- `--compare-all phase0`: 83 existing files compared exactly (covered/total fractions); 1 changed (excel_transaction.py, lines added and covered); FAIL count 0.
- AC: spec S23; user story U12 (coverage part).
