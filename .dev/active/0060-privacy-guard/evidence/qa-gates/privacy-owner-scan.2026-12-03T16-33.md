# privacy-owner-scan

Timestamp: 2026-12-03T16-33
Command: test -f .privacy-deny-patterns (present/absent only); poetry run python -m scripts.privacy.check_private_data --mode tree (PRIVACY_DENY_PATTERNS unset, so the scanner reads the local file)
EXIT_CODE: 0
Output Summary: Local pattern file present. Owner scan exit 0; 0 finding lines; PRV011=0 and every other rule 0; baselined=9 (3 PRV001 hits and 6 PRV011 hits on the three baselined push-down managed lines, per amended spec B5); stale=0; owner patterns loaded from local file. No file outside the feature paths was edited. Counts only; no pattern text. Supersedes privacy-owner-scan.2026-12-03T16-11.md (exit 1, PRV011=6).

```text
local pattern file: present
exit=0
finding lines: 0
PRV001=0 PRV002=0 PRV003=0 PRV004=0 PRV005=0 PRV006=0 PRV007=0 PRV008=0 PRV009=0 PRV010=0 PRV011=0 PRV012=0 baselined=9 stale=0; owner patterns: 4 loaded from local file
```
