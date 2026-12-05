# Task Check P2-T2

Timestamp: 2026-12-05T15-04
Task: [P2-T2] `probe.run` contract on the Python and TypeScript sides

## Changed files

Python side:

- `quicken_helper/sidecar/dispatcher.py` (edited: `PROBE_HANDLERS` registered in `Dispatcher.__init__`; `probe.run` named in the served-methods sentence of the module docstring)
- `contracts/sidecar-protocol/v1/methods/probe.run.schema.json` (new)
- `contracts/sidecar-protocol/v1/examples/probe.run.request.json`, `probe.run.response.json`, `probe.run.finished.json` (new)
- `contracts/sidecar-protocol/v1/examples/system.handshake.response.json` (edited: `probe.run` added)
- `tests/sidecar/sidecar_harness.py` (edited: `probe.run` in `D3_METHODS`; new tuple `ADDED_METHODS`)
- `tests/sidecar/test_sidecar_contract.py` (edited: `LONG_RUNNING`, schema file count 42 to 43, fake `run_probe` in `Session`, `probe.run` in `drive_all_methods`, new `test_added_methods_are_in_handshake`)
- `tests/sidecar/test_sidecar_probe_parity.py` (new)

TypeScript side (D-R12 split):

- `desktop/shared/protocol/v1-grocery.ts` (new, type-only: `ProbeRunParams`, `ProbeRunFinishedResult`)
- `desktop/shared/protocol/v1-methods.ts` (edited: type import, `probe.run` `MethodMap` entry, `methodNameRecord` key; 754 logical lines, 750 at `BASE`)
- `tests/desktop/shared/protocol/v1-methods.test.ts` (`expectedCount` 37 to 38)
- `tests/desktop/shared/ipc/channels.test.ts` (length 34 to 35)
- `tests/desktop/contracts/protocol-v1.contract.test.ts` (`probe.run` fixture, constant `ADDED_METHODS`, new test `added methods are a subset of METHOD_NAMES`)

## Selection and rule

Rule: the mirrored tests of each changed production file, every test file that imports a changed module, and the contract tests that read the changed contract paths.

- pytest: `tests/sidecar/` (the dispatcher and the harness are imported across the folder; `test_sidecar_contract.py` reads the contract tree), plus `tests/legacy/test_qdx_probe.py` and `tests/legacy/test_qdx_probe_cli.py` (named by the task acceptance).
- Jest: `tests/desktop/shared` and `tests/desktop/contracts` (the mirrored tests of `v1-methods.ts`, the allowlist test, and the contract tests that read the schema files).

## Commands

Command: `env -u VIRTUAL_ENV poetry run black <4 changed Python files>`
EXIT_CODE: 0 (4 files left unchanged)

Command: `env -u VIRTUAL_ENV poetry run ruff check --no-fix <4 changed Python files>`
EXIT_CODE: 0 (All checks passed)

Command: `env -u VIRTUAL_ENV poetry run pyright <4 changed Python files>`
EXIT_CODE: 0 (0 errors, 0 warnings)

Command: `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/sidecar tests/legacy/test_qdx_probe.py tests/legacy/test_qdx_probe_cli.py -q`
EXIT_CODE: 0
Output Summary: 621 passed, 0 failed. Includes `test_every_example_validates`, `test_contract_completeness`, `test_dispatcher_messages_validate`, `test_added_methods_are_in_handshake`, `test_each_d4_error_response_validates`, `test_handshake_lists_sorted_d3_methods`, the two parity tests, and the unmodified `tests/legacy/` probe tests.

Command: `npx prettier --check <5 changed TypeScript files and 5 contract JSON files>`
EXIT_CODE: 1
Output Summary: the five TypeScript files pass. Prettier reports style differences for `probe.run.schema.json` and `probe.run.finished.json` only. Both follow the multi-line array layout of the existing contract JSON files (for example `convert.run.schema.json`), which the repository does not format with Prettier; the repository-wide `npm run format:check` of the phase gate is the governing check for these paths.

Command: `npx eslint <5 changed TypeScript files>`
EXIT_CODE: 0

Command: `npm run typecheck`
EXIT_CODE: 0 (0 errors)

Command: `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest tests/desktop/shared tests/desktop/contracts`
EXIT_CODE: 0
Output Summary: 7 suites passed, 30 tests passed, 0 failed. Includes `METHOD_NAMES lists every v1 method`, `isAllowedMethod accepts every allowlisted method`, `validates a typed fixture per method`, `method map keys equal the method schema files`, `renderer allowlist equals method map keys minus system methods`, `validates every example message`, and `added methods are a subset of METHOD_NAMES`.

## Acceptance

- The parity test patches `quicken_helper.legacy.qdx_probe.read_bytes`, omits `out_path`, and asserts the finished `report_text` equals the `run_probe` return value; the negative control serves a modified report and the comparison reports the difference.
- `git status` shows no change to `tests/legacy/` or `quicken_helper/legacy/qdx_probe.py`.
