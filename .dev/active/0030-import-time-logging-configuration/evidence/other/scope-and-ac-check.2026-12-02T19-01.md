# Scope and Acceptance Check ([P4-T3])

Timestamp: 2026-12-02T19-01
Command: sh SCRATCH/issue-30-scope-check.sh (git grep -n dictConfig -- quicken_helper; git diff --name-only BASE; git status --porcelain; git diff BASE -- pyproject.toml; git diff BASE -U0 -- quicken_helper tests filtered for added "# noqa" or "# type: ignore"; wc -l of every changed Python file; merge_tab.py line count at BASE)
EXIT_CODE: 0
Output Summary:
- BASE = git merge-base origin/main HEAD = a3bd910.
- AC1: the dictConfig search prints exactly one line, `quicken_helper/utilities/config_logging.py:145:    apply_config: Callable[[dict[str, Any]], None] = logging.config.dictConfig,` (the apply_config default). Fail-before had six lines (evidence/regression-testing/dictconfig-inventory-fail-before.2026-12-02T18-50.md).
- Changed set outside FEATURE and .claude/agent-memory/ (union of the name-only diff and porcelain status): quicken_helper/utilities/config_logging.py, quicken_helper/utilities/__init__.py, quicken_helper/gui_viewers/app.py, quicken_helper/controllers/data_session.py, quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py, quicken_helper/gui_viewers/convert_tab.py, quicken_helper/gui_viewers/merge_tab.py, quicken_helper/gui_viewers/probe_tab.py, tests/utilities/test_config_logging.py (new), tests/test_import_side_effects.py (new), tests/gui_viewers/test_app.py, .github/workflows/ci.yml, CLAUDE.md, docs/developer-tooling.md, docs/README.md.
- Observation: the name-only diff also lists `.dev/potential/promoted/2026-12-02-import-time-logging-configuration.md` (rename R092 from `.dev/potential/`), committed in the planning commit 3ca9115 before execution as the feature-promotion lifecycle record. It is planning bookkeeping, not product scope, and was not changed by this execution.
- tests/gui_viewers/test_merge_tab.py and tests/gui_viewers/test_convert_tab.py are not listed. quicken_helper/legacy/qdx_probe.py, .gitignore, and .pre-commit-config.yaml are not listed (D2 and the spec Data & State note).
- pyproject.toml diff against BASE is empty (no coverage omit or exclude added).
- Suppression filter prints nothing (grep exit 1).
- Logical line counts: config_logging.py 185, utilities/__init__.py 23, app.py 172, data_session.py 96, qif_file_parser_emitter.py 584, convert_tab.py 445, merge_tab.py 993 (BASE 996; smaller), probe_tab.py 204, tests/utilities/test_config_logging.py 285, tests/test_import_side_effects.py 100, tests/gui_viewers/test_app.py 293. Every count other than merge_tab.py is at most 800.
