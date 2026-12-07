# Privacy scan, staged mode (P2-T3)

Timestamp: 2026-12-07T13-17
Command: `env -u VIRTUAL_ENV poetry run python -m scripts.privacy.check_private_data --mode staged` (run with the change set staged)
EXIT_CODE: 0
Output Summary: no finding: PRV001 to PRV012 all 0, baselined=0, stale=0. The scanner reported "owner patterns: not supplied; generic rules only" in this run, so the owner-pattern rules are evaluated only by the CI `Privacy scan` job, which holds the repository secret. The executor did not open the owner patterns file. Final re-run at 2026-12-07T13-18 over the 25 staged paths: EXIT_CODE 0, PRV001 to PRV012 all 0.
