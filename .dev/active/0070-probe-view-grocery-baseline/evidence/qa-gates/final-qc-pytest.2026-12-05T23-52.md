# Final QC: pytest gate (P6-T3)

Timestamp: 2026-12-05T23-47
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov=quicken_helper --cov=scripts --cov-branch --cov-report=term-missing
EXIT_CODE: 0
Head: 87c168720380a163435b4ec2fc5fa786798802ff
Pass type: full
Tier: CURRENT
Restart reason: P6-T6 of the first pass found a change to `contracts/sidecar-protocol/v1/common.schema.json` outside the two `grocery` objects; fixed in commit `87c168720380a163435b4ec2fc5fa786798802ff`
Trigger files: contracts/sidecar-protocol/v1/common.schema.json
Duration seconds: 108
Output Summary:
- One full `pytest -n auto` run through the launcher on a clean tree; the launcher excluded the integration and golden lanes. pytest reported 36.98 seconds; 108 seconds is the wall-clock time of the launcher command, including any wait for the machine test-suite lock.
- Tests: 3538 passed, 0 failed, 0 errors (171 warnings). `Phase 0 baseline`: 2990 passed, 0 failed. No test that passed in the baseline fails.
- Repo-wide totals from `artifacts/python/coverage.json`: line 99.71% (10890 of 10922 statements); branch 98.83% (2613 of 2644 branches); combined terminal column 99%. `Phase 0 baseline`: line 99.65% (9182 of 9214), branch 98.65% (2259 of 2290). Both totals rose and both are above the `CLAUDE.md` thresholds (line 85%, branch 75%).
- Every new file under `quicken_helper/grocery/` and the three new sidecar files, and the five modified files, read 100.00% line and 100.00% branch; the rows are in `coverage-comparison.<timestamp>.md`.
- `tests/legacy/test_qdx_probe.py` and `tests/legacy/test_qdx_probe_cli.py` were part of the run, which had zero failures.
- The first pass, on head `97429315c687196451bbff2158ed4e6f6d22a407`, also exited 0 with 3538 passed and the same totals.
- Per-file figures were read from the JSON report with a helper script under SCRATCH (`issue-70-p6-cov.py`); the test output was written to `SCRATCH/issue-70-p6-pytest.log`.
