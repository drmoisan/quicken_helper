# Task Check P4-T2

Timestamp: 2026-12-05T23-08
Task: [P4-T2] the five grocery method contracts on the Python and TypeScript sides

## Changed files

- `quicken_helper/sidecar/dispatcher.py` (edited): `GROCERY_HANDLERS` registered in `Dispatcher.__init__`; the served-methods sentence of the module docstring names the `grocery.*` methods.
- `contracts/sidecar-protocol/v1/methods/` (new): `grocery.analysis.run.schema.json`, `grocery.report.get.schema.json`, `grocery.lists.get.schema.json`, `grocery.lists.correct.schema.json`, `grocery.overrides.status.schema.json`.
- `contracts/sidecar-protocol/v1/examples/` (new): a request and a response example per grocery method and `grocery.analysis.run.finished.json` (11 files); `system.handshake.response.json` (edited) lists the five names.
- `tests/sidecar/sidecar_harness.py` (edited): `D3_METHODS` gains the five names; `ADDED_METHODS` holds all six methods.
- `tests/sidecar/test_sidecar_contract.py` (edited): `LONG_RUNNING`, the schema file count, the `Session` fake `grocery_service`, `drive_all_methods`, `test_added_methods_are_in_handshake`, and the new `test_grocery_money_fields_reference_decimal`.
- `tests/sidecar/test_sidecar_handlers_grocery.py` (edited): new `test_grocery_sync_method_is_busy_while_task_runs`.
- `desktop/shared/protocol/v1-grocery.ts` (edited): the param, result, and finished-result types of the five methods, amounts typed `string`.
- `desktop/shared/protocol/v1-methods.ts` (edited): seven imported type names, five `MethodMap` entries, five `methodNameRecord` keys.
- `tests/desktop/shared/protocol/v1-methods.test.ts`, `tests/desktop/shared/ipc/channels.test.ts`, `tests/desktop/contracts/protocol-v1.contract.test.ts` (edited); `tests/desktop/contracts/grocery-fixtures.ts` (new).

## Counts and their derivation

- Schema files: 48 (43 after P2-T2 plus five). Sidecar modules: 20 (set in P4-T1).
- `expectedCount` of `METHOD_NAMES lists every v1 method`: 43 (38 plus five). Allowlist length of `isAllowedMethod accepts every allowlisted method`: 40 (35 plus five).
- `ADDED_METHODS`: six names on both sides.
- `desktop/shared/protocol/v1-methods.ts`: 784 logical lines (758 before this task; hard limit 800; advisory tier). The 26 added lines are seven import names, fourteen `MethodMap` lines (Prettier wraps three entries over four lines), and five record keys.

## Selection and rule

Rule: the mirrored tests of each changed production file, every test file that imports a changed module, and the contract tests that read the changed contract paths.

- pytest: `tests/sidecar/`.
- Jest: `tests/desktop/shared`, `tests/desktop/contracts`, `tests/desktop/main`, `tests/desktop/preload` (the files that import `v1-methods.ts` or `channels.ts`), which include the three named files.

## Commands

Command: `env -u VIRTUAL_ENV poetry run black quicken_helper/sidecar tests/sidecar`
EXIT_CODE: 0
Output Summary: 55 files left unchanged.

Command: `env -u VIRTUAL_ENV poetry run ruff check --no-fix quicken_helper/sidecar tests/sidecar`
EXIT_CODE: 0 (All checks passed)

Command: `env -u VIRTUAL_ENV poetry run pyright quicken_helper/sidecar tests/sidecar`
EXIT_CODE: 0 (0 errors, 0 warnings)

Command: `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/sidecar -q -p no:cacheprovider`
EXIT_CODE: 0
Output Summary: 682 passed, 0 failed.

Command: `npm run format:check`
EXIT_CODE: 0 (All matched files use Prettier code style)

Command: `npm run lint`
EXIT_CODE: 0 (0 findings)

Command: `npm run typecheck`
EXIT_CODE: 0 (0 errors)

Command: `npm run lint:arch`
EXIT_CODE: 0 (no dependency violations found)

Command: `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest tests/desktop/shared/protocol/v1-methods.test.ts tests/desktop/shared/ipc/channels.test.ts tests/desktop/contracts/protocol-v1.contract.test.ts`
EXIT_CODE: 0
Output Summary: 3 suites, 16 tests passed.

Command: `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest tests/desktop/shared tests/desktop/contracts tests/desktop/main tests/desktop/preload`
EXIT_CODE: 0
Output Summary: 27 suites, 190 tests passed.

Command: `git diff --name-status BASE -- contracts/sidecar-protocol/v1/methods contracts/sidecar-protocol/v1/common.schema.json contracts/sidecar-protocol/v1/envelope.schema.json contracts/sidecar-protocol/v1/notifications quicken_helper/sidecar/__init__.py`
EXIT_CODE: 0
Output Summary: `M common.schema.json` (the P3-T5 grocery settings keys) and `A methods/probe.run.schema.json`; no method schema that exists at `BASE` differs. The five grocery schemas are new files.

## Acceptance

- `test_every_example_validates`, `test_contract_completeness`, `test_dispatcher_messages_validate`, and `test_handshake_lists_sorted_d3_methods` pass.
- `test_grocery_sync_method_is_busy_while_task_runs` passes: with the analysis task held pending by `QueuedExecutor`, the four synchronous grocery methods each answer -32007 `busy`, and the fake service records no call.
- `test_added_methods_are_in_handshake` passes with six names.
- `test_grocery_money_fields_reference_decimal` passes and finds the eight report money properties.
- `PROTOCOL_VERSION` is `1.0` on both sides.
- `method map keys equal the method schema files`, `added methods are a subset of METHOD_NAMES`, `renderer allowlist equals method map keys minus system methods`, and `validates a typed fixture per method` pass; `npm run typecheck` reports 0 errors.

## Notes

- Deviation in `test_grocery_money_fields_reference_decimal`: the task text says that in every one of the five schemas any property named `subtotal`, `necessary`, `premium`, or `discretionary` is the decimal `$ref`. FR-27 names the two entry lists of the `grocery.lists.get` result `necessary` and `discretionary`, and those are arrays of entries, not amounts. The test therefore applies the rule to the other four schemas and asserts that the two `grocery.lists.get` members are arrays. The eight report properties are asserted exactly as the task states.
- The grocery method fixtures of the TypeScript contract test are in `tests/desktop/contracts/grocery-fixtures.ts`, following `categorize-fixtures.ts`, and are spread into `methodFixtures`; `protocol-v1.contract.test.ts` has 686 lines.
- `tests/sidecar/test_sidecar_contract.py` has 571 lines and `tests/sidecar/test_sidecar_handlers_grocery.py` 593, both in the 500-line guidance tier, because the task names its tests in those files.
- The schema and example files were written by a helper under `SCRATCH` (`issue-70-write-grocery-contracts.py`), which is not committed.
