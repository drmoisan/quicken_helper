# Dependabot Schema Check (issue #24, AC-17)

Timestamp: 2026-12-02T14-39
Command: uvx --from check-jsonschema==0.40.0 check-jsonschema --builtin-schema vendor.dependabot .github/dependabot.yml (from the repository root inside sh SCRATCH/issue-24-workflow-tools.sh)
EXIT_CODE: 0
Output Summary:
- `ok -- validation done`
- The bundled Dependabot schema accepts `multi-ecosystem-groups`, the group-level `target-branch`, and the four `updates` entries.

Plan task: [P1-T4]
