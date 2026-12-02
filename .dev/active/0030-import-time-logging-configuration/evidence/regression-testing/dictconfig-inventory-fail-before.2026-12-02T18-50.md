# dictConfig Inventory Before the Change ([P0-T3], AC1 fail-before)

Timestamp: 2026-12-02T18-50
Command: git grep -n dictConfig -- quicken_helper
EXIT_CODE: 0
ExpectedExitCode: 0
Output Summary:
- Six match lines, one per module of the research 1.2 table; none in quicken_helper/utilities/config_logging.py.

```text
quicken_helper/controllers/data_session.py:21:logging.config.dictConfig(LOGGING)
quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py:41:logging.config.dictConfig(LOGGING)
quicken_helper/gui_viewers/app.py:22:logging.config.dictConfig(LOGGING)
quicken_helper/gui_viewers/convert_tab.py:21:logging.config.dictConfig(LOGGING)
quicken_helper/gui_viewers/merge_tab.py:41:logging.config.dictConfig(LOGGING)
quicken_helper/gui_viewers/probe_tab.py:19:logging.config.dictConfig(LOGGING)
```
