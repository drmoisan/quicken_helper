# Import Side-Effect Test, Fail-Before Run ([P2-T1], AC2 fail-before)

Timestamp: 2026-12-02T18-55
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/test_import_side_effects.py
EXIT_CODE: 1
ExpectedExitCode: 1
Output Summary:
- 1 failed in 2.39s: tests/test_import_side_effects.py::test_importing_every_module_configures_no_logging (the only test in the file).
- Failure message: "modules configured logging at import: quicken_helper.controllers.data_session, quicken_helper.data_model.qif_parsers_emitters.qif_file_parser_emitter, quicken_helper.gui_viewers.app, quicken_helper.gui_viewers.convert_tab, quicken_helper.gui_viewers.merge_tab, quicken_helper.gui_viewers.probe_tab" — exactly the six modules of the research 1.2 table.
- Every recorded call is dictConfig (11 calls; repeated names come from nested first-time imports executed by importing modules, each attributed to the module whose code made the call through the caller frame's __name__).
- No AssertionError from the logging.FileHandler patch and no other exception: every enumerated module body executed.
- Tree state: unmodified production modules apart from the Phase 1 additions to quicken_helper/utilities (no import-time configuration was removed yet).
