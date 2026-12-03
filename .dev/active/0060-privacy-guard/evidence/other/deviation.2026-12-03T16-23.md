# deviation

Timestamp: 2026-12-03T16-23
Command: none (record of orchestrator decisions applied during execution)
EXIT_CODE: 0
Output Summary: Two orchestrator decisions applied to unblock [P2-T3], [P8-T3], and [P8-T5]: Decision 1 splits scripts/privacy/rules.py into rules.py and scan.py with no behavior change; Decision 2 amends spec B5 so the baseline may hold PRV011 entries for push-down manifest paths only. A third change, required for Decision 2 and for the CI range step, limits stale-entry reporting to tree mode. No sensitive value appears in this record.

## Decision 1 - module size

- Plan and spec said: [P2-T3] adds PRV011, PRV012, and the scan functions to scripts/privacy/rules.py, with rules.py below 500 logical lines; [P8-T3] requires the four modules below 500; the spec named four modules.
- Observed: rules.py reached 713 logical lines (twelve rules, scan functions, mandatory docstrings); [P2-T3] and [P8-T3] were left unchecked.
- Change: a fifth module scripts/privacy/scan.py now holds the PRV011 and PRV012 constants, rule_prv011, rule_prv012, is_binary, scan_line, scan_path, split_lines, scan_blob, and scan_message. rules.py keeps Finding, line_sha256, the checksum helpers, PRV001 to PRV010, and every allow-list, including the PRV011 public-token allow-list (so the public handle stays in the rules.py allow-list only); the shared helper is now the public content_finding. check_private_data.py imports the scan functions from scan.py. The tests of the moved functions moved, with names and assertions unchanged, to tests/scripts/privacy/test_privacy_scan.py (mirrors scan.py, unique basename); test_privacy_cli.py calls scan.scan_line.
- Result: rules.py 497 lines, scan.py 251, check_private_data.py 428, sources.py 292, baseline.py 219; every module 100% line coverage except check_private_data.py (one line: the `__main__` guard). The plan file lists, Staging, production-file count (six), and the [P2-T3] and [P8-T3] coverage and file-size checks now name scan.py; the spec API, scope, and test lists name it.
- Why: orchestrator decision; the 500-line guidance target of the plan is met without behavior change.

## Decision 2 - owner-pattern scan

- Plan and spec said: spec B3, B5, and D9 refused any PRV011 or PRV012 baseline entry (exit 2); [P8-T5] required the owner scan to exit 0 with PRV011=0, relying on the whole-token handle rule.
- Observed: the owner scan reported PRV011=6 on three lines of push-down managed files (.claude/settings.json line 80; .claude/skills/cleanup-merged-worktrees/SKILL.md lines 524 and 534) that cannot be edited here; without a remedy the CI tree step would fail on every pull request once the secret exists.
- Change: BASELINE_RULES now holds PRV001 to PRV011; PRV012 stays refused. A PRV011 entry passes the same validation as every other entry, so its path must be a key of .push-down-manifest.json, and an entry for any other path is rejected when the baseline loads. Three PRV011 entries (path, line, rule, line hash; never the value) were added to config/privacy-baseline.json, with hashes computed from the index blob as [P5-T1] does, without printing the lines. Spec B3, B5, D9, AC26, AC27, and AC29 were reworded (numbering kept); docs/developer-tooling.md was updated.
- Tests added: test_prv011_entry_accepted_for_push_down_path, test_prv011_entry_rejected_for_repository_path, test_prv011_entry_with_changed_line_hash_is_stale, test_prv012_entry_rejected_for_push_down_path (test_privacy_baseline.py); test_prv011_entry_suppresses_owner_finding, test_prv011_entry_not_stale_without_owner_patterns, test_prv011_entry_stale_with_owner_patterns (test_privacy_cli.py). The former PRV011 rejection cases now use a non-manifest path.
- Result: owner scan exit 0, PRV011=0, baselined=9 (was 3), stale=0; generic scan exit 0, baselined=3, stale=0 (unchanged).
- Why: orchestrator decision; F2 (fix at the push-down source, then remove the entries) is kept.

## Related change - stale scope

- Plan and spec said: an entry that matches no finding is stale and is reported, in every mode.
- Observed: with PRV011 entries, a generic scan (no owner patterns, as on forks and before F1) would report the three PRV011 entries as stale and fail. The same reasoning applies to staged and range modes, which scan changed lines only: every unmatched entry would be reported as stale, so the CI range step would fail on any pull request that does not touch the baselined lines.
- Change: check_private_data.stale_applies reports an unmatched entry as stale only in tree mode, and a PRV011 entry only when owner patterns are loaded. Tests: test_prv011_entry_not_stale_without_owner_patterns, test_prv011_entry_stale_with_owner_patterns, test_diff_modes_do_not_report_stale_entries (staged and range). Spec B5 and D9 state the rule.
- Verification: a local range scan of BASE...HEAD exits 0 with stale=0; tree scans as above.
- Why: needed for the expected unchanged generic-scan result of Decision 2; the range-mode part goes beyond the two decisions and is flagged for orchestrator and reviewer attention.
