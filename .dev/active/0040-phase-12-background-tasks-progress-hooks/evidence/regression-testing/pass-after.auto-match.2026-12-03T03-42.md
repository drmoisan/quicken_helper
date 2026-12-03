# Pass-After — `auto_match` Interruption Keeps Prior Pairs (AC-17) [P5-T2]

Timestamp: 2026-12-03T03-42
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest <matcher selection, 13 files> --cov=quicken_helper.controllers.match_session --cov-branch --cov-report=term-missing
EXIT_CODE: 0
Output Summary: 125 passed, 0 failed after the `quicken_helper/controllers/match_session.py` change. The fail-before node `tests/controllers/test_match_session_progress.py::test_auto_match_interrupted_midway_keeps_prior_pairs` now passes; the control `test_auto_match_ignores_manual_pair_on_its_candidate` still passes, as do `tests/controllers/test_match_session_registry.py::test_auto_match_discards_manual_matches` and `test_auto_match_return_equals_pairs`. `match_session.py` 161/161 lines and 45/46 branches (the missing branch 503->505 is the Phase 0 `nonmatch_reason` miss 437->439 at its shifted position).

Fail-before record: `evidence/regression-testing/fail-before.auto-match.2026-12-03T03-41.md`.

## Change

`auto_match` no longer clears `self._links` first; it links into a local `CrossReferenceRegistry[int, int]` (candidate selection in the new helper `_best_candidate`, which consults only the local registry) and commits with `self._links.replace_all(proposed.snapshot())` once, after the hooked loop and its `finally: progress.finish()`.
