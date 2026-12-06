# Privacy scan (P5-T5)

Timestamp: 2026-12-05T23-08
Command: env -u VIRTUAL_ENV poetry run python -m scripts.privacy.check_private_data --mode tree
EXIT_CODE: 0
Output Summary: Tree-mode scan over every tracked blob of the index after `git add` of every new and modified file of this child (plan check-offs, the `ReviewView.tsx` region fix, the new App test, and the Phase 5 evidence). Result line: `PRV001=0` to `PRV012=0`, `baselined=3`, `stale=0`. Owner patterns: not supplied locally (`.privacy-deny-patterns` absent; the CI job reads them from the repository secret), so generic rules only; the `Privacy scan` CI job runs with owner patterns on the integration pull request into `main` (fast mode, pending integration CI).

## Manual read

- Added lines of the merge-base diff (`31e0ea028d6401993e8132d82cf971756691e0bc` to the staged index) searched for host paths, user-profile paths, scratchpad paths, worktree paths, and mail addresses: one match, the generic token `%APPDATA%` in the plan's Pre-Mortem prose; no host path.
- Text values in the added contract examples, test fixtures, and renderer tests: payees `Example Store` and `Example Market`; item descriptions `Example Widget`, `Example Gadget`, and `x`; retailers `example`, `example-retailer`, and an empty string; categories `Groceries` and `Garden`. Amounts are synthetic values such as `-42.10`. No real name, payee, or amount appears.
- Evidence files record the token `SCRATCH` for helper scripts and no host path.

## Confirmation run

The scan was re-run with the same command after this file and the coverage comparison were staged: exit 0, `PRV001=0` to `PRV012=0`, `baselined=3`, `stale=0`.
