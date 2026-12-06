# Remediation baseline: TypeScript static (cycle 1)

Timestamp: 2026-12-06T00-17
Command: npm run format:check; npm run lint; npm run typecheck; npm run lint:arch
EXIT_CODE: 0
Output Summary: all four steps exit 0 on the unmodified tree, 0 findings each.

- format:check: EXIT_CODE 0, findings 0
- lint: EXIT_CODE 0, findings 0
- typecheck: EXIT_CODE 0, findings 0
- lint:arch: EXIT_CODE 0, findings 0

Cited Phase 0 baseline Jest artifact (not re-run): `evidence/baseline/jest-baseline.2026-12-05T09-34.md`. 720 tests passed, 0 failed; repo-wide lines/statements/functions/branches 100%. The artifact records no per-file row; every `desktop/` file is therefore at 100%, including `desktop/renderer/orders/OrdersView.tsx` (100% line and branch).
