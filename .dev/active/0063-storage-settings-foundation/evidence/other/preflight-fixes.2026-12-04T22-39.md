# Preflight Fixes: remediation cycle 1 (#63)

Timestamp: 2026-12-04T22-39
Plan: .dev/active/0063-storage-settings-foundation/remediation-plan.2026-12-04T22-29.md

## Fixes

1. `## Execution Terms` (BASE bullet) | stale anchor | The plan stated that the executor does not commit and anchored the cycle's changes on `HEAD`; the delegation requires a commit at the end of each phase, after which `git diff --name-status HEAD` would be empty. Added `CYCLE_BASE` (`HEAD` before [P0-T1], recorded in the [P0-T3] artifact) and anchored the cycle-change listing on it. The asserted scope set is unchanged.
2. `[P2-T1]` | stale anchor | `git diff --name-status HEAD` and the suppression comparison against `HEAD` content now use `CYCLE_BASE`, for the same reason. The assertion (every cycle path in `### Scope Paths`, no new suppression) is unchanged.
3. `[P2-T3]` | citation wording | "the diff from `BASE` plus working-tree changes" now reads "the diff from `BASE` to `HEAD` plus working-tree changes", so the committed Phase 1 changes are included explicitly. Meaning unchanged.

## Design check (spec.md, Finding 1)

- `### Settings`: invalid file left unchanged until the next successful update -> [P1-T2] (`test_invalid_settings_file_reports_unavailable_without_engine` asserts no write), [P1-T1] (`test_source_is_file_after_successful_update`).
- Storage `unavailable` for an invalid file, no engine call -> [P1-T2] (same test, `factory.calls == []`), `database()` -> `test_invalid_settings_file_database_raises_without_engine`.
- Data & State invariant "while engine is postgres no SQLite is opened" for an invalid file naming postgres -> [P1-T2] parametrized postgres case.
- `invalidate()` after an update that follows an invalid file -> [P1-T3] `test_update_settings_after_invalid_file_invalidates_selector`.
- `storage.status` result through the handler -> [P1-T3] `test_storage_status_reports_invalid_settings_file_through_handler`.
- Spec text -> [P1-T4] Grep acceptance.
No gap found.
