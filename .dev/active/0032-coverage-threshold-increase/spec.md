# coverage-threshold-increase — Spec

- **Issue:** #32
- **Parent (optional):** none
- **Owner:** repository owner
- **Last Updated:** 2026-12-02T21-45
- **Status:** Draft
- **Version:** 0.2
- **Research:** `.dev/active/0032-coverage-threshold-increase/research/2026-12-02T21-30-coverage-threshold-increase-research.md`

## Overview

The harness defaults are 85% line coverage and 75% branch coverage. The issue #22 `Phase 0 baseline` measured line 64.29% and branch 44.13%, so the root `CLAUDE.md` states interim thresholds of 64% line and 44% branch (`.dev/active/0022-harness-baseline-integration/evidence/baseline/pytest-coverage-baseline.2026-12-02T13-20.md`).

Tests added after that baseline raised the measured figures. The research measurement on the current tree (`artifacts/python/coverage.json`, same tree as `main` at 8d65ec9) reports:

| Metric | Covered | Total | Percent |
|---|---|---|---|
| Lines | 3403 | 4376 | 77.77% |
| Branches | 792 | 1354 | 58.49% |

This feature adds unit tests until repo-wide coverage reaches the harness defaults with a one-percentage-point margin, then raises the thresholds in `CLAUDE.md` to 85% line and 75% branch in a single change.

The CI step `Enforce Python coverage thresholds` in `.github/workflows/ci.yml` reads the figures from `## Coverage Thresholds` of `CLAUDE.md` and holds no copy of them. The workflow is therefore not edited. The statement in `issue.md` that the CI step is edited is superseded by this spec.

## Behavior

- Add unit tests for the recommended module set (see `## Scope`) through public functions and documented module seams only.
- Raise the thresholds once, in the final phase, after the final full coverage run. No intermediate threshold raise is made, because phase gates run test selections only (`## Test Cadence (Mandatory)` in the `atomic-plan-contract` skill) and no repo-wide coverage figure exists between the `Phase 0 baseline` and the final QA loop. The issue criterion that each intermediate raise is backed by a recorded coverage run is satisfied by having no intermediate raise.
- The raise is made only when the final full coverage run reports at least 86% line coverage and at least 76% branch coverage (AC-3). When either figure is below that level, the feature stops before the `CLAUDE.md` edit and reports the measured line and branch figures to the orchestrator.
- Never meet a threshold by excluding production files from measurement.

## Scope

### In scope (recommended set, research Phases 1 to 6)

- All non-GUI packages: `quicken_helper/data_model/` (`q_wrapper`, `interfaces`, `excel`, `qif_parsers_emitters`), `quicken_helper/utilities/`, `quicken_helper/controllers/`, `quicken_helper/legacy/`.
- Pure-logic GUI-package modules: `quicken_helper/gui_viewers/helpers.py`, `quicken_helper/gui_viewers/tk_protocols.py`, `quicken_helper/gui_viewers/csv_profiles.py`, `quicken_helper/gui_viewers/category_popout.py`, and the lazy `App` accessor in `quicken_helper/gui_viewers/__init__.py`.
- The `## Coverage Thresholds` section of `CLAUDE.md`.

### Out of scope

- Widget tests for `quicken_helper/gui_viewers/convert_tab.py`, `quicken_helper/gui_viewers/merge_tab.py`, `quicken_helper/gui_viewers/app.py`, and `quicken_helper/gui_viewers/probe_tab.py`.
- `quicken_helper/gui_viewers/scaling.py` (platform-bound) and `quicken_helper/gui_viewers/utils.py` (imported by no production module).
- Any production code change under `quicken_helper/`.
- Edits to `.github/workflows/ci.yml`.
- Fixes for the production defects listed in `## Known Defects (Follow-ups)`.
- Decisions D1 and D2 (see `## Follow-ups`).

## Inputs / Outputs

