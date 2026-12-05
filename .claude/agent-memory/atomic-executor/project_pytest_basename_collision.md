---
name: pytest-basename-collision
description: tests/ has no __init__.py and pytest uses default import mode, so a new test file whose basename exists elsewhere fails collection
metadata:
  type: project
---

Pytest here runs in the default (prepend) import mode with no `__init__.py` anywhere under `tests/`, so every `test_*.py` basename must be unique across the tree; a duplicate fails collection with "import file mismatch". Existing generic names include `tests/orders/test_migrations.py`, `tests/categorization/test_repository.py`, and `tests/categorization/test_service.py`.

**Why:** found at the issue #68 preflight (2026-12-05): the plan named `tests/splits/test_migrations.py`, `test_repository.py`, and `test_service.py`.

**How to apply:** at preflight, check every new test basename against `find tests -name <basename>`; fix by a package prefix (`test_splits_migrations.py`, matching `test_storage_*` and `test_sidecar_*`) as a trivial path fix.
