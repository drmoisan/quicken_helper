# Final QC Pytest

Timestamp: 2026-12-03T14-11
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov=quicken_helper --cov-branch --cov-report=term-missing --cov-report=json:artifacts/python/coverage.json; then poetry run python SCRATCH/issue-58-coverage.py --save final --totals --table
EXIT_CODE: 0
Pass type: full
Tier: CURRENT
Restart reason: none
Trigger files: none
Duration seconds: 10
Output Summary:
- 1375 passed, 0 failed (one `pytest -n auto` run through the launcher; queue retries 0). Phase 0 baseline: 1323 passed, 0 failed.
- Totals: line 99.34%, branch 97.62%; `--totals` prints PASS for both metrics (Phase 0 baseline: line 99.33%, branch 97.60%).
- Touched production files (final / Phase 0 baseline):
  - quicken_helper/controllers/transfer_guard.py: line 100.00%, branch 100.00% (new file, no pre-change run)
  - quicken_helper/controllers/match_excel.py: line 98.84%, branch 96.55% (98.80%, 96.43%)
  - quicken_helper/controllers/category_match_session.py: line 100.00%, branch 100.00% (100.00%, 100.00%)
  - quicken_helper/controllers/pipeline.py: line 100.00%, branch 100.00% (100.00%, 100.00%)
  - quicken_helper/controllers/conversion_pipeline.py: line 100.00%, branch 100.00% (100.00%, 100.00%)
  - quicken_helper/sidecar/context.py: line 100.00%, branch 100.00% (100.00%, 100.00%)
  - quicken_helper/sidecar/handlers_session.py: line 100.00%, branch 100.00% (100.00%, 100.00%)
  - quicken_helper/legacy/qif_writer.py: line 98.35%, branch 96.36% (98.33%, 96.23%)
  - quicken_helper/utilities/csv_profiles.py: line 100.00%, branch 100.00% (100.00%, 100.00%)
- Snapshot `final` saved with 84 production files (Phase 0: 83; the added file is `transfer_guard.py`).
