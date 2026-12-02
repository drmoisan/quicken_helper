# Task Check [P1-T2]

Timestamp: 2026-12-02T13-21
Command: head -n 1 CLAUDE.md; git diff --exit-code BASE -- AGENTS.md; grep -n -iE 'coverage' CLAUDE.md
EXIT_CODE: 0
Output Summary:
- Changed files: `CLAUDE.md` (new).
- Selection: no selected tests. Rule: no production file changed, and no test under `tests/` reads `CLAUDE.md`.
- Format, lint, and type steps: not applicable (Markdown only).
- First line is exactly `@AGENTS.md`. The first coverage mention is the `## Coverage Thresholds` heading; no comparator-form coverage statement precedes it, and no combined line-and-branch statement exists.
- Threshold lines: `- Line coverage >= 64%` and `- Branch coverage >= 44%`, each followed by the interim label and the baseline artifact path.
- Sections present: `## Coverage Thresholds`, `## Compliance Reading Order`, `## Architecture`, `## Toolchain` (includes the launcher command, both report paths, and the `logs/` precondition of the recorded deviation), `## Trunk and CI`, `## Repository Hygiene`.
- `AGENTS.md`: `git diff --exit-code BASE -- AGENTS.md` exit 0 (unchanged).
