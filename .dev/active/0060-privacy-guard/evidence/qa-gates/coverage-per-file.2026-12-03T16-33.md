# coverage-per-file

Timestamp: 2026-12-03T16-33
Command: python SCRATCH/issue-60-coverage.py --files scripts/privacy/rules.py scripts/privacy/scan.py scripts/privacy/sources.py scripts/privacy/baseline.py scripts/privacy/check_private_data.py; --source ts --files desktop/renderer/merge/rowFormat.ts; --compare-all phase0; --source ts --compare-all phase0-jest
EXIT_CODE: 0
Output Summary: Every file PASS against 85% line and 75% branch; rowFormat.ts at 100% (from the last full Jest run, final-qc-jest.2026-12-03T16-05.md, no TypeScript change since). Python comparison: 84 files, 0 FAIL; TypeScript comparison: 47 files, 0 FAIL. Supersedes coverage-per-file.2026-12-03T16-06.md (four modules) after the scan.py split.

```text
PASS scripts/privacy/rules.py line 100.00% branch 100.00%
PASS scripts/privacy/scan.py line 100.00% branch 100.00%
PASS scripts/privacy/sources.py line 100.00% branch 100.00%
PASS scripts/privacy/baseline.py line 100.00% branch 100.00%
PASS scripts/privacy/check_private_data.py line 99.23% branch 96.88%
files exit=0
PASS desktop/renderer/merge/rowFormat.ts line 100.00% branch 100.00% statements 100.00%
ts files exit=0
compared 84 files against phase0: 0 FAIL
compared 47 files against phase0-jest: 0 FAIL
```
