# phase-gate.P5

Timestamp: 2026-12-04T21-55
Command: sh SCRATCH/issue-63-phasegate.sh p5gate (black --check ., ruff check --no-fix, pyright, poetry check --lock, npm run format:check, lint, typecheck, lint:arch); sh SCRATCH/issue-63-suite.sh p5-unit pytest tests/sidecar; sh SCRATCH/issue-63-suite.sh p5-jest jest <7 selected files>
EXIT_CODE: 0
Output Summary:
- Static: black exit 0 (233 files would be left unchanged), ruff exit 0 (All checks passed!), pyright exit 0 (0 errors), poetry check --lock exit 0, format:check exit 0, lint exit 0, typecheck exit 0, lint:arch exit 0 (no dependency violations, 57 modules).
- Union rule: the union of the [P5-T1] to [P5-T3] task selections. Python: tests/sidecar (every sidecar test imports quicken_helper.sidecar; the contract readers test_sidecar_contract.py and test_sidecar_save_transfers.py are inside it). Jest: tests/desktop/contracts/protocol-v1.contract.test.ts, tests/desktop/shared/protocol/v1-methods.test.ts, tests/desktop/shared/ipc/channels.test.ts, tests/desktop/renderer/merge/useSidecarTask.test.tsx, tests/desktop/renderer/merge/TransactionMatchView.errors.test.tsx, tests/desktop/renderer/convert/convertContract.test.ts, tests/desktop/main/json-rpc-client.test.ts (files importing v1-methods or channels, or reading the schema tree).
- Unit stage pytest through the launcher: exit 0, 330 passed, 0 failed, 0 queue-timeout retries.
- Unit stage jest through the launcher: exit 0, 75 passed, 0 failed, 0 queue-timeout retries.
- Integration stage 7 runs in CI (pending integration CI per epic fast mode).
