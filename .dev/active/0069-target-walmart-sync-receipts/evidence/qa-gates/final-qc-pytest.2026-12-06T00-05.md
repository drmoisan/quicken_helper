# Final QC: pytest full suite with coverage ([P6-T1], pass 3)

Timestamp: 2026-12-06T00-02
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov=quicken_helper --cov=scripts --cov-branch --cov-report=term-missing --cov-report=json:artifacts/python/coverage.json (launcher runs poetry run pytest -n auto, integration and golden lanes excluded); then python SCRATCH/issue-69-coverage.py --save final
EXIT_CODE: 0
Pass type: full
Tier: CURRENT
Restart reason: [P6-T3] size check found strict_readers.py at 530 logical lines (new production module limit 500); module split into shape_errors.py with a new test file
Trigger files: quicken_helper/orders/adapters/strict_readers.py, quicken_helper/orders/adapters/shape_errors.py, tests/orders/adapters/test_shape_errors.py
Duration seconds: 42
Output Summary:
- 3283 passed, 0 failed, 130 warnings (39.28s test time). Phase 0 baseline: 2649 passed, 0 failed. No new failing test. The rise of 634 holds this feature's tests and the merged sibling's (issue 66) tests.
- Repo-wide (coverage.json totals, quicken_helper + scripts): line 99.68% (10519 statements, 10485 covered), branch 98.48% (2570 branches, 2531 covered). Phase 0 baseline: line 99.59%, branch 98.44%. No repo-wide drop.
- Attribution (SCRATCH/issue-69-attrib.py over coverage.json and the saved `phase0` file set):
  - Files present at Phase 0 (147 files): line 99.59%, branch 98.44%, equal to the baseline.
  - This feature's added Python files (28 files): line 99.85%, branch 97.14%.
  - Files added by the merged sibling (issue 66: `quicken_helper/categorization/`, `handlers_categorize.py`, `payloads_categorize.py`; 19 files): line 100.00%, branch 100.00%; not attributed to this feature.
- Modified feature files: `quicken_helper/sidecar/dispatcher.py`, `quicken_helper/sidecar/context.py`, `quicken_helper/storage/catalog.py` each 100% line and 100% branch (per-file comparison in `coverage-per-file`).
- Warnings: 130 (Phase 0: 60). They are `ResourceWarning: unclosed database` and `tracemalloc` notes emitted at garbage collection and attributed to whichever test runs at that time; the class was present at Phase 0 (107 matching lines in the Phase 0 output). Non-blocking.
- Saved label `final` (280 entries). Superseded pass-2 artifact: `final-qc-pytest.2026-12-05T23-57.md`.
