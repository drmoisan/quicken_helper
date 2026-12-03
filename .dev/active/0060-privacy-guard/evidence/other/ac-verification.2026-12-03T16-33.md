# AC Verification: Privacy Guard (#60)

Timestamp: 2026-12-03T16-33
Command: review of evidence artifacts under `.dev/active/0060-privacy-guard/evidence/`
EXIT_CODE: 0
Output Summary: 43 of 47 criteria PASS locally; AC32, AC33, AC34, AC46 pending the orchestrator's `ci-run` artifact. AC29 now PASS under the amended spec B5 (deviation.2026-12-03T16-23.md). AC26 and AC27 re-verified against their amended wording. Supersedes ac-verification.2026-12-03T16-14.md.

| AC | Status | Evidence |
|---|---|---|
| AC1 | PASS | tree-fix-authors.2026-12-03T15-35.md |
| AC2 | PASS | tree-fix-links.2026-12-03T15-35.md |
| AC3 | PASS | task-check.P1-T3.2026-12-03T15-35.md |
| AC4 | PASS | tree-fix-records.2026-12-03T15-35.md; privacy-tree-scan.2026-12-03T16-33.md |
| AC5 | PASS | task-check.P2-T1.2026-12-03T15-35.md (PRV001 tests) |
| AC6 | PASS | task-check.P2-T1.2026-12-03T15-35.md (PRV002 tests) |
| AC7 | PASS | task-check.P2-T2.2026-12-03T15-39.md (PRV003 tests) |
| AC8 | PASS | task-check.P2-T2.2026-12-03T15-39.md (PRV004 tests) |
| AC9 | PASS | task-check.P2-T2.2026-12-03T15-39.md (PRV005 tests) |
| AC10 | PASS | task-check.P2-T3.2026-12-03T16-33.md (PRV006 tests; scan_message now in test_privacy_scan.py) |
| AC11 | PASS | task-check.P2-T2.2026-12-03T15-39.md (PRV007 tests) |
| AC12 | PASS | task-check.P2-T2.2026-12-03T15-39.md (PRV008 tests) |
| AC13 | PASS | task-check.P2-T2.2026-12-03T15-39.md (PRV009 tests) |
| AC14 | PASS | task-check.P2-T2.2026-12-03T15-39.md (PRV010 tests) |
| AC15 | PASS | task-check.P2-T3.2026-12-03T16-33.md (PRV011 tests in test_privacy_scan.py) |
| AC16 | PASS | task-check.P2-T3.2026-12-03T16-33.md (PRV012 tests in test_privacy_scan.py) |
| AC17 | PASS | task-check.P2-T3.2026-12-03T16-33.md (test_binary_blob_skips_content_rules) |
| AC18 | PASS | task-check.P4-T1.2026-12-03T15-52.md; final-qc-pytest.2026-12-03T16-33.md (test_report_masks_matched_values via scan.scan_line) |
| AC19 | PASS | task-check.P4-T2.2026-12-03T15-55.md; final-qc-pytest.2026-12-03T16-33.md (B3 error list amended: PRV011 entry outside the manifest, PRV012 entry) |
| AC20 | PASS | task-check.P4-T1.2026-12-03T15-52.md; task-check.P4-T2.2026-12-03T15-55.md |
| AC21 | PASS | task-check.P4-T2.2026-12-03T15-55.md |
| AC22 | PASS | task-check.P3-T1.2026-12-03T15-47.md |
| AC23 | PASS | task-check.P4-T2.2026-12-03T15-55.md (test_range_mode_identity_exit_codes) |
| AC24 | PASS | task-check.P3-T1.2026-12-03T15-47.md; task-check.P4-T2.2026-12-03T15-55.md |
| AC25 | PASS | scope-check.2026-12-03T16-33.md (imports of five modules, one S603 noqa) |
| AC26 | PASS | config/privacy-baseline.json: schema_version 1, six entries (PRV001 and PRV011 for each of the three lines), five fields each, no value; loaded by load_baseline (deviation.2026-12-03T16-23.md) |
| AC27 | PASS | final-qc-pytest.2026-12-03T16-33.md: test_privacy_baseline.py incl. test_prv011_entry_accepted_for_push_down_path, test_prv011_entry_rejected_for_repository_path, test_prv011_entry_with_changed_line_hash_is_stale, test_prv012_entry_rejected_for_push_down_path |
| AC28 | PASS | task-check.P1-T4.2026-12-03T15-35.md; task-check.P4-T1.2026-12-03T15-52.md |
| AC29 | PASS | privacy-owner-scan.2026-12-03T16-33.md: exit 0, PRV011=0, baselined=9, stale=0, 4 patterns loaded from local file; no edit outside the feature paths |
| AC30 | PASS | privacy-tree-scan.2026-12-03T16-33.md: exit 0, baselined=3 (the PRV001 entries of AC26), stale=0 |
| AC31 | PASS | task-check.P6-T1, P6-T2, P6-T3 (2026-12-03T15-59, 15-59, 16-00) |
| AC32 | PENDING | orchestrator `ci-run` artifact (pending); local pin check passes in task-check.P6-T1 |
| AC33 | PENDING | orchestrator `ci-run` artifact (pending) |
| AC34 | PENDING | orchestrator `ci-run` artifact (pending) |
| AC35 | PASS | task-check.P6-T5.2026-12-03T16-00.md; task-check.P6-T6.2026-12-03T16-01.md |
| AC36 | PASS | task-check.P6-T4.2026-12-03T16-00.md; task-check.P6-T6.2026-12-03T16-01.md |
| AC37 | PASS | task-check.P7-T1.2026-12-03T16-02.md |
| AC38 | PASS | task-check.P7-T2.2026-12-03T16-03.md |
| AC39 | PASS | task-check.P7-T3.2026-12-03T16-04.md |
| AC40 | PASS | coverage-per-file.2026-12-03T16-33.md |
| AC41 | PASS | task-check.P2-T1.2026-12-03T15-35.md; scope-check.2026-12-03T16-33.md (no omit or exclude) |
| AC42 | PASS | scope-check.2026-12-03T16-33.md (code and test files at most 800; five modules below 500; file-size baseline unchanged) |
| AC43 | PASS | scope-check.2026-12-03T16-33.md (purity greps); self-review.2026-12-03T16-33.md |
| AC44 | PASS | scope-check.2026-12-03T16-33.md (no duplicate basename) |
| AC45 | PASS | final-qc-python-static.2026-12-03T16-33.md, final-qc-pytest.2026-12-03T16-33.md; final-qc-typescript-static and final-qc-jest (2026-12-03T16-05; no TypeScript change since) |
| AC46 | PENDING | orchestrator `ci-run` artifact (pending); local totals in final-qc-pytest.2026-12-03T16-33.md |
| AC47 | PASS | task-check.P4-T1.2026-12-03T15-52.md |
