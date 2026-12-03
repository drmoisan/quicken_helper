# Pull Request Body

Timestamp: 2026-12-03T16-41
Command: gh pr view 61 --json body
EXIT_CODE: 0
Output Summary: body of pull request 61 as created.

## Suggested title

feat(privacy): add privacy scanner and required Privacy scan CI gate (#60)

## Summary

- Adds a privacy scanner package under `scripts/privacy/` with twelve rules (PRV001 to PRV012) and three modes: tree, staged, and commit range. Findings are printed masked.
- Adds a hash-only baseline, `config/privacy-baseline.json`, with nine entries. All nine are for harness push-down managed files.
- Adds a required `Privacy scan` CI job and wires it into `CI full run` and `CI Required Gate`, which now require eight checks. `CLAUDE.md` and `docs/developer-tooling.md` are updated to match.
- Adds a pre-commit entry that runs the scanner in staged mode.
- Fixes identity data already present in the tree: planning documents, evidence files, one policy audit, and two push-down records. The fixes are by kind and count only; no removed value is restated here.
- Carries over three items from issue 58.

## Why

The repository is public. The owner rule is that only synthetic examples are committed and that personal or financial data never enters the repository. Until now nothing enforced that rule mechanically, and identity data had reached planning documents, evidence files, and records. Issue #60 adds a scanner that fails the build on such data, a baseline that does not itself store sensitive values, and a tree cleanup so the first full-tree scan passes.

## What Changed

### Scanner (`scripts/privacy/`)
- Twelve rules, PRV001 to PRV012, covering generic patterns and owner-supplied deny patterns.
- Modes: full tree, staged files, and a commit range.
- Output is masked, so a finding never reproduces the matched value.
- Owner-specific patterns are read from the repository secret `PRIVACY_DENY_PATTERNS`, not from the repository.
- Baseline: `config/privacy-baseline.json` stores hashes only, nine entries, all for harness push-down managed files that this repository must not edit by hand.
- Stale baseline entries are reported on full-tree scans only.

### CI and hooks
- New required job `Privacy scan` in `.github/workflows/ci.yml`; `CI full run` and `CI Required Gate` now require it, for eight checks in total.
- New pre-commit entry for staged mode.

### Tree fixes
- Identity data removed or replaced with neutral wording in planning documents, evidence files, one policy audit, and two push-down records. Counts and locations are in the evidence under `.dev/active/0060-privacy-guard/evidence/other/` (`tree-fix-authors`, `tree-fix-links`, `tree-fix-records`).

### Tests
- Unit tests for the scanner package, mirrored under `tests/`.

### Docs
- `CLAUDE.md` and `docs/developer-tooling.md` describe the eight-check CI layout and the scanner.
- Feature documents under `.dev/active/0060-privacy-guard/`.

### Carry-overs from issue 58
- Three carry-over items are included; see `.dev/active/0060-privacy-guard/evidence/other/follow-ups.2026-12-03T16-23.md`.

## Architecture / How It Fits Together

- The scanner is split into modules for rule definitions, file and git input collection, baseline handling, masked reporting, and the command-line entry point. The fifth module is a split from the approved plan (see Deviations).
- The CI job runs the scanner in full-tree mode. If `PRIVACY_DENY_PATTERNS` is not set, the job runs the generic rules only and reports that owner patterns were not supplied.
- The pre-commit entry runs staged mode locally; commit-range mode supports review of a branch range.
- `CI full run` and `CI Required Gate` fail unless `Privacy scan` succeeds.

## Verification

### Completed (from local evidence)
- pytest: 1598 tests, 99.38% line coverage and 97.76% branch coverage.
- Jest: 590 tests at 100% coverage.
- Black, Ruff, and Pyright: clean.
- Generic and owner-pattern full-tree scans: exit 0.
- AC32, AC33, AC34, and AC46 are confirmed by this pull request's CI run; they are not verified locally.

### Recommended
- `poetry run black --check .`
- `poetry run ruff check --no-fix`
- `poetry run pyright`
- `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov --cov-branch --cov-report=term-missing`
- `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest --coverage`
- Confirm the `Privacy scan` check passes in CI.

## Backward Compatibility / Migration Notes

- No production application behavior changes.
- `CI Required Gate` now requires the `Privacy scan` job; any branch protection that lists required checks by name should include it.
- Commits that add data matching a rule now fail the pre-commit entry and the CI job.

## Risks and Mitigations

- False positives from generic rules: findings can be handled with a hash-only baseline entry, but baseline entries for owner-pattern findings are permitted only for push-down managed paths.
- Owner patterns are absent until the secret exists: the job still runs the generic rules and states that owner patterns were not supplied.
- Rollback: revert this pull request; the change is limited to the scanner, CI wiring, documentation, and tree text fixes.

## Review Guide

1. `.dev/active/0060-privacy-guard/spec.md` and the deviation record `.dev/active/0060-privacy-guard/evidence/other/deviation.2026-12-03T16-23.md`.
2. `scripts/privacy/` and its tests.
3. `config/privacy-baseline.json`.
4. `.github/workflows/ci.yml`, the pre-commit configuration, `CLAUDE.md`, and `docs/developer-tooling.md`.
5. The tree fixes last; they are mechanical text edits and are the noisiest part of the diff.

### Deviations from the approved plan
- The scanner is split into a fifth module.
- The baseline may hold owner-pattern entries only for push-down managed paths.
- Stale reporting is limited to full-tree scans.

## Follow-ups

- Owner action, not part of this change: create the repository secret `PRIVACY_DENY_PATTERNS`. Until then the job runs the generic rules and reports that owner patterns were not supplied.
- Remaining follow-ups are recorded in `.dev/active/0060-privacy-guard/evidence/other/follow-ups.2026-12-03T16-23.md`.

## GitHub Auto-close

- Closes #60

🤖 Generated with [Claude Code](https://claude.com/claude-code)
