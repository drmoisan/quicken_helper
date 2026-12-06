# Privacy Tree Scan (remediation cycle 2, merged tree) [P2-T8]

Timestamp: 2026-12-06T02-01
Command: env -u PRIVACY_DENY_PATTERNS env -u VIRTUAL_ENV poetry run python -m scripts.privacy.check_private_data --mode tree
EXIT_CODE: 0
Output Summary:
- stdout: `PRV001=0 PRV002=0 PRV003=0 PRV004=0 PRV005=0 PRV006=0 PRV007=0 PRV008=0 PRV009=0 PRV010=0 PRV011=0 PRV012=0 baselined=3 stale=0; owner patterns: not supplied; generic rules only`
- stderr: `warning: owner patterns: not supplied; generic rules only`
- Summary line reports `stale=0`; no finding in the files of #65, #68, or #69.
- `config/privacy-baseline.json`: absent from `git diff --cached --name-only MERGE_HEAD` (0 matches); no `git status --porcelain` entry.
- Owner patterns are a CI secret and are not supplied locally; the CI `Privacy scan` job applies them on the epic integration pull request (pending integration CI).
