# Relative Link Check (AC-20)

Timestamp: 2026-12-02T13-30
Task: [P3-T7]
Command: env -u VIRTUAL_ENV poetry run python SCRATCH/issue-22-check-links.py <repository root>
EXIT_CODE: 0
Output Summary:
- Scope: Markdown files under `docs/` (excluding `docs/archive/`), under `.github/`, and at the repository root. Inline and reference-style links are read; code fences and inline code spans are ignored; links with a scheme and pure anchors are skipped.
- Files checked: `AGENTS.md` (0 links), `CLAUDE.md` (0 links), `docs/developer-tooling.md` (4 links), `docs/README.md` (8 links). No Markdown file remains under `.github/` after [P3-T1] (only workflow YAML files).
- `docs/developer-tooling.md`: `../CLAUDE.md` OK, `../.claude/rules/general-unit-test.md` OK, `../.claude/rules/python.md` OK, `../CLAUDE.md` OK.
- `docs/README.md`: `developer-tooling.md` OK, `../CLAUDE.md` OK, `../.claude/rules/general-code-change.md` OK, `../.claude/rules/general-unit-test.md` OK, `https://python-poetry.org/` skipped (external), `../CLAUDE.md` OK, `../.claude/rules/general-unit-test.md` OK, `../.claude/rules/python.md` OK.
- Result: `CHECKED 11 relative targets; UNRESOLVED 0`.
