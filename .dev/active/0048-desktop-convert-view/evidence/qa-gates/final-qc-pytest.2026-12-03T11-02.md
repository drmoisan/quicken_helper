# final-qc-pytest

Timestamp: 2026-12-03T11-02
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov=quicken_helper --cov-branch --cov-report=term-missing
EXIT_CODE: 0
Duration seconds: 12
Output Summary:
```text
quicken_helper\utilities\progress.py                                              27      0      4      0   100%
--------------------------------------------------------------------------------------------------------------------------
TOTAL                                                                           5426    215   1522     57    95%
Coverage JSON written to file artifacts/python/coverage.json
Coverage LCOV written to file artifacts/python/lcov.info
============================ 1465 passed in 9.47s =============================
```

Pass type: full
Tier: CURRENT
Restart reason: label text of the payee field aligned with the Tk text after the first full pass (the 10-59 artifacts are superseded)
Trigger files: desktop/renderer/convert/ConvertForm.tsx, tests/desktop/renderer/convert/ConvertView.test.tsx
Pytest: 1465 passed, 0 failed (baseline 1465 passed). Repository line 95%, 215 missed of 5426 statements, 57 partial branches of 1522: identical to the Phase 0 baseline; no Python file changed so every per-file figure equals the baseline.
