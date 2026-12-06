---
name: integration-sync-merge-pins
description: Pins that an integration-tip merge breaks without a conflict, and checks the hooks refuse during a sync remediation
metadata:
  type: project
---

When an epic child branch merges the integration tip, some count and position pins merge cleanly and are still wrong. Derive each from the merged tree before the sync check.

- `tests/grocery/test_grocery_migrations.py` pins the index of the grocery provider in `MIGRATION_PROVIDERS` (a slice and an index), not membership only. A provider added by the tip shifts it.
- `tests/desktop/renderer/app.test.tsx` pins `statusListeners.size`; each view host added to `App` adds listeners.
- `tests/sidecar/test_sidecar_main.py` pins a file count (`len(files)`, see [[sidecar-module-count-pin]]); both sides can change it from the same old value, so it merges cleanly to a wrong number.
- Schema count, method count (`expectedCount`), and channel allowlist pins sit inside conflict hunks, so they are resolved in the conflict task, before any later pin task of the plan.
- The renderer allowlist length is the method count minus the entries of `MAIN_ONLY_METHODS` in `desktop/shared/ipc/channels.ts` (five since #69), not minus the three `system.` methods.
- The schema-file pin of `test_contract_completeness` and `expectedCount` in `v1-methods.test.ts` merge cleanly when both sides add the same number of methods; count the files on the merged tree.
- A hand-built `QuickenHelperApi` object in a branch test fails `typecheck` after the tip adds interface members (`retailerSync`, `onRetailerSyncStatus`); take them from `FakeQuickenHelperApi`.
- A sync plan written without the remote ref can name a split module the tip already created (`v1-categorize.ts`); read the tip's `desktop/shared/protocol/` listing at preflight.

**Why:** in issue #70 cycle 2 the plan stated that the grocery migration test asserts membership only; the sync check failed once on the position pin and restarted.

**How to apply:** at preflight of a sync plan, grep the tests for `MIGRATION_PROVIDERS[`, `.size)`, and `len(files)` and compare with the plan's pin list. `node --check jest.config.cjs` is refused by the test-execution hook as a hidden suite launch; use the Prettier, ESLint, and launcher runs as the syntax evidence. Related: [[fan-in-merge-pitfalls]], [[storage-catalog-registration]].
