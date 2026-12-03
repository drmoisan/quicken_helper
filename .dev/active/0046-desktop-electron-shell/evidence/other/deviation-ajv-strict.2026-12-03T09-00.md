# Deviation: Ajv strict-mode options in the contract test

Timestamp: 2026-12-03T09-00
Command: node SCRATCH/issue-46-ajv-probe.cjs '{"strict":true}'; node SCRATCH/issue-46-ajv-probe.cjs '{"strict":true,"allowUnionTypes":true,"strictTypes":false,"strictRequired":false}'
EXIT_CODE: 0
Output Summary: The merged v1 schemas (desktop-python-sidecar, PR #52) do not compile under Ajv `strict: true` alone: `envelope.schema.json` uses union types (`allowUnionTypes`), 15 method schemas place `properties` beside `allOf` without a sibling `type` (`strictTypes`), and `match.transactions.unpair.schema.json` and `task.finished.schema.json` name `required` properties inside `anyOf`/`not` subschemas (`strictRequired`). With `strict: true` plus `allowUnionTypes: true`, `strictTypes: false`, `strictRequired: false`, every schema compiles.

## Plan text

[P1-T3]: "one `Ajv2020` instance constructed with `strict: true`"; test `compiles every schema in strict mode`.

## Merged state

The schemas are valid draft 2020-12 and are validated by the sidecar's Python contract test (`tests/sidecar/test_sidecar_contract.py`). The three rejected options are Ajv-specific lint checks, not draft 2020-12 validity rules.

## Conformance

`tests/desktop/contracts/protocol-v1.contract.test.ts` constructs `new Ajv2020({ strict: true, allowUnionTypes: true, strictTypes: false, strictRequired: false })`. `strictSchema` (unknown keywords and formats throw), `strictNumbers`, and `strictTuples` stay on, so an unknown `format` keyword still throws, which is the property decision 9 depends on. The contracts are not edited, because they belong to the sidecar child and the plan's scope boundary excludes `contracts/`. The reason is stated in the `createAjv` doc comment.

## Example routing

Examples are routed to their schema by the same file-name rule as the Python contract test: `error.<code>` to `envelope.schema.json#/$defs/error_response`, `task.progress.notification` and `task.finished.<outcome>` to the notification schemas, and `<method>.<kind>` to `methods/<method>.schema.json#/$defs/<kind>`.
