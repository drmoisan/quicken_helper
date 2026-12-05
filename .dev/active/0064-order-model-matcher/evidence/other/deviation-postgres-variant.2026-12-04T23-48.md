# Deviation: No PostgreSQL Variant of the Orders Repository Tests

Timestamp: 2026-12-04T23-48
Task: [P2-T2]

- Planned condition: the spec allows a PostgreSQL variant of the repository tests when child 1 provides a PostgreSQL test engine factory.
- Finding ([P0-T1], child1-binding.2026-12-04T23-09.md): no PostgreSQL test engine factory exists; `quicken_helper/storage/postgres_container.py` holds a container helper only.
- Disposition: no PostgreSQL variant test is added. The orders repository tests run against the in-memory SQLite database from `create_memory_database(build_registry(), ...)`.
- Remaining PostgreSQL coverage: the orders migrations apply on PostgreSQL through the updated `tests/storage/test_storage_postgres_integration.py::test_postgres_migrations_apply_once` ([P2-T1]), which runs in the integration lane only. Status: pending integration CI.
