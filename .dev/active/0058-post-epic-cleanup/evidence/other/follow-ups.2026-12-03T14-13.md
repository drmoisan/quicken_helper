# Follow-ups

Timestamp: 2026-12-03T14-13
Command: none (record of deferred and dropped items, written before the feature review)
EXIT_CODE: 0
Output Summary: 13 entries, each with its disposition and reason, and the pull request statements.

## Deferred and dropped items

1. **`L--Split--` emission (QIF follow-up 2a) — dropped.** `QTransaction.emit_category` writes `--Split--` only through the model emitter, which no production writer calls; merged and converted QIF go through `legacy_write`, which writes the real category. `--Split--` matches the form Quicken uses for split transactions. `qif_file_parser_emitter.py` and `q_transaction.py` are unchanged (spec `## Out of Scope`).
2. **Shared test reporter double (`RecordingReporter` consolidation) — deferred.** Test-only churn with no behavior change, across test files with differing hooks, several of them near 500 lines.
3. **`dispatcher.py` docstrings — deferred.** The file is not otherwise touched by this feature.
4. **`TaskManager._start` registration leak — deferred.** Not otherwise touched by this feature; the fix needs its own test of the task registry lifecycle.
5. **ESLint `import/no-unresolved` setting — deferred.** Configuration change outside this feature's file set.
6. **`ConvertView` rejection branch — deferred.** Not otherwise touched by this feature.
7. **`app.test.tsx` listener-count assertion — deferred.** Not otherwise touched by this feature.
8. **Merge list export and task resolution after a sidecar restart (issue 49 follow-ups) — deferred.** Each needs a protocol design decision.
9. **Design follow-ups of issues 36, 40, and 42 (parser follow-ups, progress hooks, caching, versioned configuration, merge-flow pipeline) — deferred.** Each is feature-sized; the parser items require splitting `qif_file_parser_emitter.py` (697 logical lines) first.
10. **Whole-file threshold reader in `jest.config.cjs` — deferred.** It reads the threshold lines from all of `CLAUDE.md` rather than the `## Coverage Thresholds` section that the CI step now slices; `jest.config.cjs` is a never-edited file in this feature.
11. **Stale check list in `CLAUDE.md` `## Trunk and CI` — deferred.** `CLAUDE.md` is a never-edited file in this feature (AC16 requires an empty diff); the list is corrected in a separate change.
12. **Legacy duplicate CSV writers in `quicken_helper/legacy/qif_writer.py` — deferred.** This feature fixed the Tag and Labels columns in `quicken_helper/utilities/csv_profiles.py` only; removing or redirecting the legacy duplicates changes a legacy entry point and needs its own caller audit.
13. **Dependency-review job — deferred.** [P4-T4] took the defer branch: `gh api repos/{owner}/{repo}/dependency-graph/sbom` returned HTTP 404 (`evidence/other/dependency-review-precheck.2026-12-03T14-10.md`). Adding the job requires the owner to enable the dependency graph first; the v5.0.1 tag resolves to commit `bbc44d14a204704ccc493733616cd1e93a0321ec` for the later pin.

## Pull Request Statements

- The sidecar protocol version stays `1.0` (spec decision D4): `transfers_skipped` is an additive field of the `session.save` `finished_result`; `quicken_helper/sidecar/__init__.py` and `desktop/shared/protocol/v1-methods.ts` are unchanged.
- `apply_excel_splits` in `quicken_helper/controllers/match_excel.py` now returns `int` (the number of matched pairs skipped because the bank transaction holds a transfer); in-repo callers (`quicken_helper/sidecar/context.py` and the sidecar test doubles) are updated.
- CI evidence is pending for AC19 (action pins and `Workflow lint`), AC20 (every `CI` check including `CI Required Gate`), and AC26 (`quality-checks7 / Code Quality & Tests (3.13)` including `Enforce Python coverage thresholds`); they are verified from the pull-request run by the orchestrator's `ci-run` artifact.
