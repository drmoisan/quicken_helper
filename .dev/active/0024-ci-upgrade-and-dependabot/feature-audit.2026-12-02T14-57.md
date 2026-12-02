# Feature Audit: CI Upgrade and Dependabot (#24)

---

**Audit Date:** 2026-12-02
**Feature Folder:** `.dev/active/0024-ci-upgrade-and-dependabot`
**Base Branch:** `origin/main`
**Head Branch:** `feature/ci-upgrade-and-dependabot-24`
**Work Mode:** `full-feature`
**Audit Type:** Initial acceptance review

---

## Scope and Baseline

- **Base branch:** `origin/main` (commit `bae53ceae864a79bf55cc52921b126c4b7af3856`)
- **Head branch/commit:** `feature/ci-upgrade-and-dependabot-24` (commit `3ee6751886d19ccd56be3e7a5ef97e3880f9190c`, pull request #25)
- **Merge base:** `bae53ceae864a79bf55cc52921b126c4b7af3856`
- **Evidence sources:**
  - Primary: `artifacts/pr_context.summary.txt` (current at the reviewed head per the delegation) and `git diff bae53ce..3ee6751`
  - Secondary baseline diff: `artifacts/pr_context.appendix.txt`
  - Feature evidence: `.dev/active/0024-ci-upgrade-and-dependabot/evidence/**`
  - Additional evidence: reviewer commands `gh pr checks 25`, `gh run view 46907775422 --json ...` and `--log`, `gh api repos/<action>/commits/<tag> --jq .sha`, and the AC grep commands re-run on the head
- **Feature folder used:** `.dev/active/0024-ci-upgrade-and-dependabot`
- **Requirements source:** `spec.md` (AC-1 to AC-32) and `user-story.md` (US-1 to US-12)
- **Work mode resolution note:** `issue.md` states `- Work Mode: full-feature` explicitly.
- **Scope note:** two evidence files cited below (`evidence/qa-gates/ci-run.2026-12-02T14-54.md`, `evidence/qa-gates/push-down-validation.2026-12-02T14-54.md`) are present in the working tree but not committed at the reviewed head; the reviewer confirmed the CI facts independently through `gh`.

---

## Acceptance Criteria Inventory

**Authoritative AC source files for this run:**
- `.dev/active/0024-ci-upgrade-and-dependabot/spec.md` — primary source (AC-1 to AC-32)
- `.dev/active/0024-ci-upgrade-and-dependabot/user-story.md` — secondary source (US-1 to US-12, each mapped to spec AC numbers)

### From spec.md

1. AC-1: harness-read names, step location, `pull_request` branches, `workflow_dispatch` in `ci.yml`.
2. AC-2: jobs `Workflow lint` and `quality-checks7 / Python 3.13 static`; no job-level `uses:`; test job on `windows-latest`.
3. AC-3: `actionlint` exits 0 on the feature head.
4. AC-4: every external `uses:` matches `@<40 hex> # v<version>`; pin-check pipeline exits 0; tag-pin grep prints nothing.
5. AC-5: each pinned SHA equals `gh api repos/<owner>/<action>/commits/<tag> --jq .sha`.
6. AC-6: workflow-level `permissions: contents: read`, no `write`, `persist-credentials: false` on every checkout.
7. AC-7: workflow-level `concurrency` with `${{ github.event_name }}` in the group and pull-request-only cancellation in both files.
8. AC-8: `timeout-minutes` on every job with values 10, 15, 20, 5, 5, 30.
9. AC-9: `poetry check --lock` step in the static job; exits 0 locally.
10. AC-10: gate `if: always()`, `needs` every other job, `toJSON(needs)`, fails on non-success; no `skipped` in `ci.yml`.
11. AC-11: no `Dependency review` job.
12. AC-12: no `schedule:`; no workflow file added.
13. AC-13: threshold step parses `CLAUDE.md` lines and exits 1 when missing.
14. AC-14: no second copy of the thresholds in `ci.yml`.
15. AC-15: `CLAUDE.md` threshold lines unchanged.
16. AC-16 (CI-dependent): threshold step log prints thresholds with source `CLAUDE.md`, equal to `CLAUDE.md` values.
17. AC-17: Dependabot schema check exits 0 locally.
18. AC-18: Dependabot group structure.
19. AC-19: every supported ecosystem with a manifest has an entry, and every entry has a manifest.
20. AC-20: activation dependency recorded (`.dev/potential/` entry and deviation record).
21. AC-21: dev container workflow content.
22. AC-22: dev container dispatch run succeeded, or a non-blocking deviation record exists.
23. AC-23: `pyproject.toml` comment-only change.
24. AC-24: `CLAUDE.md` `## Trunk and CI` content.
25. AC-25: `docs/developer-tooling.md` content.
26. AC-26: `.dev/potential/` entry `dependency-review-job` content.
27. AC-27: no change under `quicken_helper` or `tests`.
28. AC-28: no push-down manifest path changed.
29. AC-29: `validate_push_down_integration` verdict `pass` on the final head.
30. AC-30: `origin/master` unchanged between `Phase 0 baseline` and final QA.
31. AC-31 (CI-dependent): newest `CI` `pull_request` run on the head concludes `success` with all five checks `success`.
32. AC-32 (CI-dependent): `gh pr checks <pr>` reports no failing and no pending check.

### From user-story.md

1. US-1 (AC-1) through US-12 (AC-31), as written in `user-story.md` `## Acceptance Criteria`.

---

## Acceptance Criteria Evaluation

| # | Criterion | Status | Evidence | Verification command(s) | Notes |
|---|-----------|--------|----------|--------------------------|-------|
| 1 | AC-1 harness-read names | PASS | `ci.yml` lines 1, 7-8, 104, 144, 187, 196 | File-content check | Already checked |
| 2 | AC-2 new jobs, no reusable workflow, Windows test job | PASS | `ci.yml` lines 31, 64, 107; no job-level `uses:` | File-content check | Already checked |
| 3 | AC-3 actionlint exit 0 | PASS | `final-qc-workflow-static.2026-12-02T14-46.md`; CI `Workflow lint` pass | `actionlint` | Already checked |
| 4 | AC-4 SHA pin form | PASS | Reviewer re-ran both greps: no output | `grep -nE 'uses:[[:space:]]*[^.[:space:]][^@]*@v[0-9]' .github/workflows/*.yml`; pin-check pipeline | Already checked |
| 5 | AC-5 SHAs equal GitHub tag commits | PASS | `action-sha-verification.2026-12-02T14-50.md`; reviewer obtained identical SHAs for checkout v7.0.1, setup-python v7.1.0, cache v6.1.0, upload-artifact v7.0.2 | `gh api repos/<action>/commits/<tag> --jq .sha` (4 calls) | Checked off by this review |
| 6 | AC-6 permissions and credentials | PASS | Both files `permissions: contents: read`; 4 checkouts with `persist-credentials: false` | File-content check | Already checked |
| 7 | AC-7 concurrency | PASS | `ci.yml` lines 15-17; `devcontainer-ci.yml` concurrency block | File-content check | Already checked; wording of the comment is a Minor code-review finding |
| 8 | AC-8 timeouts | PASS | 10, 15, 20, 5, 5 in `ci.yml`; 30 in `devcontainer-ci.yml` | File-content check | Already checked |
| 9 | AC-9 lock check | PASS | `ci.yml` line 92; `final-qc-python-static.2026-12-02T14-46.md` exit 0 | `env -u VIRTUAL_ENV poetry check --lock` | Already checked |
| 10 | AC-10 gate | PASS | `ci.yml` lines 195-213; `grep -n 'skipped'` prints nothing | File-content check | Already checked |
| 11 | AC-11 no dependency review | PASS | grep prints nothing | `grep -nE 'dependency-review|Dependency review' .github/workflows/*.yml` | Already checked |
| 12 | AC-12 no schedule, no added workflow | PASS | both commands print nothing | `grep -n 'schedule:'`; `git diff --name-only --diff-filter=A bae53ce...HEAD -- .github/workflows` | Already checked |
| 13 | AC-13 threshold parser fails closed | PASS | `ci.yml` lines 154-164 | File-content check | Already checked; section scoping is a Minor code-review finding |
| 14 | AC-14 single threshold copy | PASS | both greps print nothing | AC-14 grep commands | Already checked |
| 15 | AC-15 `CLAUDE.md` threshold lines unchanged | PASS | diff has no `+`/`-` threshold line | `git diff bae53ce...HEAD -- CLAUDE.md` | Already checked |
| 16 | AC-16 CI log prints thresholds from `CLAUDE.md` | PASS | CI run 46907775422 log: `Line coverage 64.29% (threshold 64% from CLAUDE.md)`, `Branch coverage 44.13% (threshold 44% from CLAUDE.md)`; `CLAUDE.md` lines 11-12 state 64% and 44% | `gh run view 46907775422 --log` | Checked off by this review |
| 17 | AC-17 Dependabot schema | PASS | `final-qc-workflow-static.*`: `ok -- validation done`; CI `Validate dependabot.yml` same | `uvx --from check-jsonschema==0.40.0 check-jsonschema --builtin-schema vendor.dependabot .github/dependabot.yml` | Already checked |
| 18 | AC-18 Dependabot structure | PASS | `.github/dependabot.yml` lines 5-37 | File-content check | Already checked |
| 19 | AC-19 ecosystem coverage | PASS | Tracked manifests: `pyproject.toml`, `poetry.lock`, `.pre-commit-config.yaml`, `.devcontainer/devcontainer.json`, workflows; each has an entry and each entry has a manifest at `/` | `git ls-files` filtered for supported manifest names | Already checked; reviewer re-verified |
| 20 | AC-20 activation dependency recorded | PASS | `.dev/potential/2026-12-02-dependabot-activation-default-branch.md`; `evidence/other/deviation-dependabot-first-run.2026-12-02T14-44.md` | File-content check | Already checked |
| 21 | AC-21 dev container workflow content | PASS | `devcontainer-ci.yml` lines 5-7, 28, 33, 38; no `pytest` | File-content check | Already checked |
| 22 | AC-22 dev container run or deviation | PASS | `evidence/other/deviation-devcontainer-ci-unexercised.2026-12-02T14-50.md` states the workflow with `workflow_dispatch` does not exist on the default branch and was not exercised; disposition non-blocking | File-content check | Checked off by this review (deviation branch of the criterion) |
| 23 | AC-23 `pyproject.toml` comment-only | PASS | diff changes two comment lines | `git diff bae53ce...HEAD -- pyproject.toml` | Already checked |
| 24 | AC-24 `CLAUDE.md` `## Trunk and CI` | PASS | `CLAUDE.md` lines 61-70 | File-content check | Already checked |
| 25 | AC-25 developer documentation | PASS | `docs/developer-tooling.md` `## Continuous Integration and Dependabot` | File-content check | Already checked |
| 26 | AC-26 dependency-review follow-up | PASS | `.dev/potential/2026-12-02-dependency-review-job.md` | File-content check | Already checked |
| 27 | AC-27 no production/test change | PASS | command prints nothing | `git diff --name-only bae53ce...HEAD -- quicken_helper tests` | Already checked |
| 28 | AC-28 no push-down path changed | PASS | manifest unchanged; no changed path is a key (reviewer loop over the 52 paths) | `git diff --name-only bae53ce...HEAD -- .push-down-manifest.json` | Already checked |
| 29 | AC-29 push-down validation pass | PASS | `evidence/qa-gates/push-down-validation.2026-12-02T14-54.md`: verdict `pass` at head `3ee6751`; the reviewer has no direct access to that MCP tool and relied on the evidence, consistent with the unchanged manifest (AC-28) | MCP `validate_push_down_integration` (orchestrator) | Checked off by this review; evidence file not yet committed |
| 30 | AC-30 `origin/master` unchanged | PASS | `git rev-parse origin/master` = `0e9231c90d88d84508eff287546f5eee3204db7a`, equal to the Phase 0 value | `git rev-parse origin/master` | Already checked |
| 31 | AC-31 CI run success with five checks | PASS | Run 46907775422: workflow `CI`, event `pull_request`, head `3ee6751886d19ccd56be3e7a5ef97e3880f9190c`, conclusion `success`; five checks pass | `gh run view 46907775422 --json headSha,event,conclusion,workflowName,status`; `gh pr checks 25` | Checked off by this review; the S9 gate re-verifies the final head after the evidence commit |
| 32 | AC-32 no failing or pending check | PASS | `gh pr checks 25` lists five checks, all `pass`, none pending | `gh pr checks 25` | Checked off by this review |
| 33 | US-1 (AC-1) | PASS | as AC-1 | — | Already checked |
| 34 | US-2 (AC-3) | PASS | as AC-3 | — | Already checked |
| 35 | US-3 (AC-4, AC-5) | PASS | as AC-4 and AC-5 | — | Checked off by this review |
| 36 | US-4 (AC-6, AC-7, AC-8) | PASS | as AC-6 to AC-8 | — | Already checked |
| 37 | US-5 (AC-13, AC-14) | PASS | as AC-13 and AC-14 | — | Already checked |
| 38 | US-6 (AC-17) | PASS | as AC-17 | — | Already checked |
| 39 | US-7 (AC-18, AC-19) | PASS | as AC-18 and AC-19 | — | Already checked |
| 40 | US-8 (AC-24, AC-25) | PASS | as AC-24 and AC-25 | — | Already checked |
| 41 | US-9 (AC-20, AC-26) | PASS | as AC-20 and AC-26 | — | Already checked |
| 42 | US-10 (AC-27, AC-28) | PASS | as AC-27 and AC-28 | — | Already checked |
| 43 | US-11 (AC-29) | PASS | as AC-29 | — | Checked off by this review |
| 44 | US-12 (AC-31) | PASS | as AC-31 | — | Checked off by this review |

---

## Summary

**Overall Feature Readiness:** PASS

**Criteria summary:**
- **PASS:** 44 criteria (32 spec, 12 user story)
- **PARTIAL:** 0 criteria
- **UNVERIFIED:** 0 criteria
- **FAIL:** 0 criteria

**Top gaps preventing PASS:**

1. None.

**Recommended follow-up verification steps:**

1. Commit `evidence/qa-gates/ci-run.2026-12-02T14-54.md`, `evidence/qa-gates/push-down-validation.2026-12-02T14-54.md`, the review artifacts, and the AC check-offs; then let the S9 CI green gate confirm `ci_gate.conclusion == "success"` with `ci_gate.head_sha` equal to the final PR head.
2. After owner activation of Dependabot, perform the checks in `.dev/potential/2026-12-02-dependabot-activation-default-branch.md` (first grouped pull request targets `main`, carries `dependencies`, has a green CI run) and observe the first `Dev Container CI` run.

---

## Acceptance Criteria Check-off

Per the acceptance-criteria tracking rules:
- Criteria evaluated as **PASS** were checked off in the authoritative source files where not already checked (checkbox change only, criterion text unchanged).
- No criterion is PARTIAL, FAIL, or UNVERIFIED.

Newly checked off by this review:
- `spec.md`: AC-5, AC-16, AC-22, AC-29, AC-31, AC-32.
- `user-story.md`: US-3, US-11, US-12.

### AC Status Summary

- Source: `.dev/active/0024-ci-upgrade-and-dependabot/spec.md`, `.dev/active/0024-ci-upgrade-and-dependabot/user-story.md`
- Total AC items: 44
- Checked off (delivered): 44
- Remaining (unchecked): 0
- Items remaining: None.

| Source File | Total AC | Checked (PASS) | Unchecked | Notes |
|-------------|----------|----------------|-----------|-------|
| `.dev/active/0024-ci-upgrade-and-dependabot/spec.md` | 32 | 32 | 0 | Checkbox-backed |
| `.dev/active/0024-ci-upgrade-and-dependabot/user-story.md` | 12 | 12 | 0 | Checkbox-backed |

The `## Definition of Done` and `## Seeded Test Conditions` checklists in `spec.md` are not acceptance criteria and were not changed.
