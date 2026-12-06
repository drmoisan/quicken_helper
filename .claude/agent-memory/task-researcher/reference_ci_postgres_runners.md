---
name: ci-postgres-runners
description: GitHub windows-latest (Server 2025) ships PostgreSQL 17 stopped/disabled, no PG16; service containers need Linux runners
metadata:
  type: reference
---

Verified 2026-12-03 from actions/runner-images (Windows2025-VS2026 readme) and GitHub service-container docs:
windows-latest = Windows Server 2025; PostgreSQL 17.12 service `postgresql-x64-17`, Stopped, Disabled. No Postgres 16.
Service containers (e.g. `postgres:16`) require a Linux runner.

**How to apply:** for any quicken_helper Postgres 16 integration lane (epic #62 E2), propose an ubuntu-latest job with a service container; re-check the runner readme if the image changes.
