# deviation-integration-lane

Timestamp: 2026-12-04T22-02
Command: none (tests/storage/test_storage_postgres_integration.py is not run locally)
EXIT_CODE: 0
Output Summary:
- Non-blocking deviation: the Postgres integration lane is not run locally. Local test gates exclude the integration lane (test-execution policy), and the module also skips with a reason when QUICKEN_HELPER_TEST_POSTGRES_URL is unset.
- Evidence of record: the postgres-integration CI job (Postgres integration (Linux)), which runs pytest -m integration over tests/storage against a postgres:16 service container. In epic fast mode that job first runs on the integration pull request into main (pending integration CI).
- Local verification performed: Black, Ruff --no-fix, and Pyright report no finding for the file (task-check.P7-T1).
