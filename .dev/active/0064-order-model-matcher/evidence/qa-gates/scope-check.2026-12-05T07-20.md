# Scope Check (Remediation Cycle 1)

Timestamp: 2026-12-05T07-20
Command: git status --porcelain; git diff --name-status HEAD (agent-isolated worktree form, no cd and no -C)
EXIT_CODE: 0
Output Summary: Both listings name only the allowed file set, FEATURE/evidence/, this plan, and the caller-directed agent-memory bookkeeping under .claude/agent-memory/atomic-executor/ (owner rule: agent memory is committed with the work). No file under desktop/, contracts/, or tests/desktop/.

## git diff --name-status HEAD

- M .claude/agent-memory/atomic-executor/MEMORY.md (agent-memory bookkeeping)
- M quicken_helper/sidecar/context.py (allowed)
- M quicken_helper/sidecar/handlers_settings.py (allowed)
- M tests/sidecar/orders_harness.py (allowed)
- M tests/sidecar/test_sidecar_context.py (allowed)
- M tests/sidecar/test_sidecar_contract.py (allowed, `Session.__init__` only)

## git status --porcelain (untracked entries in addition to the above)

- ?? .claude/agent-memory/atomic-executor/project_sidecar_contract_session_backend.md (agent-memory bookkeeping)
- ?? FEATURE/evidence/other/ (execution-stop, preflight-fixes, task-check P1-T1 to P1-T4)
- ?? FEATURE/evidence/qa-gates/ (final-qc-python-static, phase-gate.P1)
- ?? FEATURE/evidence/regression-testing/expected-fail.P1-T3
- ?? FEATURE/evidence/remediation-baseline/
- ?? FEATURE/remediation-plan.2026-12-05T06-20.md (this plan)
- ?? tests/sidecar/test_sidecar_settings_orders_refresh.py (allowed, new)
