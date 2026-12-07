# 2026-12-07-epic-62-closeout-records - Plan

- **Issue:** #73
- **Parent (optional):** none
- **Owner:** repository owner
- **Last Updated:** 2026-12-07T07-58
- **Status:** Draft
- **Version:** 1.0

## Required References

- Plan contract, test cadence, and evidence rules: `atomic-plan-contract`, `evidence-and-timestamp-conventions`, and `acceptance-criteria-tracking` skills under `.claude/skills/`.
- Tool routes, command-text restrictions, and the privacy scan route: `execution-environment` skill (`.claude/skills/execution-environment/SKILL.md`). This plan does not restate them.
- Policy rules: `.claude/rules/general-code-change.md`, `.claude/rules/general-unit-test.md`, `.claude/rules/tonality.md`.

**Work mode and scope.** Work Mode is `minor-audit`; the acceptance-criteria source is the `## Acceptance Criteria` section of `.dev/active/0073-epic-62-closeout-records/issue.md` (the feature folder holds no `spec.md` or `user-story.md` by design). The change is records only: Markdown under `.dev/` and `.claude/agent-memory/`. No production code, no test code, no file elsewhere.

**Applicable checks.** The change touches no Python, TypeScript, or PowerShell file, so no test suite applies, no runtime tier was resolved, and no coverage is measured; there is no `Phase 0 baseline` test run and no final-QA test gate, and the plan records this in the baseline and final artifacts instead of skipping a command. The checks that apply to Markdown records are: the whitespace check of `git diff --check`, the scope check of the branch diff, the staged-mode privacy scan, and the evidence cross-checks below. CI is the only runner of the full gates.

**Constraints.** The repository is public: committed text holds no personal data (no real names, email addresses, or account numbers; write "repository owner" where a person would be named). The executor does not commit on `main`, does not merge, and never reads `.privacy-deny-patterns`. Commit SHAs are read from git at execution time and are not copied into this plan.

## Implementation Plan (Atomic Tasks)

### Phase 0 — Baseline Capture

- [x] [P0-T1] Create `.dev/active/0073-epic-62-closeout-records/evidence/baseline/records-baseline.<timestamp>.md` recording the pre-change state from git: the unchecked `- [ ]` count of each `spec.md` and `user-story.md` under `.dev/active/0063-storage-settings-foundation`, `0065-amazon-export-adapter`, `0066-llm-categorizer-rules`, `0067-category-configuration`, `0068-split-builder-review-screen`, `0069-target-walmart-sync-receipts`, and `0070-probe-view-grocery-baseline`, and the `git status --porcelain` listing of the two epic status pages.
  - Acceptance: the artifact carries `Timestamp:`, `Command:`, `EXIT_CODE:`, `Output Summary:`; the per-file counts sum to 34 (5, 2, 11, 5, 2, 2, 2, 4, 1 across the nine files); the summary states that no format, lint, type-check, or test baseline exists because no code or test file changes.
- [x] [P0-T2] Edit `.dev/active/0073-epic-62-closeout-records/issue.md` so the heading `## Acceptance Criteria (early draft)` reads exactly `## Acceptance Criteria`, which the minor-audit contract requires as the AC source; change the heading only and leave every criterion line unchanged.
  - Acceptance: `grep -n "^## Acceptance Criteria$"` on that file returns one match, and the five criterion lines are byte-identical to the baseline.

### Phase 1 — Status Pages and Acceptance-Criteria Check-Off

- [x] [P1-T1] Verify `.dev/epics/all-in-one-helper/epic-status.md` against `origin/main`: list the merge commits of the integration pull request 71 and of the eight fast-mode direct child merges (features 63, 64, 67, 65, 66, 69, 68, 70, which have no child pull request) with `git log --merges origin/main`, confirm each recorded merge commit id exists and is an ancestor of `origin/main` with `git cat-file -e` and `git merge-base --is-ancestor`, confirm each child and the integration pull request 71 are stated as merged (the section `## Final Integration Pull Request` reads "Not opened" and is corrected to state pull request 71 merged), and correct any inaccurate value (id, order, pull request number, status) in that file only.
  - Acceptance: the file lists eight child merge commits (features 63, 64, 67, 65, 66, 69, 68, 70) and the pull request 71 merge commit, each an ancestor of `origin/main`; the findings and corrections are written to `.dev/active/0073-epic-62-closeout-records/evidence/other/status-page-check.<timestamp>.md` with `Timestamp:`, `Command:`, `EXIT_CODE:`, `Output Summary:`.
