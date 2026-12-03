# Feature Audit: Privacy Guard (#60)

---

**Audit Date:** 2026-12-03
**Feature Folder:** `.dev/active/0060-privacy-guard`
**Base Branch:** `origin/main`
**Head Branch:** `feature/privacy-guard-60`
**Work Mode:** `full-feature`
**Audit Type:** Initial audit after the pull-request CI run

---

## Scope and Baseline

- **Base branch:** `origin/main` (resolved `d1f313a105f2b440cdf5f88228e06d4d87b31823`; pull request 61 targets `main`)
- **Head branch/commit:** `feature/privacy-guard-60` (commit `97875a4b96a5bf557bc39533ba398defaeb8a92d`; equal to the pull request head)
- **Merge base:** `d1f313a105f2b440cdf5f88228e06d4d87b31823`
- **Evidence sources:**
  - Primary: `artifacts/pr_context.summary.txt` (generated at head `97875a4b96a5bf557bc39533ba398defaeb8a92d`, merge base above) and `git diff origin/main...HEAD` (108 paths)
  - Secondary baseline diff: `artifacts/pr_context.appendix.txt`
  - Feature evidence: `.dev/active/0060-privacy-guard/evidence/**`, including `evidence/qa-gates/ci-run.2026-12-03T16-41.md`, `evidence/other/pr-body.2026-12-03T16-41.md`, and `evidence/other/deviation.2026-12-03T16-23.md`
  - Additional evidence: reviewer `gh pr view 61 --json headRefOid,baseRefName,state` (head `97875a4`, base `main`, open); `gh run view 47153136369 --json jobs` (eight jobs and every step `success`); summary lines of the `Privacy scan` job log (counts only); per-file figures from `artifacts/python/coverage.json` and `artifacts/typescript/coverage/coverage-summary.json`; logical line counts of every changed covered file; generic privacy counts of the tree fixes; synthetic probes of the pure scanner functions
- **Feature folder used:** `.dev/active/0060-privacy-guard`
- **Requirements source:** `spec.md` v0.3 `## Acceptance Criteria` (AC1 to AC47) and `user-story.md` `## Acceptance Criteria` (12 criteria, U1 to U12 in source order)
- **Work mode resolution note:** `issue.md` states `- Work Mode: full-feature`, so `spec.md` and `user-story.md` are the authoritative sources.
- **Scope note:** AC32, AC33, AC34, AC46, and U9 depend on the pull-request CI run. That run succeeded in every check on the reviewed head. The delegation directs this review to check them off when the CI evidence supports them; the check-off is committed with the CI evidence records, and the S9 gate confirms the run on the final head.

---

## Acceptance Criteria Inventory

**Authoritative AC source files for this run:**
- `.dev/active/0060-privacy-guard/spec.md` — AC1 to AC47
- `.dev/active/0060-privacy-guard/user-story.md` — U1 to U12 (numbered here in source order)

### From spec.md

1. AC1: author lines in the six B1 files read `repository owner`; no other author value under `.dev/`.
2. AC2: no session link in the two `pr-body` records; generator lines kept.
3. AC3: issue 46 audit line 486 holds `<owner-pattern>`.
4. AC4: push-down record roots replaced; no PRV001 match.
5. AC5 to AC16: positive, negative, and boundary tests for PRV001 to PRV012.
6. AC17: binary blob skips content rules; path rules still apply.
7. AC18: rendered lines contain no part of a sample value.
8. AC19: exit codes 0, 1, and 2 for the listed cases.
9. AC20: owner-pattern loading from environment, file, both, neither.
10. AC21: staged, tree, and range mode coverage with a fake reader.
11. AC22: exact git argument lists; parsing of NUL and record separators.
12. AC23: range mode returns 1 for a non-noreply author or committer.
13. AC24: default runner tests; missing git and non-zero exit map to 2.
14. AC25: standard-library imports only; only the S603 `noqa`.
15. AC26: six baseline entries with hashes only.
16. AC27: baseline matching, stale, and validation tests, including PRV011 manifest-only acceptance.
17. AC28: `.gitignore` anchored lines and the test.
18. AC29: local owner scan exit 0 with PRV011 only on baselined push-down lines.
19. AC30: tree scan exit 0 on the head with the AC26 entries as the only baselined hits.
20. AC31: `privacy-scan` job and `needs:` wiring.
21. AC32 [CI]: SHA pins; `Workflow lint` passes.
22. AC33 [CI]: `Privacy scan` succeeds; range, tree, and check-ignore steps ran.
23. AC34 [CI]: every `CI` check succeeds; eight checks.
24. AC35: `CLAUDE.md` and `docs/developer-tooling.md` updates.
25. AC36: pre-commit hook; no `.githooks/`.
26. AC37 to AC39: issue 58 carry-overs.
27. AC40: per-file coverage; no regression.
28. AC41: `scripts` measured; no exclusion.
29. AC42: file sizes; no baseline entry.
30. AC43: deterministic tests.
31. AC44: unique test basenames.
32. AC45: local toolchain in one clean pass.
33. AC46 [CI]: Python test job including the threshold step succeeds.
34. AC47: summary fields test.

