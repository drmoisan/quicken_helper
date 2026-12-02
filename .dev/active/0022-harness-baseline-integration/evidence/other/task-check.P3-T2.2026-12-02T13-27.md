# Task Check [P3-T2]

Timestamp: 2026-12-02T13-27
Command: grep -l -e 'What need or gap does this idea address?' -e 'Criterion 1' -e 'What should the feature do' -e 'List notable constraints' -e 'Unit coverage areas' .dev/potential/2026-12-02-*.md; grep -c for the three required headings in each filled entry
EXIT_CODE: 0
Output Summary:
- Filled entries (orchestrator-created through `new_potential_entry`): `2026-12-02-unit-test-policy-tmp-path-removal.md`, `2026-12-02-phase-12-cross-reference-registry.md`, `2026-12-02-phase-12-background-tasks-progress-hooks.md`, `2026-12-02-phase-12-configurable-pipelines.md`, `2026-12-02-missing-scripts-validators.md`, and, per the recorded orchestrator decision, `2026-12-02-import-time-logging-configuration.md`.
- None of the six retains a template prompt; the only match is `2026-12-02-coverage-threshold-increase.md`, which [P3-T3] fills.
- Each of the six has `## Problem / Why`, `## Proposed Behavior`, and `## Acceptance Criteria (early draft)` filled (3 headings each).
- The `tmp_path` entry names the six non-GUI test files and records that `tests/gui_viewers/test_merge_tab.py` is deferred because the owner has decided to replace the Tk interface and must end at 800 logical lines or fewer when next modified. The validators entry names `scripts/dev_tools/validate_orchestration_artifacts.py` and `scripts/powershell/PoshQC/PoshQC.psd1`.
- The import-time-logging entry names the six modules that call `logging.config.dictConfig(LOGGING)` at import (verified by search of `quicken_helper/`), the `logs/` failure, the proposed entry-point configuration, and acceptance criteria.
- The `Author:` metadata written by the tool (the git user name) was set to `repository owner` in each filled entry, per the standing constraint against user names in documents.
- Selection: no selected tests (Markdown only). Format, lint, and type steps not applicable.
