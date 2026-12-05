# Privacy Scan, Range and Tree Modes (S-40 range leg)

Timestamp: 2026-12-05T06-03
Command: env -u VIRTUAL_ENV poetry run python -m scripts.privacy.check_private_data --mode range --base e2066673b79942f9dc1fb5b0d5baf8a7da14205e --head ff53c57
EXIT_CODE: 0
Output Summary: PRV001=0 PRV002=0 PRV003=0 PRV004=0 PRV005=0 PRV006=0 PRV007=0 PRV008=0 PRV009=0 PRV010=0 PRV011=0 PRV012=0 baselined=0 stale=0; owner patterns: not supplied; generic rules only. The range covers the branch commits 20d366c, 4effd53, and ff53c57 from the integration tip, including commit messages and identities.

Second command: env -u VIRTUAL_ENV poetry run python -m scripts.privacy.check_private_data --mode tree
Second EXIT_CODE: 0
Second Output Summary: PRV001-PRV012 all 0; baselined=3 (existing entries of config/privacy-baseline.json); stale=0.

Note: owner patterns were not supplied in the local environment, so only the generic rules ran. The integration `Privacy scan` job applies the repository secret `PRIVACY_DENY_PATTERNS`.
