# Task Check [P3-T1]

Timestamp: 2026-12-02T13-26
Command: git mv (ten documents into docs/archive/); git status --porcelain; git status --porcelain -- <six existing docs/archive files>
EXIT_CODE: 0
Output Summary:
- `git status --porcelain` lists ten staged renames: `docs/agent-f-work.agent.md`, `docs/agent-g-work.agent.md`, `docs/agent-h-work.agent.md`, `docs/agent-i-work.agent.md` (each to `docs/archive/<name>.agent.archive.md`), `docs/unit-test-policy.md` to `unit-test-policy.archive.md`, `docs/code-change.instructions.md` to `code-change.instructions.docs.archive.md`, `.github/code-change.instructions.md` to `code-change.instructions.github.archive.md`, `.github/copilot-instructions.md` to `copilot-instructions.archive.md`, `docs/code-review.md` to `code-review.archive.md`, `AGENT_C_SUMMARY.md` to `agent-c-summary.archive.md`.
- The two `code-change.instructions.md` sources are byte-identical (same blob id), so git's rename display pairs them in either order; both archive names hold that content.
- No target collided with an existing `docs/archive/` file; the six existing archive files show no status (unchanged).
- Selection: no selected tests (Markdown only; no test reads these files). Format, lint, and type steps not applicable.
