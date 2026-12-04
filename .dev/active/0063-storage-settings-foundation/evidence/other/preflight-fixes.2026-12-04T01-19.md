# Preflight Fixes

Timestamp: 2026-12-04T01-19
Plan: .dev/active/0063-storage-settings-foundation/plan.2026-12-03T12-07.md
Signal: PREFLIGHT: ALL CLEAR (confirming preflight after the owner-authorized planner revision)

## Fixes

1. [P7-T5] Acceptance | literal-formatting defect (assertion meaning unchanged) | The Grep pattern `Copyright (c) 2026` is a regex in which `(c)` is a capturing group, so it matches `Copyright c 2026` and returns 0 lines on a correct `LICENSE`. Replaced with the regex `^Copyright [(]c[)] 2026 ` (bracket classes match the literal parentheses; no backslash), still asserting 1 line.
2. `## Size Justification` | factual typo | "eight implementation phases each end with a gate" changed to "seven implementation phases"; Phases 1 to 7 carry the `[phase-gate]` tasks and Phase 8 is the final QA phase.

## Confirmed Revision Items

- [P4-T3]: `test_compose_file_names_dedicated_project_container_and_volume` asserts the service image line `image: postgres:16`; the AC14 traceability row names that test.
- [P7-T5]: tree mode in `scripts/privacy/check_private_data.py` reads `git ls-files -z` and `git cat-file blob :<path>` (the index), so staging `LICENSE` before the scan is required and matches the `### Staging` feature-path list; the invocation `python -m scripts.privacy.check_private_data --mode tree` equals the CI `Scan the full tree` step; exit 0 requires no unbaselined finding and no stale entry, and the summary line has the form `PRV001=<n> ... PRV012=<n> baselined=<k> stale=<s>; <owner status>`. No `.privacy-deny-patterns` file exists in the worktree, so the local run uses generic rules only. The public handle is a PRV011 whole-token allowance (`PUBLIC_HANDLE` in `scripts/privacy/rules.py`); the plan quotes no personal name or handle.
