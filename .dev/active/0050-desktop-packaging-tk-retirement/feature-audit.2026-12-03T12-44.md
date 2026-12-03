# Feature Audit: Desktop Packaging and Tk Retirement (#50)

---

**Audit Date:** 2026-12-03
**Feature Folder:** `.dev/active/0050-desktop-packaging-tk-retirement`
**Base Branch:** `origin/epic/gui-modernization-integration`
**Head Branch:** `feature/desktop-packaging-tk-retirement-50`
**Work Mode:** `full-feature`
**Audit Type:** Initial audit (pre-PR)

---

## Scope and Baseline

- **Base branch:** `origin/epic/gui-modernization-integration` (resolved `2afadf2ba22c49ede8871a1185ca5ade17ba4515`; the pull request will target `epic/gui-modernization-integration`)
- **Head branch/commit:** `feature/desktop-packaging-tk-retirement-50` (commit `dad1709142f088e867a38de1f99d05926e4bcf16`; pushed; no pull request and no workflow run at review time)
- **Merge base:** `2afadf2ba22c49ede8871a1185ca5ade17ba4515`
- **Evidence sources:**
  - Primary: `artifacts/pr_context.summary.txt` (generated 2026-12-03 12:41:27 UTC at head `dad1709142f088e867a38de1f99d05926e4bcf16`, merge base above) and `git diff 2afadf2..dad1709` (90 paths)
  - Secondary baseline diff: `artifacts/pr_context.appendix.txt`
  - Feature evidence: `.dev/active/0050-desktop-packaging-tk-retirement/evidence/**` (Phase 0 baselines; parity precondition; three deviation records; GUI-only coverage; task checks P1-T2 to P2-T5; phase gates P1 and P2; final-QC records at 12:33 and 12:34; per-file coverage; scope check; self-review; `ac-verification.2026-12-03T12-37.md`; `pr-statements.2026-12-03T12-37.md`)
  - Additional evidence: reviewer reads of the production diff, `artifacts/python/coverage.json`, `artifacts/typescript/coverage/coverage-summary.json`; reviewer re-runs of the AC-7 and AC-10 `git grep` searches (both exit 1, no match)
  - Epic constraints: `.dev/epics/gui-modernization/epic.md` `## Owner Constraints`, D10, D12, D13
- **Feature folder used:** `.dev/active/0050-desktop-packaging-tk-retirement`
- **Requirements source:** `spec.md` `## Acceptance Criteria` (23 criteria) and `user-story.md` `## Acceptance Criteria` (23 criteria with the same content)
- **Work mode resolution note:** `issue.md` states `- Work Mode: full-feature`, so `spec.md` and `user-story.md` are the authoritative sources. The `issue.md` early-draft list and the `spec.md` `## Definition of Done` checklist are not AC sections and are not counted.
- **Scope note:** Seven criteria in each source depend on the CI result of the branch head or on the pull request body, neither of which exists yet. Per the `acceptance-criteria-tracking` skill (`### CI-Dependent Criteria`), they stay unchecked, are recorded here as UNVERIFIED (pending-CI or pending-PR), and are checked off by the item's orchestrator run at S9. They are not findings of this review.

---

## Acceptance Criteria Inventory

**Authoritative AC source files for this run:**
- `.dev/active/0050-desktop-packaging-tk-retirement/spec.md` — AC-1 to AC-23 (numbered here in source order)
- `.dev/active/0050-desktop-packaging-tk-retirement/user-story.md` — the same 23 criteria in the same order (U-1 to U-23; wording differs only by "spec decision" before DPK-1, DPK-4, DPK-10)

### From spec.md

