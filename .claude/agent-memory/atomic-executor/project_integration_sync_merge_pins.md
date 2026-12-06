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

**Why:** in issue #70 cycle 2 the plan stated that the grocery migration test asserts membership only; the sync check failed once on the position pin and restarted.

**How to apply:** at preflight of a sync plan, grep the tests for `MIGRATION_PROVIDERS[`, `.size)`, and `len(files)` and compare with the plan's pin list. `node --check jest.config.cjs` is refused by the test-execution hook as a hidden suite launch; use the Prettier, ESLint, and launcher runs as the syntax evidence. Related: [[fan-in-merge-pitfalls]], [[storage-catalog-registration]].
