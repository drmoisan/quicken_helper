# Final QC — pytest gate (confirmation pass, integration sync)

Timestamp: 2026-12-06T00-57
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov --cov-branch --cov-report=term-missing
EXIT_CODE: 0
Head: 4b341e2b78acc6230150ad71a606f770ee682088
Pass type: confirmation
Tier: CURRENT
Restart reason: none
Trigger files: none
Duration seconds: 36 (launcher start 2026-12-06T00-57-27, end 2026-12-06T00-58-03; pytest session time 32.56 s)
Output Summary:
- 3459 passed, 0 failed, 0 errors, 169 warnings (one `pytest -n auto` run through the launcher; integration and golden lanes excluded by the launcher). Phase 0 baseline: 2990 passed, 0 failed; previous confirmation pass (head 35b390b): 3276 passed. The increase includes the #65 tests from the integration tip; no new failing test.
- Repo-wide (from `artifacts/python/coverage.json` totals): line 99.71% (11067/11099), branch 98.76% (2639/2672). Phase 0 baseline: line 99.65%, branch 98.65%; previous pass: 99.69% / 98.73%; no drop.
- Files touched by the conflict resolution: `quicken_helper/sidecar/context.py` 100.00% (141/141) / 100.00% (12/12); `quicken_helper/sidecar/dispatcher.py` 100.00% (99/99) / 100.00% (24/24).
- Other files changed by #68: `quicken_helper/storage/catalog.py` 100.00% (22/22) / 100.00% (2/2); `quicken_helper/sidecar/handlers_review.py` 100.00% (123/123) / 100.00% (8/8); `quicken_helper/sidecar/payloads_review.py` 100.00% (39/39) / 100.00% (4/4); under `quicken_helper/splits/`: `__init__.py` 0 statements, `allocation.py` 100.00% (45/45) / 100.00% (16/16), `builder.py` 100.00% (138/138) / 100.00% (36/36), `components.py` 100.00% (58/58) / 95.00% (19/20), `errors.py` 100.00% (8/8) / no branch, `fingerprint.py` 100.00% (25/25) / no branch, `flags.py` 100.00% (22/22) / no branch, `memo.py` 100.00% (32/32) / 100.00% (10/10), `migrations.py` 100.00% (27/27) / no branch, `model.py` 100.00% (165/165) / 100.00% (48/48), `reconcile.py` 100.00% (99/99) / 100.00% (28/28), `repository.py` 100.00% (98/98) / 100.00% (12/12), `review_records.py` 100.00% (79/79) / no branch, `service.py` 100.00% (114/114) / 100.00% (26/26), `upstream.py` 100.00% (58/58) / 100.00% (14/14).
- #65 handler module merged in: `quicken_helper/sidecar/handlers_orders_amazon.py` 100.00% (38/38) / 100.00% (10/10).
- No Python production file in the report is below line 85% or branch 75%. Per-file figures read from `artifacts/python/coverage.json` with a helper script under `SCRATCH`.