1. AC-1: no module under `quicken_helper/` imports `tkinter`.
2. AC-2: the relocated modules keep their behavior, shown by their moved tests.
3. AC-3: the packaging smoke build succeeds in CI on `windows-latest`.
4. AC-4: `config/file-size-baseline.json` lists no deleted file.
5. AC-5: Python and TypeScript production files meet the `CLAUDE.md` thresholds.
6. AC-6: the DPK-1 parity check is recorded before deletion with every behavior mapped.
7. AC-7: `gui_viewers/` and `tests/gui_viewers/` absent; the `gui_viewers|tkinter` search returns no match.
8. AC-8: `transaction_filters.py` and `utilities/csv_profiles.py` exist with mirrored tests, each at or above 85% / 75%.
9. AC-9: `conversion_pipeline.py` and `io_service.py` import from the new locations; the pytest launcher passes every test under `tests/controllers/`.
10. AC-10: the DPK-4 helpers are absent (search returns no match).
11. AC-11: `docs/README.md` records the Probe intended difference and documents `qdx_probe`; the pull request body states the same.
12. AC-12: `pyproject.toml` has no console script and no deleted-module entry; `poetry check --lock` passes in `quality-checks7 / Python 3.13 static`.
13. AC-13: the sidecar entry calls `configure_logging()` before serving, uses absolute imports, keeps the `__main__` guard; `tests/test_import_side_effects.py` passes.
14. AC-14: `sidecar-command.ts` and its test exist with the listed scenarios; 85% / 75% with a per-file threshold entry.
15. AC-15: the Electron main entry spawns the resolved command with `windowsHide: true`, shown by its main-process tests passing in the TypeScript CI job.
16. AC-16: `electron-builder.yml` with `win.target: dir`, the `extraResources` mapping, output under `artifacts/desktop-build/electron`; `npm run package` runs electron-builder and the DPK-10 PyInstaller command.
17. AC-17: `Desktop packaging smoke` passes on the branch head (handshake `1.0`, packaged executable present), and `Workflow lint` passes with SHA pins.
18. AC-18: `desktop-package-smoke` is in `needs` of `CI full run` and `CI Required Gate`, and `CI Required Gate` succeeds on the branch head.
19. AC-19: `pyinstaller` in group `packaging`, `electron-builder` in npm `devDependencies`, `openpyxl` main if absent; the pull request body lists each with its reason.
20. AC-20: the potential entry is Declined with `## Resolution` and a checked Next Step.
21. AC-21: `docs/README.md` and `docs/developer-tooling.md` describe the desktop interface, setup, packaging, module paths, and the `viztracer` sidecar example.
22. AC-22: `CLAUDE.md` Architecture, Toolchain, and Trunk and CI updated.
23. AC-23: the toolchain passes in one clean pass and no committed file exceeds 800 lines.

### From user-story.md

1. U-1 to U-23: identical criteria to AC-1 to AC-23 above, in the same order.

---

## Acceptance Criteria Evaluation

