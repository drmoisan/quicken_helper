---
name: record-lookup-lint-and-session-trailer
description: Indexing a Record by a union-typed key warns security/detect-object-injection (lint baseline is 0 findings); and this repo's commits omit the Claude-Session trailer
metadata:
  type: project
---

- `LABELS[code]` on a `Record<Union, string>` in `desktop/` raises `security/detect-object-injection` warnings, and the ESLint baseline is 0 findings with no `eslint-disable` anywhere in `desktop/`. Keep the exhaustive `Record` as the source, build `new Map(Object.entries(record))` at module level, and read with `.get(code) ?? code`; a function taking `string` lets a test cover the fallback. Read `TaskResult` fields by property access (`result.built`), not `result[name]`.
- A test that passes a malformed sidecar result needs no `as` cast (which `no-unsafe-type-assertion` rejects): type the reducer action's payload as `unknown` and narrow with a type guard.
- The owner rule (user memory, 2026-12-03) is to omit the `Claude-Session:` trailer from commits in this repository, which overrides the attribution reminder; Phase 0 to 3 commits of issue #68 carried it before this was noticed.

**Why:** issue #68 Phase 4 (2026-12-05) cost one lint restart on the label records; the trailer conflict was found at commit time.

**How to apply:** write renderer label lookups in the Map form from the start; check the trailer list against the owner rule before each commit. Related: [[project_renderer_lint_and_scoped_coverage]], [[project_ts_test_fs_reads_no_suppression]].
