# `unit-test-policy-tmp-path-removal` — User Story

- Issue: #26
- Owner: repository owner
- Status: Ready for planning
- Last Updated: 2026-12-02
- Spec: `.dev/active/0026-unit-test-policy-tmp-path-removal/spec.md`

## Story Statement

- As a maintainer of the repository, I want the legacy, loader, and writer unit tests to run without creating or reading real files, so that the test suite complies with the temporary-file prohibition in `.claude/rules/general-unit-test.md` and runs the same way on every host and xdist worker.
- As a reviewer of agent-produced changes, I want each reworked test to keep assertions equivalent to the original ones and the production change to be limited to two small I/O boundaries, so that I can confirm the work removed the policy violation without weakening tests or changing application behavior.
- As the owner of the CI gate, I want total and per-file coverage to stay at or above the Phase 0 baseline, so that the one-branch margin above the 44% branch threshold is not lost.

## Problem / Why

`.claude/rules/general-unit-test.md` prohibits the creation and use of temporary files in tests. Six non-GUI test files still write through the pytest `tmp_path` fixture (counts from the issue #22 research, Q7):

- `tests/controllers/test_qif_loader_protocol.py` (2 uses)
- `tests/legacy/test_qdx_probe.py` (17 uses)
- `tests/legacy/test_qfx_to_txn.py` (4 uses)
- `tests/legacy/test_qif_to_csv_unit.py` (2 uses)
- `tests/legacy/test_qif_writer.py` (8 uses)
- `tests/legacy/test_qif_writer_extra.py` (6 uses)

The legacy tracking documents for this work (`docs/agent-f-work.agent.md` to `docs/agent-i-work.agent.md` and `docs/UNIT_TEST_POLICY_VIOLATIONS.md`) were archived by issue #22, so issue #26 is the open record.

`tests/gui_viewers/test_merge_tab.py` (3 uses) is deferred: the owner has decided to replace the Tk interface, so the file is not reworked now. When it is next modified, it must end at 800 logical lines or fewer (it is above the 800-line hard limit today).

The feature changes two production modules (`quicken_helper/legacy/qfx_to_txns.py`, `quicken_helper/legacy/qdx_probe.py`) and the six test files above.

## Personas & Scenarios

- Persona: Repository maintainer
  - Maintains the QIF/QFX conversion utilities and their tests.
  - Cares that tests are deterministic, isolated, and compliant with the repository rules.
  - Constraint: production behavior and public signatures used by the GUI and controllers must not change.
  - Goal: a test suite with no temporary-file use outside the deferred GUI test file. Frustration: policy violations that remain open after the tracking documents were archived.
  - Context: the Tk interface is to be replaced, so GUI test rework is deferred.
- Persona: Feature reviewer (human or agent)
  - Evaluates the branch against the spec acceptance criteria.
  - Cares that no assertion is weakened and no suppression or dependency is added.
  - Constraint: reviews from the diff, the plan's assertion mapping table, and the recorded evidence.
  - Goal: verify each criterion with a stated command or inspection.
- Scenario: Maintainer runs the reworked tests
  - Actor: the maintainer, after the feature merges.
  - Trigger: a change to `qdx_probe.py` or `qfx_to_txns.py`.
  - Steps: run the launcher with a selection of `tests/legacy/test_qdx_probe.py` and `tests/legacy/test_qfx_to_txn.py`.
  - Decision: none; the tests need no writable directory and leave no file behind.
  - Outcome: the tests pass or fail on behavior alone, with the same results on Windows and Linux hosts.
- Scenario: Reviewer verifies the change
  - Actor: the feature reviewer.
  - Trigger: the pull request for issue #26 is opened against `main`.
  - Steps: run the search for `tmp_path`, `tmpdir`, and `tempfile`; compare per-file test counts and coverage with the Phase 0 baseline; read the assertion mapping table against the diff; confirm `tests/gui_viewers/test_merge_tab.py` and the push-down manifest paths are unchanged.
  - Obstacle: the branch coverage margin is one covered branch; any lost `run_probe` or `parse_qfx` branch outcome fails CI.
  - Outcome: every spec criterion is verified, and CI on the pull-request head is green.

## Acceptance Criteria

Each item below is satisfied when the referenced spec criteria are verified.

- [ ] US-1: A maintainer can run the six in-scope test files without any test reworked or added by this feature touching the real file system, and no `tmp_path`, `tmpdir`, or `tempfile` reference remains in them (spec AC-1, AC-2).
- [ ] US-2: A reviewer can confirm that no in-scope test file lost tests and that each reworked test keeps equivalent assertions, including the `run_probe` input combinations and the writer newline, CRLF, and UTF-8 behavior (spec AC-3, AC-4, AC-5, AC-6).
- [ ] US-3: Existing callers of the production modules work without modification: public signatures are unchanged, only `quicken_helper/legacy/qfx_to_txns.py` and `quicken_helper/legacy/qdx_probe.py` change under `quicken_helper/`, and no dependency is added (spec AC-7, AC-8).
- [ ] US-4: Each new production helper and the new `parse_qfx` read seam have their own unit tests for valid, empty, and error input where applicable (spec AC-9).
- [ ] US-5: The toolchain is clean with no new suppression, the launcher suite passes, and total and per-file coverage meet the `CLAUDE.md` thresholds without falling below the Phase 0 baseline (spec AC-10, AC-11, AC-12).
- [ ] US-6: Out-of-scope and harness-managed files are untouched: `tests/gui_viewers/test_merge_tab.py` is unchanged, no `.push-down-manifest.json` path changes, and every touched file is at or below 800 logical lines (spec AC-13, AC-14, AC-15).
- [ ] US-7: CI on the pull-request head is green (spec AC-16; CI-dependent, checked off at S9).

## Non-Goals

- Rework of `tests/gui_viewers/test_merge_tab.py`.
- The Linux behavior of the existing `memfs` tests (`MEM://` parent-directory creation).
- Any coverage threshold increase.
- The import-time logging defect and the ConvertTab empty-input path guard defect.
- Any change to `quicken_helper/controllers/qif_loader.py` or `quicken_helper/legacy/qif_writer.py`.
