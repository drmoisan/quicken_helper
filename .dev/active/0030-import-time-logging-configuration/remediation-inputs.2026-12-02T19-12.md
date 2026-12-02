# Remediation Inputs: import-time-logging-configuration (#30)

Review-Verdict: REMEDIATION_REQUIRED
Remediation-Path: full

- Base: `origin/main` (merge base `a3bd9106aa15af2e13f7a96fa24a401450eac58a`)
- Reviewed head: `bef706071c74ed6098bab79f2bc30c268c2ede6a` (pull request #31)
- Review artifacts:
  - `.dev/active/0030-import-time-logging-configuration/policy-audit.2026-12-02T19-12.md`
  - `.dev/active/0030-import-time-logging-configuration/code-review.2026-12-02T19-12.md`
  - `.dev/active/0030-import-time-logging-configuration/feature-audit.2026-12-02T19-12.md`

Findings 1-4 are autonomous and route to a full remediation plan. Finding 5 needs an owner decision; it does not block the autonomous work but must be resolved before merge. All five conditions predate the branch, which only deletes lines from these modules. Governing thresholds: 64% line and 44% branch (root `CLAUDE.md` `## Coverage Thresholds`).

## Blocking Findings

### Finding 1: modified-file-coverage-below-threshold (data_session.py)

- Severity: Blocker
- Files: `quicken_helper/controllers/data_session.py` (whole file; tests under `tests/controllers/`)
- Description: modified file at 55.77% line (29/52) and 0.00% branch (0/4) in the final gate run, below 64% / 44%. Baseline 58.18% / 0.00%.
- Resolution: add unit tests that raise the file to at least 64% line and 44% branch, with no temporary files and no coverage exclusion; record per-file figures from a coverage run in `evidence/qa-gates/`.
Remediability: autonomous
Remediability-Evidence: Adding unit tests for an existing module is a branch-local change with no external dependency or owner decision; the module is reachable through injected collaborators and `monkeypatch`.
Finding-Scope: design

### Finding 2: modified-file-coverage-below-threshold (qif_file_parser_emitter.py)

- Severity: Blocker
- Files: `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py` (whole file; tests under `tests/data_model/qif_parsers_emitters/`)
- Description: modified file at 14.13% line (38/269) and 0.00% branch (0/112), below 64% / 44%. Baseline 15.07% / 0.00%. At least 135 more covered lines and 50 more covered branches are needed.
- Resolution: add unit tests over in-memory QIF strings that raise the file to at least 64% line and 44% branch.
Remediability: autonomous
Remediability-Evidence: The parser and emitter operate on strings and domain objects, so tests can be written on the branch without files, services, or an owner decision.
Finding-Scope: design

### Finding 3: modified-file-coverage-below-threshold (merge_tab.py)

- Severity: Blocker
- Files: `quicken_helper/gui_viewers/merge_tab.py` (whole file; new test module under `tests/gui_viewers/`)
- Description: modified file at 58.57% line (287/490) and 30.51% branch (36/118), below 64% / 44%. Baseline 58.82% / 30.51%. At least 27 more covered lines and 16 more covered branches are needed.
- Resolution: add tests in a new module (for example `tests/gui_viewers/test_merge_tab_coverage.py`), because `tests/gui_viewers/test_merge_tab.py` has 1201 lines and may not grow; reuse the existing in-memory Tk stubs.
Remediability: autonomous
Remediability-Evidence: The existing GUI tests already run the tab headlessly through in-memory Tk stubs, so further tests need no external dependency or owner decision.
Finding-Scope: design

### Finding 4: modified-file-coverage-below-threshold (probe_tab.py)

- Severity: Blocker
- Files: `quicken_helper/gui_viewers/probe_tab.py` (whole file; tests under `tests/gui_viewers/`)
- Description: modified file at 17.69% line (23/130) and 0.00% branch (0/22), below 64% / 44%. Baseline 19.55% / 0.00%.
- Resolution: add tests with in-memory Tk stubs and patched `subprocess` and file-dialog seams that raise the file to at least 64% line and 44% branch.
Remediability: autonomous
Remediability-Evidence: The tab can be exercised with the repository's existing headless Tk stub pattern and `monkeypatch` on its subprocess and dialog calls, all on the branch.
Finding-Scope: design

### Finding 5: modified-file-over-hard-limit-without-baseline (merge_tab.py)

- Severity: Blocker
- Files: `quicken_helper/gui_viewers/merge_tab.py` (993 logical lines; 996 at the merge base)
- Description: a modified covered file above the 800-line hard limit with no `config/file-size-baseline.json` entry; the baseline file does not exist. `Compare-FileSizeBaselineEntry` classifies the file as `new-over-limit`.
- Resolution: owner decision between (a) authorizing a new `config/file-size-baseline.json` entry for `quicken_helper/gui_viewers/merge_tab.py` at 993 lines (and, for consistency, `tests/gui_viewers/test_merge_tab.py` at 1201), and (b) authorizing a split of `merge_tab.py`, which spec `## Out of Scope` currently excludes.
Remediability: human_decision_required
Remediability-Evidence: The review rules treat an added baseline entry as a finding in its own right, and the spec places a split out of scope, so each available fix needs the owner's authorization.
Finding-Scope: design

## Non-Blocking Notes (not remediation items)

- Commit `evidence/qa-gates/ci-run.2026-12-02T19-08.md` and the AC13 and US7 check-offs in `spec.md` and `user-story.md` with the review records.
- `tests/utilities/test_config_logging.py`: replace `Any` with `object` in `_Recorder.calls` or add a justification comment (Minor); consider removing the `vars(config_logging)["_ensure_dir"]` lookup (Nit).
- `quicken_helper/gui_viewers/merge_tab.py` is at or above the 700-line advisory tier (Warning; not a remediation item).