- Inputs:
  - The pytest launcher: `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov --cov-branch --cov-report=term-missing`.
  - `[tool.coverage.run]` in `pyproject.toml` (`source = ["quicken_helper"]`, `branch = true`); unchanged by this feature.
- Outputs:
  - New and extended test files under `tests/` (see `## Test File Placement`).
  - Coverage reports `artifacts/python/coverage.json` and `artifacts/python/lcov.info` (untracked).
  - Evidence under `.dev/active/0032-coverage-threshold-increase/evidence/baseline/` (`Phase 0 baseline`) and `.dev/active/0032-coverage-threshold-increase/evidence/qa-gates/` (final QA run), each with `Timestamp:`, `Command:`, `EXIT_CODE:`, and `Output Summary:` carrying the line and branch totals.
  - The edited `## Coverage Thresholds` section of `CLAUDE.md`.
- Config keys and defaults: no configuration key is added or changed.
- Versioning or backward-compatibility constraints: none; no public API changes.

## API / CLI Surface

No command, flag, or API is added. The threshold contract read by the CI step is:

- `CLAUDE.md` `## Coverage Thresholds` contains a line beginning with `- Line coverage >= 85%` and a line beginning with `- Branch coverage >= 75%`, matching the CI expression `^- {metric} coverage >= (\d+(?:\.\d+)?)%`.

Replacement body of `## Coverage Thresholds` (research Question 6):

```markdown
These thresholds govern every Python coverage gate in this repository, including the CI step `Enforce Python coverage thresholds`.

- Line coverage >= 85%
- Branch coverage >= 75%

These figures are the harness defaults. Issue #32 raised them from the interim 64% and 44%; the supporting run is the final-QA coverage evidence under `.dev/active/0032-coverage-threshold-increase/evidence/qa-gates/`. Thresholds are never met by excluding production files from measurement, and changed lines must not lose coverage.
```

The `(interim threshold; ...)` suffixes and the link to `.dev/potential/2026-12-02-coverage-threshold-increase.md`, which this branch moves to `.dev/potential/promoted/2026-12-02-coverage-threshold-increase.md`, are removed.

## Data & State

- Coverage denominators (4376 lines, 1354 branches over 79 measured modules) do not change, because no production file changes.
- Margin targets derived from those denominators: ceil(0.86 x 4376) = 3764 covered lines and ceil(0.76 x 1354) = 1030 covered branches. The derivation is recorded under `## Numeric Derivation Evidence` of the research file.
- Projected result for the recommended set: 4019 lines (91.84%) and 1191 branches (87.96%). The margin targets still hold if about 59% of the estimated line gain and 60% of the estimated branch gain materialize.
- No persistent state, caching, migration, or backfill.

## Implementation Strategy

### Phase structure (adopted from research Question 7)

Each phase adds or extends test files only. The unit stage of each phase gate runs the union of the phase's task test selections. Task checks record per-file coverage with `--cov=<dotted.module> --cov-branch --cov-report=json:<path>`.

- Phase 0: baseline. Static baselines (Black, Ruff, Pyright) and one `Phase 0 baseline` full pytest run with coverage under the launcher, recorded under `evidence/baseline/`, including the per-file coverage figures used by AC-9.
- Phase 1: `data_model/q_wrapper` and `data_model/interfaces`.
- Phase 2: `data_model/excel` and `data_model/qif_parsers_emitters`.
- Phase 3: `utilities`.
- Phase 4: `controllers`.
- Phase 5: `legacy`.
- Phase 6: `gui_viewers` pure logic (`helpers.py`, `tk_protocols.py`, `csv_profiles.py`, `category_popout.py`, `__init__.py`).
- Phase 7: final QA loop (full toolchain and one full coverage run under the launcher, compared with the `Phase 0 baseline`); then, if AC-3 holds, the `CLAUDE.md` edit and a confirming toolchain pass; then CI confirmation on the pull request head.

### Test File Placement (adopted from research Question 3)

