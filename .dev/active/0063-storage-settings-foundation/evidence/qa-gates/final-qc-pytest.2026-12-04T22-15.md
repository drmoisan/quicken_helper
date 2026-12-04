# final-qc-pytest

Timestamp: 2026-12-04T22-15
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov=quicken_helper --cov=scripts --cov-branch --cov-report=term-missing --cov-report=json:artifacts/python/coverage.json (through SCRATCH/issue-63-suite.sh); python SCRATCH/issue-63-coverage.py --save final / --totals / --table / --compare-all phase0
EXIT_CODE: 0
Output Summary:
- Pass type: full
- Tier: CURRENT
- Restart reason: pass 1 found the sources.py coverage drop (two malformed-quote cases added); pass 2 was followed by the [P8-T3] findings (validation.py at 575 lines split into validation.py and field_checks.py; os.environ read removed from a container test), recorded in deviation-final-qa-restart.2026-12-04T22-14; this is pass 3 and supersedes final-qc-pytest.2026-12-04T22-10
- Trigger files: quicken_helper/settings/validation.py, quicken_helper/settings/field_checks.py, tests/settings/test_settings_field_checks.py, tests/storage/test_storage_postgres_container.py
- Duration seconds: 10
- Result: launcher pytest -n auto (integration and golden lanes excluded) EXIT_CODE 0; 1906 passed, 0 failed; queue retries 0
- Repo-wide totals: line 99.46%, branch 98.03% (--totals PASS against 85% line and 75% branch); Phase 0 baseline line 99.38%, branch 97.76%
- Per-file (line/branch %): credentials/__init__ 100/100; credentials/keyring_store 100/100; credentials/policy 100/100; credentials/store 100/100; settings/__init__ 100/100; settings/field_checks 100/100; settings/model 100/100; settings/paths 100/100; settings/store 100/100; settings/validation 100/100
- Per-file (line/branch %): storage/__init__ 100/100; storage/catalog 100/100; storage/database 100/100; storage/engines 100/100; storage/errors 100/100; storage/migrations 100/100; storage/postgres_container 99.12/95.00; storage/selection 100/100; storage/types 100/100; storage/upsert 100/100
- Per-file (line/branch %): sidecar/__init__ 100/100 (Phase 0 100/100); sidecar/context 100/100 (Phase 0 100/100); sidecar/dispatcher 100/100 (Phase 0 100/100); sidecar/foundation_services 97.37/100; sidecar/handlers_settings 100/100; scripts/privacy/sources 100/100 (Phase 0 100/100)
- Comparison with phase0: 92 entries compared, drops=0
