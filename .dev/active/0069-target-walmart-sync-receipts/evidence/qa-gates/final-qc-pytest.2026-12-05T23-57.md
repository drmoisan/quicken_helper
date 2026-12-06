# Final QC: pytest full suite with coverage ([P6-T1])

Timestamp: 2026-12-05T23-57
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov=quicken_helper --cov=scripts --cov-branch --cov-report=term-missing --cov-report=json:artifacts/python/coverage.json (launcher runs poetry run pytest -n auto, integration and golden lanes excluded); then python SCRATCH/issue-69-coverage.py --save final
EXIT_CODE: 0
Pass type: full
Tier: CURRENT
Restart reason: pass 1 repo-wide branch coverage 98.40% below the Phase 0 baseline 98.44% (caused by this feature's new files); two tests added
Trigger files: tests/orders/adapters/receipts/test_receipt_adapter.py, tests/orders/adapters/receipts/test_receipt_reconcile.py
Duration seconds: 38
Output Summary:
- 3272 passed, 0 failed, 126 warnings (35.19s test time). Phase 0 baseline: 2649 passed, 0 failed. No new failing test.
- Repo-wide (coverage.json totals, quicken_helper + scripts): line 99.68%, branch 98.48% (10515 statements, 34 missed; 2570 branches, 37 partial). Phase 0 baseline: line 99.59%, branch 98.44%. No repo-wide drop.
- Attribution of the change since the Phase 0 baseline (SCRATCH/issue-69-attrib.py over coverage.json and the saved `phase0` file set):
  - Files present at Phase 0 (147 files): line 99.59%, branch 98.44%, equal to the baseline.
  - This feature's added Python files (27 files): line 99.85%, branch 97.14%.
  - Files added by the merged sibling (issue 66: `quicken_helper/categorization/` and two sidecar categorize modules, 19 files): line 100.00%, branch 100.00%; they are not attributed to this feature. The pass-count rise of 623 (2649 to 3272) holds both this feature's tests and the sibling's tests.
- Modified feature files: `quicken_helper/sidecar/dispatcher.py` 100/100, `quicken_helper/sidecar/context.py` 100/100, `quicken_helper/storage/catalog.py` 100/100 (per-file comparison in `coverage-per-file`).
- Warnings: 126 (Phase 0: 60). They are `ResourceWarning: unclosed database` and `tracemalloc` notes emitted at garbage collection and attributed to whichever test runs at that time; the same class was present at Phase 0. Non-blocking.
- Saved label `final` (275 entries).