| Production module | Test file |
|---|---|
| `data_model/q_wrapper/q_transaction.py` | `tests/data_model/q_wrapper/test_qif_transaction_ordering.py` |
| `data_model/q_wrapper/q_security.py` | `tests/data_model/q_wrapper/test_qif_security_ordering.py` |
| `data_model/q_wrapper/q_file.py` | `tests/data_model/q_wrapper/test_qif_file_emit_fallbacks.py` |
| `q_split.py`, `q_tag.py`, `q_account.py`, `q_category.py`, `qif_header.py` | `tests/data_model/q_wrapper/test_qif_value_object_ordering.py` |
| `data_model/interfaces/enum_cleared_status.py` | `tests/data_model/interfaces/test_enum_cleared_status.py` |
| `data_model/excel/excel_transaction.py` | `tests/data_model/excel/test_excel_transaction.py` (new folder) |
| `data_model/excel/excel_split.py` | `tests/data_model/excel/test_excel_split.py` |
| `data_model/qif_parsers_emitters/qif_file_parser_emitter.py` | `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_edges.py` |
| `utilities/core_util.py` | `tests/utilities/test_core_util_convert_value.py` |
| `utilities/converters_scalar.py` | `tests/utilities/test_converters_scalar_edges.py` |
| `converters_collection.py`, `data_conversion.py`, `excel_io.py` | `tests/utilities/test_converters_collection_edges.py`, `tests/utilities/test_data_conversion.py`, `tests/utilities/test_excel_io.py` |
| `controllers/match_excel.py` | `tests/controllers/test_match_excel_workflows.py` |
| `controllers/match_session.py` | `tests/controllers/test_match_session_internals.py` |
| `io_service.py`, `qif_loader.py` | `tests/controllers/test_io_service_errors.py`; extend `tests/controllers/test_qif_loader_protocol.py` |
| `category_match_session.py`, `transaction_compare.py`, `match_helpers.py` | extend the existing test files for these modules |
| `legacy/qdx_probe.py` | `tests/legacy/test_qdx_probe_cli.py` |
| `legacy/qif_writer.py` | `tests/legacy/test_qif_writer_legacy_write.py` |
| `legacy/qfx_to_txns.py` | extend `tests/legacy/test_qfx_to_txn.py` |
| `gui_viewers/helpers.py` | `tests/gui_viewers/test_helpers.py` (split into `test_helpers_filters.py` and `test_helpers_formatting.py` if it would reach 500 lines) |
| `gui_viewers/tk_protocols.py` | `tests/gui_viewers/test_tk_protocols.py` |
| `gui_viewers/csv_profiles.py` | `tests/gui_viewers/test_csv_profiles.py` |
| `gui_viewers/category_popout.py` | extend `tests/gui_viewers/test_category_popout.py` |
| `gui_viewers/__init__.py` | `tests/gui_viewers/test_gui_viewers_package.py` |

### Test-authoring constraints

- No production code change under `quicken_helper/`.
- No new dependency. `hypothesis` is not added; boundary matrices use `pytest.mark.parametrize`.
- No coverage exclusion: no `omit`, `exclude`, or `exclude_lines` entry, and no new `# pragma: no cover`.
- No new suppression. New tests reach code through public functions or documented module seams; no `# type: ignore[reportPrivateUsage]` or other new `# type: ignore`, `# noqa`, or `# pyright:` comment.
- No temporary files and no real filesystem, subprocess, network, or OS API use. Writers receive `io.StringIO` through a fake path object or a patched module-level `open`; no `tmp_path`, `tempfile`, or `mkdir`.
- Every module-global change goes through `monkeypatch`.
- Each test asserts a returned value, a raised exception type and message fragment, written text, or a recorded stub call; tests that only execute lines are not acceptable.
- No test asserts the order of a joined set of more than one distinct value, a local-time conversion, or host-dependent state.
- New test file basenames are unique across the whole `tests/` tree (`tests/` has no `__init__.py`, so a duplicate basename fails collection).
- Each new test file stays under 500 logical lines; extended existing files stay under 500 lines or, if already above, do not grow.
- `tests/utilities/test_converters_scalar.py` (798 lines), `tests/gui_viewers/test_merge_tab.py`, and `tests/gui_viewers/test_convert_tab.py` are not modified.

