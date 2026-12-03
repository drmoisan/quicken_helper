# privacy-tree-scan

Timestamp: 2026-12-03T16-33
Command: sh SCRATCH/issue-60-stage.sh; poetry run python -m scripts.privacy.check_private_data --mode tree --owner-patterns-file .privacy-deny-patterns.absent (PRIVACY_DENY_PATTERNS unset); poetry run python -m scripts.privacy.check_private_data --mode range --base BASE --head HEAD --owner-patterns-file .privacy-deny-patterns.absent
EXIT_CODE: 0
Output Summary: Final generic tree scan after the orchestrator decisions: exit 0; PRV001 to PRV012 all 0; baselined=3; stale=0; owner patterns not supplied (unchanged from privacy-tree-scan.2026-12-03T16-11.md). The three PRV011 entries are not judged without owner patterns, so they add no stale entry. Restage: one git add of the Staging paths, exit 0; 0 staged paths under .claude/agent-memory/ or .dev/epics/. Supplementary range scan of BASE...HEAD (committed range): exit 0, every rule 0, baselined=0, stale=0. No commit made.

```text
PRV001=0 PRV002=0 PRV003=0 PRV004=0 PRV005=0 PRV006=0 PRV007=0 PRV008=0 PRV009=0 PRV010=0 PRV011=0 PRV012=0 baselined=3 stale=0; owner patterns: not supplied; generic rules only
```
