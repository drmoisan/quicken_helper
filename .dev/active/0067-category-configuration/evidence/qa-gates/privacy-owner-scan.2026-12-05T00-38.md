# Privacy scan - owner patterns

Timestamp: 2026-12-05T00-37
Command: test -f .privacy-deny-patterns (worktree root)
EXIT_CODE: 0
Head: fccf23206aa709406c13d5e25e3cf5716830739e
Output Summary:
- `test -f .privacy-deny-patterns` printed absent; the owner-pattern scan was not run locally.
- Status: pending owner run. The owner patterns are applied by the `Privacy scan` CI job through the repository secret on the integration pull request into main (pending integration CI).