### From user-story.md

1. U1: repository-owned files free of identity data; B1 files fixed.
2. U2: violation reported with location and rule; no part of the value printed.
3. U3: exit codes 0, 1, 2.
4. U4: positive, negative, boundary tests per rule with synthetic run-time samples.
5. U5: owner patterns only from the environment or the ignored file; absent value reported, not failing.
6. U6: baseline with path, line, rule, hash; stale entries reported.
7. U7: full-tree scan passes on the head.
8. U8: range mode checks only the pull request's commits; fails on non-noreply identity and on a session link in a message.
9. U9 [CI]: job runs on pull requests and `main`, pinned, `Workflow lint`, required by both gates; documents updated.
10. U10: local hook through `.pre-commit-config.yaml`; not auto-installed.
11. U11: issue 58 carry-overs delivered.
12. U12: coverage per file with `scripts/` measured; deterministic tests.

---

## Acceptance Criteria Evaluation

| # | Criterion | Status | Evidence | Verification command(s) | Notes |
|---|-----------|--------|----------|--------------------------|-------|
| 1 | AC1 author lines | PASS | 44 author lines under `.dev/` in tracked files, 0 with a value other than `repository owner`. | `git grep -h '^- Author: ' -- .dev/` with inverse count | Already checked |
| 2 | AC2 session links removed | PASS | 0 tracked files with a session link; each `pr-body` record keeps 1 generator line; diff removes exactly one link line per file. | `git grep -cE`; `grep -c`; `git diff` of both files | Already checked |
| 3 | AC3 line 486 placeholder | PASS | `<owner-pattern>` present on line 486 (count 1); other alternatives unchanged in the diff hunk. | `sed -n 486p` with count | Already checked |
| 4 | AC4 push-down records | PASS | 2 placeholder values and 0 profile-path matches in each record; neither record is a manifest key. | `grep -c` per file; manifest count | Already checked |
| 5-16 | AC5 to AC16 rule tests | PASS | Required test names present in `test_privacy_rules.py` and `test_privacy_scan.py`; full suite 1598 passed; boundary behavior re-read in code (see code review). | final-QC pytest; test file read | Already checked |
| 17 | AC17 binary probe | PASS | `is_binary` checks the first 8192 bytes; `scan_blob` returns path findings before the binary check. | code read; test pass | Already checked |
| 18 | AC18 masking | PASS | `Finding` has no value field; renderer prints location, rule, and length only; test asserts no 4-character substring of any sample. | code read; test pass | Already checked |
| 19 | AC19 exit codes | PASS | `_run` returns 1 for unbaselined or stale, 0 otherwise; `main` maps `UsageError`, `BaselineError`, `SourceError` to 2. | code read; test pass | Already checked |
| 20 | AC20 owner-pattern loading | PASS | Environment first, then file; blank and `#` lines skipped; not-supplied line on stdout and stderr; exit unaffected. | code read; test pass; CI log | Already checked |
| 21 | AC21 modes | PASS | `collect_findings` routes staged, range (changes, messages, identities), and tree. | code read; test pass | Already checked |
| 22 | AC22 git argument lists | PASS | `diff --cached -U0`, `diff -U0 <base>...<head>`, `log --format=... <base>..<head>`, `ls-files -z`, `cat-file blob :<path>`. | code read; test pass | Already checked |
| 23 | AC23 range identity | PASS | `rule_prv012` per commit; CLI test returns 1 for each non-noreply field and 0 for both noreply. | test pass | Already checked |
| 24 | AC24 default runner | PASS | `which` `None` raises `GitNotFoundError`; non-zero exit raises `GitCommandError`; both map to 2; `subprocess.run` monkeypatched. | test read; test pass | Already checked |
| 25 | AC25 imports and `noqa` | PASS | Standard-library and `scripts.privacy` imports only; one `noqa`, the S603 form. | Grep of import lines and `noqa` | Already checked |
| 26 | AC26 baseline entries | PASS | Six entries, two manifest paths, fields `path`, `line`, `rule`, `line_sha256`, `action`; no value. | file read | Already checked |
| 27 | AC27 baseline tests | PASS | Matching, moved line, stale by hash and by absence, each validation error, PRV011 manifest-only acceptance and staleness. | test pass | Already checked |
| 28 | AC28 `.gitignore` | PASS | Both anchored lines added; test reads the committed file; CI `git check-ignore` step success. | diff read; CI step | Already checked |
| 29 | AC29 owner scan | PASS | `privacy-owner-scan.2026-12-03T16-33.md`: exit 0, PRV011 0, baselined 9, stale 0, counts only. Not re-run by the reviewer (the reviewer does not read the local pattern file). | evidence read | Already checked |
| 30 | AC30 tree scan | PASS | Local generic tree scan exit 0, baselined 3, stale 0; CI tree step the same. | evidence read; CI log summary | Already checked |
| 31 | AC31 CI job | PASS | Job name, runner, timeout, steps, `env:` use, conditions, and both `needs:` lists match B6. | `ci.yml` diff read | Already checked |
| 32 | AC32 [CI] pins and `Workflow lint` | PASS | Every `uses:` reference in `.github/workflows/` carries a 40-hex SHA (reviewer grep); `Workflow lint` success with steps `Lint workflows (actionlint)` and `Require commit-SHA pinned actions` success, run 47153136369 at `97875a4`. | `grep -n "uses:" .github/workflows/*.yml`; `gh run view 47153136369 --json jobs` | Newly checked off |
| 33 | AC33 [CI] `Privacy scan` | PASS | Job success; steps `Require the local pattern file to be ignored`, `Scan the pull request's commits`, and `Scan the full tree` each `success`; the log shows one range summary (baselined 0, stale 0) and one tree summary (baselined 3, stale 0). | `gh run view 47153136369 --json jobs`; job log summary lines | Newly checked off |
| 34 | AC34 [CI] all checks | PASS | Eight jobs, each `success`, including `CI full run` and `CI Required Gate`; run conclusion `success`, head `97875a4`, event `pull_request`. | `gh run view 47153136369 --json headSha,event,conclusion,jobs`; `gh pr view 61` | Newly checked off |
| 35 | AC35 documents | PASS | `CLAUDE.md` diff limited to count, list, job bullet, and `CI full run` count; `docs/developer-tooling.md` counts, table row, `## Privacy Scan` section with secret setup that puts no value in a command. | diff read | Already checked |
| 36 | AC36 pre-commit hook | PASS | Hook entry matches B7; listed in `## Pre-commit Hooks`; `.githooks/` absent. | diff read; `ls` | Already checked |
| 37 | AC37 `[ ]` case | PASS | Parameter and comment present; suite passes. | diff read | Already checked |
| 38 | AC38 singular status line | PASS | Both TypeScript tests expect the singular form for 1; plural kept for 2; Jest 590 passed. | diff read | Already checked |
| 39 | AC39 recorder test | PASS | `case_apply_splits` removed from the list; dedicated test asserts `(MATCH, {"clear_top_category": True})` and `3`. | diff read | Already checked |
| 40 | AC40 per-file coverage | PASS | Five modules 100% / 100% except `check_private_data.py` 99.23% / 96.88%; `rowFormat.ts` 100% / 100%; `--compare-all` 0 FAIL. | `coverage.json`; `coverage-summary.json` | Already checked |
| 41 | AC41 measurement config | PASS | `source = ["quicken_helper", "scripts"]`, `pythonpath = ["."]`, both `__init__.py` files exist and appear in `coverage.json`; no `omit` or `exclude` added; `jest.config.cjs` unchanged. | `pyproject.toml` diff; `coverage.json` | Already checked |
| 42 | AC42 file sizes | PASS | Largest changed covered file 729 logical lines (test; advisory Warning); none above 800; baseline file not in the diff. | reviewer line counts | Already checked |
| 43 | AC43 deterministic tests | PASS | No temporary file, process, network, real environment, pattern file, or wait in the new tests; samples assembled at run time. | Grep of test files; code read | Already checked |
| 44 | AC44 unique basenames | PASS | 0 duplicate basenames among `tests/**/test_*.py`. | reviewer run | Already checked |
| 45 | AC45 local toolchain | PASS | Final-QC static, pytest, and Jest records exit 0 in the final pass. | final-QC records | Already checked |
| 46 | AC46 [CI] Python test job | PASS | `quality-checks7 / Code Quality & Tests (3.13)` success, with step `Enforce Python coverage thresholds` `success`; `scripts` is in `[tool.coverage.run] source`. | `gh run view 47153136369 --json jobs`; `pyproject.toml` | Newly checked off |
| 47 | AC47 summary fields | PASS | `render_summary` emits `PRV001`-`PRV012`, `baselined`, `stale`, owner status; test passes. | code read; test pass | Already checked |
| 48 | U1 identity data removed | PASS | As AC1 to AC4 and AC30; owner-pattern hits only on baselined push-down lines (AC29). | as above | Newly checked off |
| 49 | U2 masked reports | PASS | As AC18. | as above | Newly checked off |
| 50 | U3 exit codes | PASS | As AC19. | as above | Newly checked off |
| 51 | U4 rule tests | PASS | As AC5 to AC16 and AC43. | as above | Newly checked off |
| 52 | U5 owner-pattern sources | PASS | As AC20, AC28, AC29; CI log shows the not-supplied state without failure. | as above | Newly checked off |
| 53 | U6 baseline and stale | PASS | As AC26 and AC27; stale entries are reported by tree mode (spec B5 v0.3). | as above | Newly checked off |
| 54 | U7 full-tree scan | PASS | As AC30 and the CI tree step. | as above | Newly checked off |
| 55 | U8 range mode | PASS | As AC22, AC23, and AC10 (session link in a commit message). | as above | Newly checked off |
| 56 | U9 [CI] job, pins, gates, documents | PASS | As AC31 to AC35; the job has no event condition, so it runs on pushes to `main`. | as above | Newly checked off |
| 57 | U10 local hook | PASS | As AC36. | as above | Newly checked off |
| 58 | U11 carry-overs | PASS | As AC37 to AC39. | as above | Newly checked off |
| 59 | U12 coverage and test policy | PASS | As AC40, AC41, AC43. | as above | Newly checked off |