| # | Criterion | Status | Evidence | Verification command(s) | Notes |
|---|-----------|--------|----------|--------------------------|-------|
| 1 | AC-1 no `tkinter` import | PASS | `quicken_helper/gui_viewers/` deleted; reviewer `git grep` over `quicken_helper` for `tkinter`: no match. | `git grep -n -E "gui_viewers\|tkinter" -- quicken_helper ...` (exit 1) | Already checked |
| 2 | AC-2 relocated modules keep behavior | PASS | Six filter tests copied with unchanged assertions; two CSV tests moved with `git mv` (R097); both modules 100% / 100%. | `task-check.P1-T2`, `task-check.P1-T3`; `final-qc-pytest.2026-12-03T12-33.md` | Already checked |
| 3 | AC-3 packaging smoke in CI | UNVERIFIED | Local build and handshake passed (`task-check.P2-T3.2026-12-03T12-27.md`, `task-check.P2-T4.2026-12-03T12-29.md`); no CI run exists. | `gh run list --branch feature/desktop-packaging-tk-retirement-50` (empty) | pending-CI; orchestrator-owned check-off at S9 |
| 4 | AC-4 baseline lists no deleted file | PASS | `config/file-size-baseline.json` `files` is `{}`. | `git diff 2afadf2..HEAD -- config/` | Already checked |
| 5 | AC-5 coverage thresholds | PASS | Every new and modified Python and TypeScript production file 100% / 100%; totals Python 99.33% / 97.60%, TypeScript 100% / 100%. | reviewer read of `coverage.json` and `coverage-summary.json` | Already checked |
| 6 | AC-6 DPK-1 parity recorded before deletion | PASS | `parity-precondition.2026-12-03T12-06.md` (12:06) precedes `task-check.P1-T5.2026-12-03T12-13.md` (deletion); all eight behaviors mapped; no gap. | file read | Already checked |
| 7 | AC-7 folders absent, search empty | PASS | `ls` of both folders: absent; the search as written returns exit 1. | reviewer `git grep` run | Already checked |
| 8 | AC-8 new modules and tests at thresholds | PASS | `transaction_filters.py` 96/96, 48/48; `csv_profiles.py` 30/30, 4/4 in the final-QA full run. | `coverage.json` | Already checked |
| 9 | AC-9 new import locations; controllers tests pass | PASS | `conversion_pipeline.py` imports `transaction_filters`; `io_service.py` imports `quicken_helper.utilities.csv_profiles`; 1323 passed including all of `tests/controllers/`. | code read; `final-qc-pytest.2026-12-03T12-33.md` | Already checked |
| 10 | AC-10 DPK-4 helpers absent | PASS | Search returns exit 1. | reviewer `git grep -n -E "fmt_excel_row\|decode_best_effort\|TextWidgetProtocol" -- quicken_helper tests` | Already checked |
| 11 | AC-11 Probe intended difference in docs and PR body | UNVERIFIED | `docs/README.md` `### QDX Probe` states the intended difference and the CLI (verified). The pull request body does not exist yet; the drafted text is in `pr-statements.2026-12-03T12-37.md`. | file read | pending-PR; docs half PASS |
| 12 | AC-12 no console script; `poetry check --lock` in CI | UNVERIFIED | No `scripts` section in `pyproject.toml`; no deleted-module entry (AC-7 search covers `pyproject.toml`); local `poetry check --lock` exit 0. The CI job has not run. | `grep -n "scripts\]" pyproject.toml` (no match); `final-qc-python-static.2026-12-03T12-33.md` | pending-CI; local half PASS |
| 13 | AC-13 sidecar logging, imports, guard | PASS | `configure_logging()` inside `main()` before `serve`; all imports absolute; guard kept; `test_main_configures_logging_before_serving` and `tests/test_import_side_effects.py` pass. | code read; final-QC pytest | Already checked |
| 14 | AC-14 resolver module and test | PASS | Test covers packaged, override, no override, empty and blank, log directory set and kept; 11/11, 6/6; explicit entry in `shellProductionFiles`. | `sidecar-command.test.ts`; `jest.config.cjs` diff | Already checked |
| 15 | AC-15 main entry spawns resolved command hidden, in CI | UNVERIFIED | `index.test.ts` asserts the resolved executable, `windowsHide: true`, `shell: false`, `cwd`, and env; passes locally (581 passed). The TypeScript CI job has not run on this head. | `final-qc-jest.2026-12-03T12-34.md` | pending-CI; local half PASS |
| 16 | AC-16 electron-builder configuration and scripts | PASS | `electron-builder.yml` has `win.target: dir`, `extraResources` (`from` the PyInstaller folder, `to: sidecar`, `filter: ["**/*"]`), `directories.output: artifacts/desktop-build/electron`; `package:desktop` = `electron-builder --win dir --publish never`; `package:sidecar` matches DPK-10. | file reads | Already checked |
| 17 | AC-17 smoke passes on head; Workflow lint passes | UNVERIFIED | Job present with the handshake and presence steps; local actionlint and pin check clean. No CI run. | `task-check.P2-T4.2026-12-03T12-29.md` | pending-CI |
| 18 | AC-18 job in both `needs`; Required Gate succeeds | UNVERIFIED | `needs` of `full-run-marker` and `ci-required-gate` include `desktop-package-smoke` (verified in the diff). Gate result requires CI. | `git diff 2afadf2..HEAD -- .github/workflows/ci.yml` | pending-CI; `needs` half PASS |
| 19 | AC-19 dependencies placed; PR body lists them | UNVERIFIED | `pyinstaller` in optional group `packaging`; `openpyxl` main (absent at execution time per `parity-precondition`); `electron-builder` in `devDependencies`. PR body not yet written; drafted in `pr-statements.2026-12-03T12-37.md`. | `pyproject.toml`, `package.json` diffs | pending-PR; placement half PASS |
| 20 | AC-20 potential entry declined | PASS | `- Status: Declined (...)`, `## Resolution` table, Next Step checked with the decline. | file read | Already checked |
| 21 | AC-21 docs describe desktop interface | PASS | `docs/README.md` covers development setup (`poetry install`, `npm ci`, `QUICKEN_HELPER_PYTHON`, `desktop:start`), `npm run package`, new module paths; `docs/developer-tooling.md` logging paragraph and `viztracer -m quicken_helper.sidecar`. | file reads | Already checked |
| 22 | AC-22 `CLAUDE.md` updated | PASS | `## Architecture` lists `sidecar` and no `gui_viewers`, and describes `desktop/` with its four layers (that paragraph was present from the toolchain child); Toolchain lists the packaging commands; Trunk and CI lists `Desktop packaging smoke`. | `git diff 2afadf2..HEAD -- CLAUDE.md`; reviewer read of the `## Architecture` section | Already checked |
| 23 | AC-23 clean toolchain pass, no file above 800 | PASS | Final-QC static and test records all exit 0 in one pass; largest counted file 798 (unchanged); no changed covered file at or above 700. | final-QC records; reviewer logical line counts | Already checked |
| 24-46 | U-1 to U-23 | Same as rows 1-23 | Identical criteria and evidence. | as rows 1-23 | U-3, U-11, U-12, U-15, U-17, U-18, U-19 UNVERIFIED (pending); the other 16 PASS, already checked |

