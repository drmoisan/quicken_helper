# Remediation Gate ([P5-T1], remediation cycle 1)

Timestamp: 2026-12-02T19-50
Command: sh SCRATCH/issue-30-rem-gate.sh, which runs in order: env -u VIRTUAL_ENV poetry run black --check .; env -u VIRTUAL_ENV poetry run ruff check --no-fix; env -u VIRTUAL_ENV poetry run pyright; env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov=quicken_helper --cov-branch --cov-report=term-missing; poetry run python SCRATCH/issue-30-remediation-coverage.py --save cycle1-end; poetry run python SCRATCH/issue-30-remediation-coverage.py --targets
EXIT_CODE: 0
Pass type: full
Tier: CURRENT
Restart reason: none
Trigger files: none
Duration seconds: 14 (pytest step 7)
Output Summary:
- Black: exit 0, 0 findings (130 files would be left unchanged).
- Ruff --no-fix: exit 0, 0 findings (All checks passed!).
- Pyright: exit 0, 0 errors, 0 warnings.
- Architecture-boundary and contract stages: none defined in this repository.
- pytest (full suite per `### Remediation Gate Selection`; selection record `FEATURE/evidence/other/remediation-gate-selection.2026-12-02T19-50.md`): exit 0, 562 passed, 0 failed (cycle start 460 passed; +102 new test cases).
- `--targets`: exit 0. Rows from `artifacts/python/coverage.json`:
  - `quicken_helper/controllers/data_session.py`: lines 52/52 (100.00%), branches 4/4 (100.00%) - PASS.
  - `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py`: lines 254/269 (94.42%), branches 96/112 (85.71%) - PASS.
  - `quicken_helper/gui_viewers/merge_tab.py`: lines 436/490 (88.98%), branches 95/118 (80.51%) - PASS.
  - `quicken_helper/gui_viewers/probe_tab.py`: lines 130/130 (100.00%), branches 22/22 (100.00%) - PASS.
  - Totals: lines 3403/4376 (77.77%), branches 792/1354 (58.49%) - PASS against 64% line and 44% branch.
- Cycle-start comparison (from `FEATURE/evidence/remediation-baseline/coverage-reference.2026-12-02T19-34.md`): totals 2880/4376 lines and 605/1354 branches before; 3403/4376 and 792/1354 after.
- Integration and golden lanes excluded by the launcher (CI-only).
- One pass; no restart.
