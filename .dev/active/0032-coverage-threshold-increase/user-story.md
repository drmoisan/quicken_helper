# `coverage-threshold-increase` — User Story

- Issue: #32
- Owner: repository owner
- Status: Draft
- Last Updated: 2026-12-02T21-45
- Spec: `.dev/active/0032-coverage-threshold-increase/spec.md`

## Story Statement

- As the repository owner, I want the coverage thresholds in `CLAUDE.md` raised to the harness defaults of 85% line and 75% branch, so that every later change is held to the same coverage standard as the harness and agent-authored changes can be trusted with less manual review.
- As an agent or contributor changing a module, I want the module's existing behavior covered by deterministic unit tests, so that a regression in that module is reported by the test suite rather than discovered later.

## Problem / Why

The root `CLAUDE.md` states interim thresholds of 64% line and 44% branch, set from the issue #22 `Phase 0 baseline` (`.dev/active/0022-harness-baseline-integration/evidence/baseline/pytest-coverage-baseline.2026-12-02T13-20.md`). The harness defaults are 85% line and 75% branch. The current tree measures 77.77% line (3403 of 4376) and 58.49% branch (792 of 1354), so the defaults cannot be enforced without more tests.

The research (`.dev/active/0032-coverage-threshold-increase/research/2026-12-02T21-30-coverage-threshold-increase-research.md`) shows that the defaults are reachable with unit tests only: tests for the non-GUI packages and the pure-logic GUI modules project to 91.84% line and 87.96% branch, without Tk widget tests and without production changes.

The CI step `Enforce Python coverage thresholds` reads the figures from `CLAUDE.md`, so a single edit of `CLAUDE.md` raises the CI gate; the workflow file is not edited.

## Personas & Scenarios

- Persona: repository owner
  - Maintains the application and the harness configuration.
  - Cares that the coverage gate states the harness defaults and that the figures are backed by recorded evidence.
  - Constraint: the Tk interface is scheduled for replacement, so test effort on widget code is not wanted.
  - Goal: a single, evidence-backed threshold raise with no production change and no coverage exclusion.
- Persona: agent or contributor making a later change
  - Works on one module at a time under the per-changed-file coverage review.
  - Cares that existing behavior is already tested so that a change can be verified quickly.
  - Constraint: tests must be deterministic, use no temporary files, and run headless on the Windows CI runner.
- Scenario: threshold raise
  - The executor records a `Phase 0 baseline` full coverage run.
  - The executor adds unit tests phase by phase (data_model, utilities, controllers, legacy, pure-logic GUI modules), running each task's test selection.
  - In the final QA loop, the executor runs the full launcher suite with coverage and compares per-file figures with the `Phase 0 baseline`.
  - If the run shows at least 86% line and 76% branch, the executor edits `CLAUDE.md` to `- Line coverage >= 85%` and `- Branch coverage >= 75%`. Otherwise the feature stops before the edit and the measured figures are reported.
  - The orchestrator confirms that workflow `CI` is green on the pull request head.
- Scenario: a test meets a production defect
  - While writing tests, the executor reaches a code path with a likely defect listed in the spec (for example `QTransaction.to_dict` raising when an account is set).
  - The executor tests only the non-defective paths and does not assert the defective result as expected.
  - The orchestrator records the defect for a follow-up bug entry.

## Acceptance Criteria

- [ ] US-1: The full pytest launcher suite passes, and `artifacts/python/coverage.json` of that run reports at least 86% line and 76% branch coverage repo-wide (spec AC-1, AC-2).
- [ ] US-2: `CLAUDE.md` `## Coverage Thresholds` states `- Line coverage >= 85%` and `- Branch coverage >= 75%` with no interim label, edited only after US-1 is recorded (spec AC-3, AC-4).
- [ ] US-3: No production file under `quicken_helper/` is changed, no `omit` or `exclude` entry names a path under `quicken_helper/`, and no new suppression or `# pragma: no cover` is added (spec AC-6, AC-7, AC-8).
- [ ] US-4: No file in the coverage report has lower line or branch coverage than at the `Phase 0 baseline` (spec AC-9).
- [ ] US-5: New tests use no temporary files and no real filesystem, subprocess, network, or OS API, and do not assert a known defect as expected behavior (spec AC-10, AC-13).
- [ ] US-6: Black, Ruff, and Pyright are clean, and workflow `CI` is green on the pull request head (spec AC-14, AC-15; CI result orchestrator-verified).

## Non-Goals

- Tests for Tk widget modules (`convert_tab.py`, `merge_tab.py`, `app.py`, `probe_tab.py`), `scaling.py`, and `utils.py`.
- Fixes for the production defects identified by the research; they become follow-up bug entries.
- Deleting `quicken_helper/gui_viewers/utils.py` (D1) or removing the existing `# pragma: no cover` in `quicken_helper/gui_viewers/category_popout.py` (D2).
- Intermediate threshold raises.
- Any edit to `.github/workflows/ci.yml`.
- New dependencies, including `hypothesis`.
