---
name: renderer-lint-and-scoped-coverage
description: Renderer ESLint rules that reject common React test and effect patterns, and why a scoped Jest coverage run exits 1
metadata:
  type: project
---

Three recurring failures when adding a renderer view under `desktop/renderer/`:

- `react-hooks/set-state-in-effect` rejects an effect that calls a `useCallback` loader which sets state. Put the loader in a module-level async function that receives the setters (as `SettingsView.tsx` does with `loadAll`) and call it from the effect.
- `@typescript-eslint/unbound-method` rejects `expect(api.method)` when the port interface declares method signatures. Declare port members as `readonly name: () => ...` properties.
- A Jest coverage run scoped to one directory exits 1 although every test passes, because the explicit per-file threshold entries of `jest.config.cjs` have no data. Use the scoped run only to read the figures; the task check runs the selection without `--coverage`.

**Why:** each cost one task-check restart in issue #66 Phase 5; plans forbid suppressions, so the code shape must change.

**How to apply:** write new renderer components and ports in these shapes from the start. Related: [[project_jest_full_coverage_compare]], [[project_ts_test_fs_reads_no_suppression]].