---

## Summary

**Overall Feature Readiness:** PASS. Every criterion in both sources is verified.

**Criteria summary:**
- **PASS:** 59 criteria (47 spec, 12 user story)
- **PARTIAL:** 0 criteria
- **UNVERIFIED:** 0 criteria
- **FAIL:** 0 criteria

**Top gaps preventing PASS:**

1. None.

**Assessment of the disclosed handling:**

- Decision 1 (split into `scan.py`): structural only; tests moved with names and assertions unchanged; spec B2 and the API section name the fifth module.
- Decision 2 (PRV011 baseline entries for push-down paths only): manifest-only validation applies to PRV011 as to every other rule; PRV012 stays refused; tests cover acceptance, rejection for a repository path, and staleness.
- Stale scope (tree mode only; PRV011 only with owner patterns): changes which unmatched entries are reported, not which findings are suppressed. A stale or wrong entry can suppress only a byte-identical line in the same push-down managed file, so it cannot hide a new value on a pull request. Detail in the policy audit, section `Baseline and the third deviation`.
- Follow-ups F1 (repository secret) and F2 (push-down source fix) remain open by design.

**Recommended follow-up verification steps:**

1. Commit the check-off edits, `ci-run.2026-12-03T16-41.md`, `pr-body.2026-12-03T16-41.md`, and these review records to the pull request branch.
2. At the S9 CI green gate, confirm the run on the final head.
3. After F1, confirm that a CI tree run reports `owner patterns: <n> loaded from environment` with exit 0.

