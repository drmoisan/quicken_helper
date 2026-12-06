# Final QC — pytest gate (P5-T2, restart pass)

Timestamp: 2026-12-05T23-03
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov --cov-branch --cov-report=term-missing
EXIT_CODE: 0
Pass type: full
Tier: CURRENT
Restart reason: region rename fix in `desktop/renderer/review/ReviewView.tsx` and new test in `tests/desktop/renderer/app.test.tsx` (`evidence/other/final-qa-restart.2026-12-05T23-02.md`)
Trigger files: `desktop/renderer/review/ReviewView.tsx`, `tests/desktop/renderer/app.test.tsx`
Duration seconds: 41 (launcher start 2026-12-05T23-03-16, end 2026-12-05T23-03-57; pytest session time 37.94 s)
Output Summary:
- 3276 passed, 0 failed, 0 errors, 170 warnings (one `pytest -n auto` run through the launcher; integration and golden lanes excluded by the launcher). Phase 0 baseline: 2990 passed, 0 failed; no new failing test.
- Repo-wide (from `artifacts/python/coverage.json` totals): line 99.69% (10318/10350), branch 98.73% (2480/2512). Phase 0 baseline: line 99.65%, branch 98.65%; no drop.
- Changed existing files: `quicken_helper/sidecar/dispatcher.py` line 100.00% (98/98), branch 100.00% (24/24); `quicken_helper/sidecar/context.py` line 100.00% (130/130), branch 100.00% (10/10); both equal the Phase 0 figure of 100%. `quicken_helper/storage/catalog.py` line 100.00% (22/22), branch 100.00% (2/2) (no Phase 0 per-file record; judged against the thresholds).
- New files: `quicken_helper/sidecar/handlers_review.py` 100.00% (123/123) / 100.00% (8/8); `quicken_helper/sidecar/payloads_review.py` 100.00% (39/39) / 100.00% (4/4); under `quicken_helper/splits/`: `__init__.py` 100/100 (0 statements), `allocation.py` 100.00% (45/45) / 100.00% (16/16), `builder.py` 100.00% (138/138) / 100.00% (36/36), `components.py` 100.00% (58/58) / 95.00% (19/20), `errors.py` 100.00% (8/8) / no branch, `fingerprint.py` 100.00% (25/25) / no branch, `flags.py` 100.00% (22/22) / no branch, `memo.py` 100.00% (32/32) / 100.00% (10/10), `migrations.py` 100.00% (27/27) / no branch, `model.py` 100.00% (165/165) / 100.00% (48/48), `reconcile.py` 100.00% (99/99) / 100.00% (28/28), `repository.py` 100.00% (98/98) / 100.00% (12/12), `review_records.py` 100.00% (79/79) / no branch, `service.py` 100.00% (114/114) / 100.00% (26/26), `upstream.py` 100.00% (58/58) / 100.00% (14/14).
- Every new and changed Python production file meets line >= 85% and branch >= 75%. Per-file figures read from `artifacts/python/coverage.json` with a helper script under `SCRATCH`.
