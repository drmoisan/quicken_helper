# privacy-owner-scan

Timestamp: 2026-12-03T16-11
Command: test -f .privacy-deny-patterns (present); python -m scripts.privacy.check_private_data --mode tree with PRIVACY_DENY_PATTERNS unset (local file read by the scanner only)
EXIT_CODE: 1
Output Summary: Owner scan: exit 1; summary PRV011=6, every other rule 0, baselined=3, stale=0, owner patterns: 4 loaded from local file. Acceptance (exit 0, PRV011=0) NOT met; [P8-T5] left unchecked.
Location (counts only, no value): the 6 PRV011 findings fall on the same three push-down managed lines that config/privacy-baseline.json already accepts for PRV001 (.claude/settings.json line 80; .claude/skills/cleanup-merged-worktrees/SKILL.md lines 524 and 534), two findings per line (lengths 6 and 9). Spec D9 forbids baselining PRV011, and the plan forbids editing paths outside the feature paths, so no fix is possible here; the push-down source fix (F2) removes them. Consequence: once the secret PRIVACY_DENY_PATTERNS exists (F1), the CI tree step fails until F2 lands. No pattern text appears in this record.

## Output (p8t5-ownersum, last 3 lines, sanitized)

```text
local pattern file: present
exit=1
PRV001=0 PRV002=0 PRV003=0 PRV004=0 PRV005=0 PRV006=0 PRV007=0 PRV008=0 PRV009=0 PRV010=0 PRV011=6 PRV012=0 baselined=3 stale=0; owner patterns: 4 loaded from local file
```
