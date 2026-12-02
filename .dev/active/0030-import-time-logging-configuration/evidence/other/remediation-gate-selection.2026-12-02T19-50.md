# Remediation Gate Selection ([P5-T1], remediation cycle 1)

Timestamp: 2026-12-02T19-50
Command: none (derivation record for the unit stage of the remediation gate)
EXIT_CODE: 0
Output Summary:
- Union of the cycle's task selections: S1 `tests/controllers/test_data_session.py`, S2 `tests/utilities/test_config_logging.py`, S3 and S4 the two `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_*.py` files, S5 to S7 `tests/gui_viewers/test_merge_tab_actions.py` and `tests/gui_viewers/test_merge_tab_previews.py`, S8 `tests/gui_viewers/test_probe_tab.py`.
- Selection used: the full pytest suite, per the plan's `### Remediation Gate Selection`.
- Derivation: the required outcome is the per-file coverage of `data_session.py`, `qif_file_parser_emitter.py`, `merge_tab.py`, and `probe_tab.py`, which existing tests (for example `tests/gui_viewers/test_merge_tab.py`) also exercise, plus the repository totals measured against `CLAUDE.md` `## Coverage Thresholds`. A run of the union alone measures neither figure, because it omits the other tests that cover these files and every other production file in the totals denominator.
- Integration and golden lanes stay excluded by the launcher.
