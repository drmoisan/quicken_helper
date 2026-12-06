---
name: epic-child-preflight-traps
description: Epic-62 child plans anchor BASE on origin/main (wrong), and test_sidecar_main pins the sidecar module count; check both at preflight
metadata:
  type: project
---

- An epic child branch starts from the integration branch, so `git merge-base origin/main HEAD` lies before the epic's own committed documents (`.dev/epics/<slug>/epic.md` and inputs). Scope checks and `git diff BASE -- epic.md` hunk checks then cannot pass. Anchor BASE on `git merge-base epic/<slug>-integration HEAD`.
- `tests/sidecar/test_sidecar_main.py::test_sidecar_modules_import_no_network_or_schema_module` asserts the number of `quicken_helper/sidecar/*.py` files (9 at issue 63). Any plan adding a sidecar module must update it. It also denies direct imports of socket, http, asyncio, urllib, ssl, jsonschema in sidecar modules (AST scan, direct imports only).
- `tests/scripts/privacy/test_privacy_cli.py` contains `os.environ` in a docstring, so a determinism Grep over edited test files must allow it.
- Issue 67 round 2: the plan added two sidecar modules without the `test_sidecar_main` count disposition (fixed in place as validator-blind). Also check that a symbol used by an earlier task's module (for example a `StrEnum` field type) is not defined in a module a later task creates and that imports the earlier one; that is an import cycle, fixed by defining it low and re-exporting.
- Issue 70 confirming round: the same `test_sidecar_main` count disposition was missing again (fixed in place), and the schema-then-TS task split (see [[protocol-contract-coupling]]) recurred and was returned substantive on the second round. Check both on the first round so they do not reach the round that halts.
- Issue 64 round 3: model-invariant plans tested `>= 0` fields only for zero acceptance (no per-field negative rejection), left the OD2 discount subtraction undiscriminated (zero discounts pass either sign), and again missed the `$ref` decimal guard of [[protocol-contract-coupling]]. Check every sign/direction rule per field on round 1.
- Issue 70 round 3 (v1.4): the -32007 busy gate lives only in `Dispatcher.dispatch` (no handler injection), so a busy test placed in the handler task before the registration task cannot pass; and each param must be traced handler -> service -> port (date range to the item source, `reanalyze: true`), not just the handler's default.
- Issue 64 round 5: a persistence task (`match_repository.py`, signature `replace_auto_results(result: MatchResult)`) was ordered before the task that creates the matching value types (`TargetRef`, `MatchResult` in `matching/targets.py`, `assign.py`). Check every type in each task's spec signatures against the task that creates it; also watch for a `matching/__init__.py` re-export of a service that imports the repository (import cycle).
- The worktree had no `scripts/dev_tools/` validator CLI and no `.venv` at preflight.

**Why:** found at the issue 63 preflight (epic 62 child 1).
**How to apply:** check these on every epic-62 child preflight that touches the sidecar or the privacy tests. Related: [[privacy-scan-uncommitted]], [[preflight-coverage-compare]].