- [x] [P1-T2] Verify `.dev/epics/gui-modernization/epic-status.md` (untracked in this worktree) against `origin/main`: compare each child, pull request number, and merge commit it states with `git log --merges origin/main`, `git cat-file -e`, and `git merge-base --is-ancestor` (the merge of pull request 57 on `origin/main` is the reference for the integration merge), and correct any inaccuracy in that file only.
  - Acceptance: every merge commit id the file states exists and is an ancestor of `origin/main` (an id that is not is replaced by the id the history shows) and every status agrees with the merged state; the result is appended to the `status-page-check.<timestamp>.md` file of P1-T1 as a new section, or recorded in a new file with a later stamp when the first is already closed.
- [x] [P1-T3] Create `.dev/active/0073-epic-62-closeout-records/evidence/other/ac-checkoff.<timestamp>.md` with a header and a CI-evidence section: read run 47612043001 with `gh run view` and the check list of pull request 71 with `gh pr checks 71`, and record the run conclusion, the head it covers, and the nine check names with their conclusions.
  - Acceptance: the file carries `Timestamp:`, `Command:`, `EXIT_CODE:`, `Output Summary:`, and a table of the nine checks of workflow `CI` (including `Privacy scan`, `Postgres integration (Linux)`, and `CI Required Gate`); every criterion decision that follows cites this section by heading.
