# follow-ups

Timestamp: 2026-12-03T16-07
Command: none (record)
EXIT_CODE: 0
Output Summary: Follow-up entries: F1, F2, Q1, owner-pattern precedence, index-content reading of tree mode, diff-header quoting limitation, commit-metadata check before pushing, and the rules.py size deviation; plus the Pull Request Statements section.

## Follow-Ups

- F1 - Owner creates the repository secret PRIVACY_DENY_PATTERNS (gh secret set PRIVACY_DENY_PATTERNS, value entered at the prompt or redirected from the local file). Reason: CI runs only the generic rules until the secret exists; this is an owner-side settings step.
- F2 - Fix the three baselined PRV001 lines (.claude/settings.json line 80; .claude/skills/cleanup-merged-worktrees/SKILL.md lines 524 and 534) in the push-down source repository, push down again, then remove the entries from config/privacy-baseline.json. Reason: push-down managed files cannot be edited here; once fixed upstream the entries become stale and fail the scan, which forces their removal.
- Q1 - Decide whether PRV011 also applies to tracked path names, with the path masked in the output. Reason: open question from the research; this change applies owner patterns to content and commit messages only.
- Owner-pattern precedence - The environment variable is read first; the local file .privacy-deny-patterns is read only when the variable yields no pattern ([P4-T1]). Reason: a CI secret must take precedence over a stray local file; record for owner confirmation.
- Tree mode reads index content - Tree mode reads each tracked path from the index (git cat-file blob :<path>), so staged edits are scanned and unstaged working-tree edits are not. Reason: the checkout uses core.autocrlf, and the baseline line hashes are computed from index content.
- Diff-header quoting limitation - parse_diff in scripts/privacy/sources.py does not unquote paths that git quotes (non-ASCII or special characters) in diff headers ([P3-T1]). Reason: such a path is reported in its quoted form; no current tracked path is affected.
- Commit-metadata check before pushing - The orchestrator checks the branch commits before pushing: author and committer identities are GitHub noreply addresses, and no commit message carries a session-link trailer. Reason: PRV012 and PRV006 in range mode fail the pull-request run otherwise.
- rules.py size - scripts/privacy/rules.py has 713 logical lines against the plan target of fewer than 500 ([P2-T3], [P8-T3] left unchecked). Reason: twelve rules, the scan functions, and the mandatory docstrings do not fit; options are to accept 500 to 800 lines or to move the scan functions into a fifth module.

- Owner scan PRV011 on push-down lines - The [P8-T5] owner scan reports PRV011=6 on the three push-down lines that the baseline accepts for PRV001 (see privacy-owner-scan.2026-12-03T16-11.md). Reason: spec D9 forbids baselining PRV011 and the files cannot be edited here; F2 must land before the secret of F1 is created, or the CI tree step fails.

## Pull Request Statements

- CLAUDE.md edit authority: the ## Trunk and CI edit (eight checks, the Privacy scan sub-bullet, six jobs) is made under owner-authored issue #60 item 4 (spec D20).
- The singular status line Skipped 1 transfer transaction (left unchanged). supersedes the issue 58 spec B3 wording for a count of 1 (D19); both branches of the noun choice are covered.
- CI evidence is pending for AC32, AC33, AC34, and AC46; they are verified on the pull-request run.
