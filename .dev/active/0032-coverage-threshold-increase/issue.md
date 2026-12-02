# coverage-threshold-increase (Issue #32)

- Date captured: 2026-12-02
- Author: repository owner
- Status: Promoted -> .dev/active/0032-coverage-threshold-increase/ (Issue #32)

- Issue: #32
- Issue URL: https://github.com/drmoisan/quicken_helper/issues/32
- Last Updated: 2026-12-02
- Work Mode: full-feature

## Problem / Why

The harness defaults are 85% line coverage and 75% branch coverage. The issue #22 `Phase 0 baseline` measured lower figures, so the root `CLAUDE.md` states interim thresholds under the research Q9 decision rule:

- Measured: line 64.29% (2789 of 4338 statements), branch 44.13% (594 of 1346 branches).
- Current interim thresholds in `CLAUDE.md` and in the CI step `Enforce Python coverage thresholds`: line 64%, branch 44%.
- Baseline evidence: `.dev/active/0022-harness-baseline-integration/evidence/baseline/pytest-coverage-baseline.2026-12-02T13-20.md`.
- Target: line 85%, branch 75%.

Low-coverage modules in that baseline include `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py` (15.07% line), `quicken_helper/gui_viewers/probe_tab.py` (19.55%), `quicken_helper/gui_viewers/helpers.py` (15.79%), `quicken_helper/gui_viewers/scaling.py` (29.03%), `quicken_helper/gui_viewers/csv_profiles.py` (30.00%), `quicken_helper/data_model/q_wrapper/q_security.py` (41.18%), `quicken_helper/data_model/qif_parsers_emitters/account_parser_emitter.py`, `quicken_helper/gui_viewers/tk_protocols.py`, `quicken_helper/gui_viewers/utils.py`, and `quicken_helper/utilities/data_conversion.py` (each 0.00%).

## Proposed Behavior

- Add unit tests, starting with the non-GUI modules above, until repo-wide coverage reaches 85% line and 75% branch.
- Raise the thresholds in `CLAUDE.md` and in the `Enforce Python coverage thresholds` step of `.github/workflows/ci.yml` in steps as coverage rises; the two always state the same figures.
- Treat GUI modules together with the planned replacement of the Tk interface, rather than adding tests to code that is to be replaced.
- Never meet a threshold by excluding production files from measurement.

## Acceptance Criteria (early draft)

- [ ] `CLAUDE.md` states `Line coverage >= 85%` and `Branch coverage >= 75%` with no interim label, and the CI step uses the same figures.
- [ ] The pytest launcher suite with `--cov --cov-branch` reports at least 85% line and 75% branch coverage repo-wide.
- [ ] No `omit` or `exclude` entry names a path under `quicken_helper/`.
- [ ] Each intermediate threshold raise is backed by a recorded coverage run.

## Constraints & Risks

- GUI modules depend on Tk; tests must use fakes, and the owner's decision to replace the Tk interface affects where test effort is spent.
- Tests must not create temporary files (see the `unit-test-policy-tmp-path-removal` entry).

## Test Conditions to Consider

- [ ] Unit tests for the QIF parser and emitter modules with valid, malformed, and empty input.
- [ ] Branch coverage of the `q_wrapper` domain objects' comparison and conversion paths.
- [ ] A coverage run after each increment, compared against the previous run.

## Next Step

- [ ] Promote to GitHub issue (feature request template)
- [ ] Create `.dev/active/coverage-threshold-increase/` folder from the template
