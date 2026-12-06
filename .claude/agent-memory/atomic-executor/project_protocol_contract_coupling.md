---
name: protocol-contract-coupling
description: Sidecar method schemas and TS METHOD_NAMES must change in one task; Jest selection coverage runs exit non-zero by design (issue 67 preflight)
metadata:
  type: project
---

Found at the issue 67 preflight (epic 62 child 2, 2026-12-03):

- `tests/desktop/contracts/protocol-v1.contract.test.ts` "method map keys equal the method schema files" compares `METHOD_NAMES` with `contracts/sidecar-protocol/v1/methods/`, and `methodFixtures` is typed over every `MethodName`. A plan that adds method schema files in one task and the `v1-methods.ts` entries in a later task fails the first task's check, because contract paths select this test. Returned as a substantive ordering defect.
- `jest.config.cjs` has the glob threshold key `./desktop/**/*.{ts,tsx}` over `collectCoverageFrom`, so any selection Jest run with `--coverage` exits non-zero for unselected files; per-file figures must be read from `coverage-summary.json`, whose keys are absolute paths.
- Renderer views mounted in `app.tsx` must not render role `status` or `tab`: unchanged app tests use `getByRole("status")` and `getByRole("tab", ...)`.
- Issue 70 preflight: a spec rule that money fields `$ref` `common.schema.json#/$defs/decimal` is not guarded by `test_every_example_validates` or `test_dispatcher_messages_validate` (a plain `"type": "string"` passes both with fixed-point fakes); the design check needs a test that reads the new schema's `$ref`. Likewise check each param of each new method (for example `date_from`/`date_to` of a report method) has a forwarding or filtering test.

**Why:** each passed the MCP validator and surfaced only by reading tests against the plan.
**How to apply:** at preflight of any plan that adds sidecar methods or renderer views, check these three couplings. See [[jest-full-coverage-compare]].
