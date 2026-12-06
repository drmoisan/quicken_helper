---
name: pytest-basename-collision
description: tests/ has no __init__.py, so two test or support modules with one base name fail pytest collection; check new test names at preflight
metadata:
  type: project
---

`tests/` has no `__init__.py` and pytest runs in its default import mode, so every test and support module is imported by base name. Two files with one base name (for example `tests/controllers/test_pipeline.py` and a new `tests/categorization/test_pipeline.py`) fail collection in the full run, while each passes when selected alone.

**Why:** found at the issue 66 second preflight (epic 62 child 5). Generic names such as `test_repository.py`, `test_service.py`, `test_settings.py`, and `fakes.py` also collide across epic children that merge into one integration branch.

Issue 64 round 6: the same collision recurred (`test_adapter.py`, `test_repository.py`, `test_service.py` vs children 65, 66, 68). Also, a helper in a parent test folder (`tests/orders/strategies.py` used from `tests/orders/matching/`) is not resolvable by Pyright as a bare import; specify `tests.orders.strategies` (namespace import from the repo root).

Issue #68 preflight (2026-12-05): the plan named `tests/splits/test_migrations.py`, `test_repository.py`, and `test_service.py`; fixed by the package prefix (`test_splits_migrations.py`), matching `test_storage_*` and `test_sidecar_*`.

**How to apply:** at preflight, compare each new Python test and support base name with `git ls-files tests` and with the prepared plans of upstream children; fix in place by a package infix (`test_<package>_<name>.py`) when the assertions are unchanged. Also note that the Grep tool's brace glob with a slash in an alternative returned no matches here; use one path per call. Related: [[epic-child-preflight-traps]], [[protocol-contract-coupling]].
