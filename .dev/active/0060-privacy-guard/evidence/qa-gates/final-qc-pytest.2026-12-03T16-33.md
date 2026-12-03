# final-qc-pytest

Timestamp: 2026-12-03T16-33
Command: sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov=quicken_helper --cov=scripts --cov-branch --cov-report=term-missing --cov-report=json:artifacts/python/coverage.json; issue-60-coverage.py --save final4; --totals; --files (five scripts/privacy modules); --compare-all phase0
EXIT_CODE: 0
Output Summary: Pass type: full
Tier: CURRENT
Restart reason: orchestrator decisions applied (split of rules.py into scan.py; PRV011 baseline entries for push-down paths; stale scope); then intent comments added above two loops and one comprehension flagged by the docstring check (second restart); then the PRV011 public allow-list constants moved back to rules.py so the handle stays in the rules.py allow-list only (third restart from formatting).
Trigger files: scripts/privacy/rules.py, scripts/privacy/scan.py, scripts/privacy/baseline.py, scripts/privacy/check_private_data.py, tests/scripts/privacy/test_privacy_rules.py, tests/scripts/privacy/test_privacy_scan.py, tests/scripts/privacy/test_privacy_baseline.py, tests/scripts/privacy/test_privacy_cli.py, config/privacy-baseline.json
Duration seconds: 10
Result: 1598 passed, 0 failed (previous final pass 1589; Phase 0 1375). Totals: line 99.38% PASS (min 85%), branch 97.76% PASS (min 75%); Phase 0 line 99.34%, branch 97.62%. --compare-all phase0: 84 files compared, 0 FAIL. The TypeScript suite was not re-run: no TypeScript file changed since its last full pass (final-qc-jest.2026-12-03T16-05.md).

## Output (fq4-pytest, scripts/privacy rows, sanitized)

```text
scripts\privacy\__init__.py              0      0      0      0   100%
scripts\privacy\baseline.py             79      0     24      0   100%
scripts\privacy\check_private_data.py  130      1     32      1    99%   428
scripts\privacy\rules.py               128      0     22      0   100%
scripts\privacy\scan.py                 60      0     18      0   100%
scripts\privacy\sources.py              99      0     24      0   100%
============================ 1598 passed in 7.72s =============================
PASS total line 99.38% (min 85%)
PASS total branch 97.76% (min 75%)
compared 84 files against phase0: 0 FAIL
```

Line 428 of check_private_data.py is the `__main__` guard (`raise SystemExit(main())`).
