# follow-ups

Timestamp: 2026-12-03T16-23
Command: none (record)
EXIT_CODE: 0
Output Summary: Follow-up entries: F1, F2 (now covering the PRV001 and PRV011 baseline entries), Q1, owner-pattern precedence, index-content reading of tree mode, diff-header quoting limitation, commit-metadata check before pushing, and the resolved rules.py size and owner-scan items; plus the Pull Request Statements section. Supersedes follow-ups.2026-12-03T16-07.md after the orchestrator decisions recorded in deviation.2026-12-03T16-23.md.

## Follow-Ups

- F1 - Owner creates the repository secret PRIVACY_DENY_PATTERNS (gh secret set PRIVACY_DENY_PATTERNS, value entered at the prompt or redirected from the local file). Reason: CI runs only the generic rules until the secret exists; this is an owner-side settings step.
- F2 - Fix the three baselined lines (.claude/settings.json line 80; .claude/skills/cleanup-merged-worktrees/SKILL.md lines 524 and 534) in the push-down source repository, push down again, then remove all six entries for those lines from config/privacy-baseline.json: the three PRV001 entries and the three PRV011 entries. Reason: push-down managed files cannot be edited here; the baseline entries are a temporary acceptance and are to be removed when the source is fixed. Once fixed upstream, the PRV001 entries become stale in every tree scan and the PRV011 entries become stale in tree scans with owner patterns loaded, which forces their removal.
- Q1 - Decide whether PRV011 also applies to tracked path names, with the path masked in the output. Reason: open question from the research; this change applies owner patterns to content and commit messages only.
- Owner-pattern precedence - The environment variable is read first; the local file .privacy-deny-patterns is read only when the variable yields no pattern ([P4-T1]). Reason: a CI secret must take precedence over a stray local file; record for owner confirmation.
- Tree mode reads index content - Tree mode reads each tracked path from the index (git cat-file blob :<path>), so staged edits are scanned and unstaged working-tree edits are not. Reason: the checkout uses core.autocrlf, and the baseline line hashes are computed from index content.
- Diff-header quoting limitation - parse_diff in scripts/privacy/sources.py does not unquote paths that git quotes (non-ASCII or special characters) in diff headers ([P3-T1]). Reason: such a path is reported in its quoted form; no current tracked path is affected.
- Commit-metadata check before pushing - The orchestrator checks the branch commits before pushing: author and committer identities are GitHub noreply addresses, and no commit message carries a session-link trailer. Reason: PRV012 and PRV006 in range mode fail the pull-request run otherwise.
- rules.py size - Resolved by orchestrator Decision 1: the PRV011 and PRV012 rules and the scan functions moved to scripts/privacy/scan.py; every module under scripts/privacy/ is below 500 logical lines (see deviation.2026-12-03T16-23.md).
- Owner scan PRV011 on push-down lines - Resolved by orchestrator Decision 2: spec B5 now accepts PRV011 entries for push-down manifest paths only; three PRV011 entries were added; the owner scan exits 0 with PRV011=0 (see deviation.2026-12-03T16-23.md and the latest privacy-owner-scan artifact).
- Stale scope of baseline entries - Staged and range modes no longer report stale entries, and a PRV011 entry is judged for staleness only when owner patterns are loaded. Reason: before this change, range mode in CI would have reported every unmatched entry as stale on every pull request, because a diff scan does not see unchanged lines; recorded for orchestrator and reviewer attention as a behavior change beyond the two decisions.

## Pull Request Statements

- CLAUDE.md edit authority: the ## Trunk and CI edit (eight checks, the Privacy scan sub-bullet, six jobs) is made under owner-authored issue #60 item 4 (spec D20).
- The singular status line Skipped 1 transfer transaction (left unchanged). supersedes the issue 58 spec B3 wording for a count of 1 (D19); both branches of the noun choice are covered.
- Spec B5 was amended by orchestrator decision: PRV011 baseline entries are allowed for push-down managed paths only, and stale entries are judged in tree mode only.
- CI evidence is pending for AC32, AC33, AC34, and AC46; they are verified on the pull-request run.
