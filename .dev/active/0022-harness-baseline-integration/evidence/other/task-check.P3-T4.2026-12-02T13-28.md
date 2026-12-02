# Task Check [P3-T4]

Timestamp: 2026-12-02T13-28
Command: git mv docs/UNIT_TEST_POLICY_VIOLATIONS.md docs/archive/unit-test-policy-violations.archive.md; git mv docs/code-remediation-phase-5-12.md docs/archive/code-remediation-phase-5-12.archive.md; git status --porcelain; ls of the twelve original paths; ls docs/archive/
EXIT_CODE: 0
Output Summary:
- `git status --porcelain` lists both renames (run after [P3-T2], so the potential entries exist first).
- AC-18: all twelve original paths are absent (12 of 12 `No such file`), and `docs/archive/` holds the twelve archive names: `agent-f-work.agent.archive.md`, `agent-g-work.agent.archive.md`, `agent-h-work.agent.archive.md`, `agent-i-work.agent.archive.md`, `unit-test-policy-violations.archive.md`, `unit-test-policy.archive.md`, `code-change.instructions.docs.archive.md`, `code-change.instructions.github.archive.md`, `copilot-instructions.archive.md`, `code-review.archive.md`, `code-remediation-phase-5-12.archive.md`, `agent-c-summary.archive.md`; the six earlier archive files are present and unchanged.
- Selection: no selected tests (Markdown only). Format, lint, and type steps not applicable.
