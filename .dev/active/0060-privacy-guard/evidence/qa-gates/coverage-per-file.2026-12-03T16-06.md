# coverage-per-file

Timestamp: 2026-12-03T16-06
Command: issue-60-coverage.py --files <four scripts/privacy modules> desktop/renderer/merge/rowFormat.ts; --compare-all phase0; --source ts --compare-all phase0-jest
EXIT_CODE: 0
Output Summary: Per file: rules.py 100/100 PASS; sources.py 100/100 PASS; baseline.py 100/100 PASS; check_private_data.py line 99.19% branch 96.67% PASS (uncovered: the __main__ guard body); rowFormat.ts 100% statements, lines, branches PASS. Compare against Phase 0: 84 Python files, 0 FAIL; 47 TypeScript files, 0 FAIL.

## Output (p8t3-cov, last 10 lines, sanitized)

```text
PASS scripts/privacy/rules.py line 100.00% branch 100.00%
PASS scripts/privacy/sources.py line 100.00% branch 100.00%
PASS scripts/privacy/baseline.py line 100.00% branch 100.00%
PASS scripts/privacy/check_private_data.py line 99.19% branch 96.67%
PASS desktop/renderer/merge/rowFormat.ts line 100.00% branch 100.00% statements 100.00%
files exit=0
compared 84 files against phase0: 0 FAIL
compare py exit=0
compared 47 files against phase0-jest: 0 FAIL
compare ts exit=0
```
