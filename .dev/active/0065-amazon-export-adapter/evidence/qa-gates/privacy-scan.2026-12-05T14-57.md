# Final QC - local privacy scan (P4-T5, restart pass)

Timestamp: 2026-12-05T14-55
Command: env -u VIRTUAL_ENV poetry run python -m scripts.privacy.check_private_data --mode range --base 31e0ea028d6401993e8132d82cf971756691e0bc --head HEAD ; env -u VIRTUAL_ENV poetry run python -m scripts.privacy.check_private_data --mode tree
EXIT_CODE: 0
Restart reason: loop restart after the self-review comment-only fix in three Python files.
Output Summary: Both local modes exit 0 with no finding. Owner patterns were not supplied: the CI secret `PRIVACY_DENY_PATTERNS` is not available locally and no `.privacy-deny-patterns` file exists, so only the generic rules ran. The `Privacy scan` CI job result is not available to this fast-mode child and stays pending until integration CI (AC15 pending integration CI).

## Range mode

Command: env -u VIRTUAL_ENV poetry run python -m scripts.privacy.check_private_data --mode range --base 31e0ea028d6401993e8132d82cf971756691e0bc --head HEAD
EXIT_CODE: 0
Output Summary: PRV001=0 through PRV012=0, baselined=0, stale=0; owner patterns: not supplied; generic rules only. The base is the merge base of `origin/epic/all-in-one-helper-integration` and `HEAD` (the integration tip, merged into this branch), so the range is this branch's own commits. Findings: 0.

## Tree mode

Command: env -u VIRTUAL_ENV poetry run python -m scripts.privacy.check_private_data --mode tree
EXIT_CODE: 0
Output Summary: PRV001=0 through PRV012=0, baselined=3 (accepted entries in `config/privacy-baseline.json` for `.claude/settings.json` and `.claude/skills/cleanup-merged-worktrees/SKILL.md`, none in a #65 file), stale=0; owner patterns: not supplied; generic rules only. Findings: 0.

## Fixture content

The #65 test fixtures are hand-built synthetic in-memory bytes (invented order ids of the form `111-0000000-0000001`, invented products, amounts, and dates); no file of #65 contains real order, address, or payment data.
