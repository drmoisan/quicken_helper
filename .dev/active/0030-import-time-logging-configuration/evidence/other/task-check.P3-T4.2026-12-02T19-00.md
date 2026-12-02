# Task Check [P3-T4]

Timestamp: 2026-12-02T19-00
Command: git grep -n "mkdir -p logs" -- docs/README.md; git grep -n QUICKEN_HELPER_LOG_DIR -- docs/README.md; git grep -n configure_logging -- docs/README.md
EXIT_CODE: 0
Output Summary:
- Changed file: docs/README.md. Installation step 3 (mkdir -p logs) removed under ## Installation; ### Launch the GUI states the default repository-root logs/app.log location and the QUICKEN_HELPER_LOG_DIR override; ### Use as a Library states that importing configures no logging, that WARNING and above reach stderr through the last-resort handler, and that callers call configure_logging() for the file log.
- First search exits 1 (no match), as required; the QUICKEN_HELPER_LOG_DIR and configure_logging searches exit 0.
- Selection: no test reads docs/README.md; no tests selected.