---

## Summary

**Overall Feature Readiness:** PARTIAL (pending CI and pull request; no failed criterion)

Every criterion that can be verified before the pull request exists is met at the reviewed head. Seven criteria per source depend on the CI run of the head or on the pull request body, and the local halves of those criteria pass.

**Criteria summary:**
- **PASS:** 32 criteria (16 spec, 16 user story)
- **PARTIAL:** 0 criteria
- **UNVERIFIED:** 14 criteria (7 spec, 7 user story; pending-CI or pending-PR)
- **FAIL:** 0 criteria

**Top gaps preventing PASS:**

1. No CI run for the head: AC-3, AC-12, AC-15, AC-17, AC-18 (and the `modified-workflow-needs-green-run` blocking item, `awaiting_ci`).
2. No pull request body yet: AC-11, AC-19 (text drafted in `pr-statements.2026-12-03T12-37.md`).

**Assessment of the disclosed handling:**

- New resolver module instead of extending `python-command.ts`: follows the AC path names; leaves an unused export (Medium, code review).
- Edits to two upstream sidecar test files: required by the deletion and the AC-7 search; removes `tkinter` from the sidecar import guard (Low, code review).
- Merged-tree differences (format check script, `lint:arch`, launcher Jest route): conform to the merged tree. Acceptable.

**Recommended follow-up verification steps:**

1. Open the pull request into `epic/gui-modernization-integration` with the dependency list, the Probe intended difference, and the DPK-8 edits from `pr-statements.2026-12-03T12-37.md`.
2. At the S9 CI green gate, confirm `Desktop packaging smoke`, `Workflow lint`, `quality-checks7 / Python 3.13 static`, `desktop / TypeScript toolchain`, and `CI Required Gate`, record the run under `evidence/qa-gates/`, and check off the seven pending criteria in both sources.

---

## Acceptance Criteria Check-off

Per the acceptance-criteria tracking rules:
- Criteria evaluated as **PASS** are checked off in the authoritative source files; all 16 per source were already checked at the committed head.
- The seven UNVERIFIED criteria per source stay unchecked; their check-off is owned by the item's orchestrator run at S9.
- No criterion was newly checked off by this review, and no source file was edited.

### AC Status Summary

- Source: `.dev/active/0050-desktop-packaging-tk-retirement/spec.md`, `.dev/active/0050-desktop-packaging-tk-retirement/user-story.md`
- Total AC items: 46 (23 spec, 23 user story)
- Checked off (delivered): 32 (16 spec, 16 user story)
- Remaining (unchecked): 14 (7 spec, 7 user story)
- Items remaining (each source): "The packaging smoke build succeeds in CI on `windows-latest`."; "`docs/README.md` records the Probe tab as an intended difference ...; the pull request body states the same."; "`pyproject.toml` declares no console script ...; `poetry check --lock` passes in `quality-checks7 / Python 3.13 static`."; "The Electron main entry spawns the command returned by `resolveSidecarCommand` with `windowsHide: true`, shown by its existing main-process tests passing in the TypeScript CI job."; "`Desktop packaging smoke` passes on the branch head ...; and `Workflow lint` passes ..."; "`desktop-package-smoke` is listed in `needs` ... and `CI Required Gate` succeeds on the branch head."; "`pyinstaller` is in Poetry group `packaging` ... and the pull request body lists each with its reason."

| Source File | Total AC | Checked (PASS) | Unchecked | Notes |
|-------------|----------|----------------|-----------|-------|
| `.dev/active/0050-desktop-packaging-tk-retirement/spec.md` | 23 | 16 | 7 | Checkbox-backed; unchecked items are pending-CI or pending-PR. |
| `.dev/active/0050-desktop-packaging-tk-retirement/user-story.md` | 23 | 16 | 7 | Checkbox-backed; same items. |