- [x] [P1-T4] Process `.dev/active/0063-storage-settings-foundation` (`spec.md` 5 unchecked, `user-story.md` 2 unchecked): for each unchecked line, classify it as an acceptance criterion or a non-criterion (for example a test-condition list), and for each criterion find evidence (CI section of the check-off file, committed files under the folder's `evidence/`, or code and tests on `origin/main` named by file and symbol or test name). Change `- [ ]` to `- [x]` only where evidence supports it, one line at a time, text unchanged; append one row per line (file, criterion text, classification, decision, evidence citation or reason left unchecked) to the check-off file under a heading for this child.
  - Acceptance: 7 rows are recorded; each `[x]` row cites an existing artifact or symbol; non-criteria are unchanged; an unchecked criterion carries a reason.
- [x] [P1-T5] Process `.dev/active/0065-amazon-export-adapter` (`spec.md`, 11 unchecked) with the same procedure as P1-T4 and append 11 rows under its own heading.
  - Acceptance: 11 rows recorded with the same evidence rules.
- [x] [P1-T6] Process `.dev/active/0066-llm-categorizer-rules` (`spec.md`, 5 unchecked) with the same procedure as P1-T4 and append 5 rows under its own heading.
  - Acceptance: 5 rows recorded with the same evidence rules.
- [x] [P1-T7] Process `.dev/active/0067-category-configuration` (`spec.md` 2, `user-story.md` 2) with the same procedure as P1-T4 and append 4 rows under its own heading.
  - Acceptance: 4 rows recorded with the same evidence rules.
- [x] [P1-T8] Process `.dev/active/0068-split-builder-review-screen` (`spec.md`, 2 unchecked) with the same procedure as P1-T4 and append 2 rows under its own heading.
  - Acceptance: 2 rows recorded with the same evidence rules.
- [x] [P1-T9] Process `.dev/active/0069-target-walmart-sync-receipts` (`spec.md`, 4 unchecked) with the same procedure as P1-T4 and append 4 rows under its own heading.
  - Acceptance: 4 rows recorded with the same evidence rules.
- [x] [P1-T10] Process `.dev/active/0070-probe-view-grocery-baseline` (`spec.md`, 1 unchecked) with the same procedure as P1-T4 and append 1 row under its own heading.
  - Acceptance: 1 row recorded with the same evidence rules.
- [x] [P1-T11] Reconcile the check-off file with the tree: confirm the rows total the recount of P0-T1 (34), that the number of `[x]` rows equals the number of lines changed from `- [ ]` to `- [x]` in the nine files (read from `git diff --cached` after staging the nine files), and that no `issue.md` of a child folder changed; append the totals as a closing section.
  - Acceptance: totals agree (rows = 34; checked rows = changed lines; unchecked rows each carry a reason); a mismatch is corrected before the task passes.
- [x] [P1-T12] [phase-gate] Run the phase gate for this records-only phase and write `.dev/active/0073-epic-62-closeout-records/evidence/qa-gates/phase-gate.P1.<timestamp>.md`: `git diff --check --cached` over the staged changed files must report no whitespace error, and the artifact records that stages 1 to 6 (format, lint, type check, architecture, unit, contract) have no tool for Markdown and that the unit stage lists "no selected tests".
  - Acceptance: artifact carries `Timestamp:`, `Command:`, `EXIT_CODE:` (0), `Output Summary:`, and the union statement.

### Phase 2 — Final Records QC

- [x] [P2-T1] Write `.dev/active/0073-epic-62-closeout-records/evidence/qa-gates/final-qc-static.<timestamp>.md` by staging the change set with `git add` and running `git diff --check --cached`, with the applicable-check statement from this plan.
  - Acceptance: `EXIT_CODE: 0`, a finding count of 0, and an `Output Summary:` that states no test gate applies and no coverage is measured because no code or test file changes.
- [x] [P2-T2] Verify scope: stage all changes with `git add`, then list `git diff --name-only --cached` and `git status --porcelain`, and record both in `.dev/active/0073-epic-62-closeout-records/evidence/qa-gates/scope-check.<timestamp>.md`; also list the committed diff of the merge base of `origin/main` and `HEAD` to `HEAD` if commits already exist.
  - Acceptance: every listed path starts with `.dev/` or `.claude/agent-memory/`; any other path is a failure and is removed or explained before the task passes.
- [x] [P2-T3] Run the privacy scan in staged mode, `python -m scripts.privacy.check_private_data --mode staged` through Poetry in module form per the `execution-environment` skill, with the change set staged, and record it in `.dev/active/0073-epic-62-closeout-records/evidence/qa-gates/privacy-scan.<timestamp>.md`. The scanner loads the owner patterns file itself; the executor does not open it.
  - Acceptance: `EXIT_CODE: 0` and the summary states no finding; a finding is fixed by rewording the text (for example "repository owner") and the scan is re-run.
- [x] [P2-T4] Check off in `.dev/active/0073-epic-62-closeout-records/issue.md` the first four criteria of `## Acceptance Criteria` one at a time as P1-T1, P1-T2, P1-T11, and P2-T2 evidence supports each (status page 1, status page 2, check-off file, scope), changing only `- [ ]` to `- [x]`; leave the fifth criterion (`CI` workflow on the pull request head, including `Privacy scan`) unchecked and list it as pending-CI in the self-review artifact.
  - Acceptance: four lines are `[x]`, one line stays `[ ]`, criterion text unchanged; the AC status summary of `acceptance-criteria-tracking` is reported.
- [x] [P2-T5] Walk the policy-audit, code-review, and feature-audit checklists (the repository holds no `.dev/templates/policy_audit/` folder; take the checklist items and row format from the committed precedent `.dev/active/0022-harness-baseline-integration/evidence/qa-gates/self-review.2026-12-02T13-35.md` and the sections of the `policy-audit-template-usage` skill) against the branch diff from the merge base of `origin/main` and `HEAD` and write `.dev/active/0073-epic-62-closeout-records/evidence/qa-gates/self-review.<timestamp>.md` with one PASS, FAIL, or N/A row per checklist item (tests, coverage, and code items are N/A with the records-only reason); fix any FAIL row and re-run P2-T1 to P2-T3 before rewriting it.
  - Acceptance: no FAIL row; the pending-CI criterion is listed; the artifact carries `Timestamp:`.

**Runtime tier rule:** no test suite is in scope, so no `Runtime tiers:` line applies; the plan has no test task at any tier, and CI is the full run for the pull request.

## Pre-Mortem

- Review checklists: P2-T5 walks every template under `.dev/templates/policy_audit/` against the diff; code-oriented items are recorded N/A with the records-only reason rather than omitted.
- Coverage: not applicable; no production or test file changes, so no coverage is measured and no `Phase 0 baseline` test run exists. P0-T1 and P2-T1 state this in their artifacts.
- Mirror parity: not applicable; no mirrored, bundled, or generated file and no fact of the execution-environment brief changes, so no brief-update task is needed.
- File size: not applicable to Markdown (exempt); no code file is created or edited.
- Test isolation: not applicable; no test runs. The plan names no `Invoke-PoshQCParallelTest`, `pytest -n auto`, or Jest run because none is required.
- CI-only behavior: the `CI` run on the pull request head, including `Privacy scan` (tree and range modes), is the only evidence for the fifth criterion; it stays unchecked and is listed pending-CI. A docs-only change-scope decision can skip heavy jobs, which is expected for this change.
- Evidence: every decision cites a CI check, a committed evidence file, or a symbol on `origin/main`; evidence files are named `<name>.<timestamp>.md` under `evidence/baseline/`, `evidence/other/`, and `evidence/qa-gates/` with the schema fields; no host path is recorded.

## Test Plan

- Unit: none; no code changes.
- Integration: the `CI` workflow on the pull request head (pending-CI criterion).
- Manual/CLI: `git log --merges`, `git cat-file -e`, `gh run view`, `gh pr checks`, `git diff --check`, and the staged-mode privacy scan.
- Coverage evidence: not applicable; no baseline, post-change, or comparison coverage artifact because no language gate is in scope.

## Open Questions / Notes

- The CI-dependent criterion is checked off by the item's own orchestrator run at S9 after the green gate, per `acceptance-criteria-tracking`, not by this plan.
