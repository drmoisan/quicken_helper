# Privacy Tree Scan ([P6-T4])

Timestamp: 2026-12-06T00-08
Command: sh SCRATCH/issue-69-stage.sh (one `git add --` of the plan's `### Staging` feature paths, then `git diff --cached --name-only`); then env -u VIRTUAL_ENV -u PRIVACY_DENY_PATTERNS poetry run python -m scripts.privacy.check_private_data --mode tree
EXIT_CODE: 0
Output Summary:
- Scan exit code 0. Summary line: `PRV001=0 PRV002=0 PRV003=0 PRV004=0 PRV005=0 PRV006=0 PRV007=0 PRV008=0 PRV009=0 PRV010=0 PRV011=0 PRV012=0 baselined=3 stale=0; owner patterns: not supplied; generic rules only`.
- No finding in any path, including every feature path. `stale=0`.
- Owner-pattern variable `PRIVACY_DENY_PATTERNS` unset for the run, and no `.privacy-deny-patterns` file exists in the worktree, so the generic rules only were applied (the owner patterns run in the CI `Privacy scan` job, `(pending integration CI)`).
- `config/privacy-baseline.json` is unchanged against BASE (`git diff --stat BASE -- config/privacy-baseline.json` printed nothing).
- Staging: `git add` exit code 0. `package.json` was not staged ([P6-T5] records no hidden-import need).

## stdout

```text
PRV001=0 PRV002=0 PRV003=0 PRV004=0 PRV005=0 PRV006=0 PRV007=0 PRV008=0 PRV009=0 PRV010=0 PRV011=0 PRV012=0 baselined=3 stale=0; owner patterns: not supplied; generic rules only
```

## stderr

```text
warning: owner patterns: not supplied; generic rules only
```

## Staged paths (`git diff --cached --name-only`; the rest of the feature is already committed and tracked)

- .dev/active/0069-target-walmart-sync-receipts/evidence/qa-gates/coverage-per-file.2026-12-06T00-06.md
- .dev/active/0069-target-walmart-sync-receipts/evidence/qa-gates/final-qc-jest.2026-12-05T23-59.md
- .dev/active/0069-target-walmart-sync-receipts/evidence/qa-gates/final-qc-jest.2026-12-06T00-05.md
- .dev/active/0069-target-walmart-sync-receipts/evidence/qa-gates/final-qc-pytest.2026-12-05T23-57.md
- .dev/active/0069-target-walmart-sync-receipts/evidence/qa-gates/final-qc-pytest.2026-12-06T00-05.md
- .dev/active/0069-target-walmart-sync-receipts/evidence/qa-gates/final-qc-python-static.2026-12-05T23-57.md
- .dev/active/0069-target-walmart-sync-receipts/evidence/qa-gates/final-qc-python-static.2026-12-06T00-05.md
- .dev/active/0069-target-walmart-sync-receipts/evidence/qa-gates/final-qc-typescript-static.2026-12-05T23-59.md
- .dev/active/0069-target-walmart-sync-receipts/evidence/qa-gates/final-qc-typescript-static.2026-12-06T00-05.md
- .dev/active/0069-target-walmart-sync-receipts/evidence/qa-gates/scope-check.2026-12-06T00-06.md
- .dev/active/0069-target-walmart-sync-receipts/plan.2026-12-03T12-09.md
- quicken_helper/orders/adapters/shape_errors.py
- quicken_helper/orders/adapters/strict_readers.py
- tests/orders/adapters/receipts/test_receipt_adapter.py
- tests/orders/adapters/receipts/test_receipt_reconcile.py
- tests/orders/adapters/test_shape_errors.py