### Other strategy items

- Dependency changes: none.
- Logging or telemetry: none.
- Rollout: the threshold raise takes effect for every later pull request once merged to `main`.

## Known Defects (Follow-ups)

The research identified the following likely production defects by code reading. Fixes are out of scope. New tests must not assert defective behavior as the expected result: where a defect is in the path of a test, the test covers the non-defective paths only, and the defect is recorded for a follow-up bug entry by the orchestrator.

1. F1: `QTransaction` emitter writes spurious split lines (`L--Split--` and a sentinel split) for a transaction without explicit splits, because `emit_category` and `emit_qif` test the truthiness of the shared `_MISSING_SPLITS` sentinel.
2. F2: `QTransaction.to_dict` raises `NotImplementedError` when the account differs from its default, because `QAccount.to_dict` raises by design.
3. F3: investment security fields parsed by `qif_file_parser_emitter.py` are stored under `_security` and dropped by `from_dict`.
4. F4: `match_excel.emit_qif_transactions` writes nothing, because `emit_qif(out)` binds `out` to `with_account` and the returned text is discarded.
5. F5: `excel_transaction.extract_string_field_from_rows` produces a non-deterministic payee order for more than one distinct value, because it joins a `set`.
6. F11: `tests/gui_viewers/test_app.py` `test_app_init_builds_tabs` reaches the real Windows DPI call through `detect_system_font_scale()`.

## Follow-ups

- D1: delete `quicken_helper/gui_viewers/utils.py` (imported by no production module). Not changed in this feature.
- D2: the existing `# pragma: no cover` at `quicken_helper/gui_viewers/category_popout.py` line 12. Not changed in this feature.
- Agent memory files that restate 64% / 44% become stale after the raise and are updated by their owning agents.

## Consequences After the Raise

- The per-changed-file review thresholds for every later change become 85% line and 75% branch.
- Production files currently below those figures (for example `quicken_helper/gui_viewers/convert_tab.py` and `quicken_helper/gui_viewers/scaling.py`) will need tests in any later feature that modifies them.

## Constraints & Risks

- GUI modules depend on Tk; tests in scope use stubs and fakes, and widget modules receive no new tests because the Tk interface is scheduled for replacement.
- Projected gains are estimates; unverified branches may prove unreachable. Mitigation: the recommended set carries about 255 lines and 161 branches of slack above the margin targets, and AC-3 gates the raise on the measured figures.
- Module-global patches could leak between tests under `pytest -n auto`. Mitigation: all such changes go through `monkeypatch`.
- The CI test job runs on Windows and the static job on Linux. Mitigation: no new test depends on host state.
- `CLAUDE.md` is a standing-instruction file; its edit is within the scope of issue #32, and a permission prompt from the permission system is possible.

## Acceptance Criteria