---

## Acceptance Criteria Check-off

Per the acceptance-criteria tracking rules and the delegation:
- AC1 to AC31, AC35 to AC45, and AC47 in `spec.md` were already checked at the committed head; this review re-verified them.
- Newly checked off by this review, on the evidence of the pull-request CI run at the reviewed head: `spec.md` AC32, AC33, AC34, and AC46.
- Newly checked off in `user-story.md`: U1 to U12. All twelve were unchecked at the committed head; each is PASS on the evidence above, and U9 on the CI run. Only `- [ ]` was changed to `- [x]`; the criterion text is unchanged.
- The `## Definition of Done` and `## Seeded Test Conditions (from potential)` checklists of `spec.md` are not acceptance criteria and were not edited.
- No criterion remains unchecked.

### AC Status Summary

- Source: `.dev/active/0060-privacy-guard/spec.md`, `.dev/active/0060-privacy-guard/user-story.md`
- Total AC items: 59 (47 spec, 12 user story)
- Checked off (delivered): 59 (47 spec, 12 user story)
- Remaining (unchecked): 0
- Items remaining: none

| Source File | Total AC | Checked (PASS) | Unchecked | Notes |
|-------------|----------|----------------|-----------|-------|
| `.dev/active/0060-privacy-guard/spec.md` | 47 | 47 | 0 | AC32, AC33, AC34, AC46 checked off by this review. |
| `.dev/active/0060-privacy-guard/user-story.md` | 12 | 12 | 0 | U1 to U12 checked off by this review. |
