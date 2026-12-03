# Preflight Fixes — Issue 60

Timestamp: 2026-12-03T15-12
Plan: .dev/active/0060-privacy-guard/plan.2026-12-03T09-34.md
Command: atomic-executor single-pass preflight (in-place edits of task text only; no task added, removed, or reordered)
EXIT_CODE: 0
Output Summary: five trivial fixes applied; substantive defects are returned to the planner in the preflight signal.

## Fixes

1. `### Coverage Helper` — literal-formatting defect. [P8-T1] asserts that `--totals` prints `PASS` for both metrics, but the helper definition stated only an exit code. The definition now states that `--totals` prints `PASS` or `FAIL` for the line and branch totals. The asserted value is unchanged.
2. `### Test Selections` (scan run) — validator-blind defect. The generic tree scan read the default local pattern file, so the acceptance `owner patterns: not supplied; generic rules only` of [P5-T2], [P8-T5], and [P8-T6] would fail if the owner created `.privacy-deny-patterns` during the run. The scan command now passes `--owner-patterns-file .privacy-deny-patterns.absent`, a name that does not exist. The owner scan of [P8-T5] is unchanged and still reads the local file.
3. [P5-T1] — validator-blind defect. The line-hash source was unspecified; the local checkout uses `core.autocrlf`, while tree mode hashes index content. The task now states that the hash is computed from the index blob, decoded and split as `scan_blob` does. The asserted outcome is unchanged.
4. [P4-T1] — validator-blind defect. `test_gitignore_ignores_local_pattern_file` now locates `.gitignore` from `Path(__file__)` instead of the working directory. The assertion is unchanged.
5. [P2-T2] — citation correction. Spec B2 names the PRV007 secret forms without body lengths, while `test_prv007_boundaries` asserts the minimum lengths. The task now cites the PRV007 row of the research rule table as the source of the prefix and length forms.