- [ ] AC-1: The full pytest launcher suite passes with coverage enabled. Verification: `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov --cov-branch --cov-report=term-missing` exits 0; the final-QA evidence under `.dev/active/0032-coverage-threshold-increase/evidence/qa-gates/` records `EXIT_CODE: 0`.
- [ ] AC-2: Repo-wide line coverage is at least 86% and branch coverage is at least 76% in the final full coverage run. Verification: `totals.covered_lines / totals.num_statements` and `totals.covered_branches / totals.num_branches` from `artifacts/python/coverage.json` of the AC-1 run, recorded in the final-QA evidence `Output Summary:`.
- [ ] AC-3: The `CLAUDE.md` threshold edit is made only after AC-2 is recorded as met. Verification: the final-QA evidence timestamp precedes the commit that edits `CLAUDE.md`; if AC-2 is not met, no `CLAUDE.md` edit exists in the branch diff and the measured figures are reported.
- [ ] AC-4: `CLAUDE.md` `## Coverage Thresholds` contains the exact lines `- Line coverage >= 85%` and `- Branch coverage >= 75%` at line start, with no interim label and no link to `.dev/potential/2026-12-02-coverage-threshold-increase.md`. Verification: read the section; search `CLAUDE.md` for `interim` and for `.dev/potential/2026-12-02-coverage-threshold-increase.md` (no match in the section).
- [ ] AC-5: `.github/workflows/ci.yml` is not modified. Verification: `git diff --name-only main...HEAD` does not list it.
- [ ] AC-6: No `omit`, `exclude`, or `exclude_lines` entry in `pyproject.toml` names a path under `quicken_helper/`. Verification: search `pyproject.toml` for `omit`, `exclude_lines`, and `quicken_helper/` within any `exclude` list.
- [ ] AC-7: No production file under `quicken_helper/` is changed. Verification: `git diff --name-only main...HEAD -- quicken_helper/` returns no path.
- [ ] AC-8: No new suppression or coverage pragma is added. Verification: the added lines of `git diff main...HEAD` contain no `# pragma: no cover`, `# type: ignore`, `# noqa`, or `# pyright:` comment.
- [ ] AC-9: No file in the coverage report has lower line or branch coverage than at the `Phase 0 baseline`. Verification: per-file comparison of the final `artifacts/python/coverage.json` against the per-file figures recorded in the `Phase 0 baseline` evidence; the comparison is recorded in the final-QA evidence.
- [ ] AC-10: New and extended tests use no temporary files and no real filesystem, subprocess, network, or OS API. Verification: search the added and changed test files for `tmp_path`, `tempfile`, `mkdir`, `subprocess`, `os.system`, and unpatched `open(`; review confirms writers receive `io.StringIO` or a fake path object.
- [ ] AC-11: No new dependency is added. Verification: `git diff main...HEAD -- pyproject.toml poetry.lock` shows no dependency change; `hypothesis` is absent.
- [ ] AC-12: Test file constraints hold. Verification: `tests/utilities/test_converters_scalar.py`, `tests/gui_viewers/test_merge_tab.py`, and `tests/gui_viewers/test_convert_tab.py` are absent from `git diff --name-only main...HEAD`; every new test file is under 500 logical lines; every new test file basename is unique across `tests/`.
- [ ] AC-13: No new test asserts a defective behavior listed in `## Known Defects (Follow-ups)` as the expected result, and each defect encountered is reported for a follow-up bug entry. Verification: review of the new tests against the defect list; the orchestrator summary lists the follow-up entries.
- [ ] AC-14: The toolchain is clean. Verification: `poetry run black --check .`, `poetry run ruff check --no-fix`, and `poetry run pyright` (0 errors) exit 0 on the final tree, recorded in the final-QA evidence.
- [ ] AC-15: Workflow `CI` is green on the pull request head, including the step `Enforce Python coverage thresholds` reporting at least 85% line and 75% branch. Verification: orchestrator-verified CI run on the pull request head SHA (CI-dependent criterion; checked off at S9).

## Definition of Done

- [ ] Acceptance criteria documented and mapped to tests or evidence
- [ ] Tests added for the recommended set, covering positive, negative, edge, and error paths through public functions
- [ ] `CLAUDE.md` `## Coverage Thresholds` updated after AC-2 is met
- [ ] Known defects and follow-ups D1 and D2 reported to the orchestrator for follow-up entries
- [ ] Toolchain pass completed (format, lint, type check, test)

## Seeded Test Conditions (from potential)

- [ ] Unit tests for the QIF parser and emitter modules with valid, malformed, and empty input.
- [ ] Branch coverage of the `q_wrapper` domain objects' comparison and conversion paths.
- [ ] A coverage run at the `Phase 0 baseline` and in the final QA loop, compared against each other (replaces a run after each increment; see `## Behavior`).
