# Feature Audit: Desktop Packaging and Tk Retirement (#50)

---

**Audit Date:** 2026-12-03
**Feature Folder:** `.dev/active/0050-desktop-packaging-tk-retirement`
**Base Branch:** `origin/epic/gui-modernization-integration`
**Head Branch:** `feature/desktop-packaging-tk-retirement-50`
**Work Mode:** `full-feature`
**Audit Type:** Re-audit after `AWAITING_CI` (previous audit `feature-audit.2026-12-03T12-44.md` at `dad1709`)

---

## Scope and Baseline

- **Base branch:** `origin/epic/gui-modernization-integration` (resolved `2afadf2ba22c49ede8871a1185ca5ade17ba4515`; the pull request will target `epic/gui-modernization-integration`)
- **Head branch/commit:** `feature/desktop-packaging-tk-retirement-50` (commit `7f3ff41acda521b601881b5eb839e4bf7b52c0ee`; pushed; no pull request at review time)
- **Merge base:** `2afadf2ba22c49ede8871a1185ca5ade17ba4515`
- **Evidence sources:**
  - Primary: `artifacts/pr_context.summary.txt` (regenerated at head `7f3ff41acda521b601881b5eb839e4bf7b52c0ee`, merge base above) and `git diff 2afadf2..7f3ff41` (96 paths)
  - Secondary baseline diff: `artifacts/pr_context.appendix.txt`
  - Feature evidence: `.dev/active/0050-desktop-packaging-tk-retirement/evidence/**`, including the new `evidence/qa-gates/ci-run.2026-12-03T12-52.md`
  - Additional evidence: reviewer `gh run view 47109545499 --json headSha,conclusion,status,event,jobs` (conclusion `success`, head `375d0dda539658f94b447d44772a836260273316`, all seven jobs and every smoke step success); `git diff --quiet dad1709 375d0dd -- .github desktop quicken_helper tests package.json pyproject.toml electron-builder.yml jest.config.cjs config` (exit 0); `git diff --name-status 375d0dd..7f3ff41` (one evidence Markdown file)
  - Epic constraints: `.dev/epics/gui-modernization/epic.md` `## Owner Constraints`, D10, D12, D13
- **Feature folder used:** `.dev/active/0050-desktop-packaging-tk-retirement`
- **Requirements source:** `spec.md` `## Acceptance Criteria` (23 criteria) and `user-story.md` `## Acceptance Criteria` (23 criteria with the same content)
- **Work mode resolution note:** `issue.md` states `- Work Mode: full-feature`, so `spec.md` and `user-story.md` are the authoritative sources.
- **Scope note:** The criteria that need a CI result (AC-3, AC-12, AC-15, AC-17, AC-18) are now verified by CI run 47109545499 on the parent head `375d0dd`, whose code and workflow are identical to the reviewed head. Under the `acceptance-criteria-tracking` skill (`### CI-Dependent Criteria`), their check-off is owned by the item's orchestrator run at S9 against the final PR head, so this review evaluates them PASS but does not edit the source files. AC-11 and AC-19 still depend on the pull request body, which does not exist yet; they are UNVERIFIED (pending-PR) and are not findings.

---

## Acceptance Criteria Inventory

**Authoritative AC source files for this run:**
- `.dev/active/0050-desktop-packaging-tk-retirement/spec.md` — AC-1 to AC-23 (numbered here in source order)
- `.dev/active/0050-desktop-packaging-tk-retirement/user-story.md` — the same 23 criteria in the same order (U-1 to U-23)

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
| 1 | AC-1 no `tkinter` import | PASS | `quicken_helper/gui_viewers/` deleted; `git grep` over `quicken_helper` for `tkinter`: no match. | `git grep -n -E "gui_viewers\|tkinter" -- quicken_helper ...` (exit 1) | Already checked |
| 2 | AC-2 relocated modules keep behavior | PASS | Six filter tests copied with unchanged assertions; two CSV tests moved (R097); both modules 100% / 100%; CI test job success. | `task-check.P1-T2`, `task-check.P1-T3`; `final-qc-pytest.2026-12-03T12-33.md` | Already checked |
| 3 | AC-3 packaging smoke in CI on `windows-latest` | PASS | CI run 47109545499: `Desktop packaging smoke` success, step `Build the desktop package` success; job `runs-on: windows-latest`. | `gh run view 47109545499 --json jobs`; `git show 375d0dd:.github/workflows/ci.yml` | Newly PASS; check-off owned by orchestrator at S9 |
| 4 | AC-4 baseline lists no deleted file | PASS | `config/file-size-baseline.json` `files` is `{}`. | `git diff 2afadf2..HEAD -- config/` | Already checked |
| 5 | AC-5 coverage thresholds | PASS | Every new and modified Python and TypeScript production file 100% / 100%; totals Python 99.33% / 97.60%, TypeScript 100% / 100%; CI step `Enforce Python coverage thresholds` success. | `coverage.json`, `coverage-summary.json`; run 47109545499 | Already checked |
| 6 | AC-6 DPK-1 parity recorded before deletion | PASS | `parity-precondition.2026-12-03T12-06.md` precedes the deletion task check; all eight behaviors mapped. | file read | Already checked |
| 7 | AC-7 folders absent, search empty | PASS | Both folders absent; the search returns exit 1. | `git grep` run | Already checked |
| 8 | AC-8 new modules and tests at thresholds | PASS | `transaction_filters.py` 96/96, 48/48; `csv_profiles.py` 30/30, 4/4. | `coverage.json` | Already checked |
| 9 | AC-9 new import locations; controllers tests pass | PASS | Imports verified; 1323 passed including all of `tests/controllers/`. | code read; `final-qc-pytest.2026-12-03T12-33.md` | Already checked |
| 10 | AC-10 DPK-4 helpers absent | PASS | Search returns exit 1. | `git grep -n -E "fmt_excel_row\|decode_best_effort\|TextWidgetProtocol" -- quicken_helper tests` | Already checked |
| 11 | AC-11 Probe intended difference in docs and PR body | UNVERIFIED | `docs/README.md` `### QDX Probe` states the intended difference and the CLI (verified). No pull request body exists; the drafted text is in `pr-statements.2026-12-03T12-37.md`. | `gh pr list --head feature/desktop-packaging-tk-retirement-50 --state all` (empty) | pending-PR; docs half PASS |
| 12 | AC-12 no console script; `poetry check --lock` in CI | PASS | No `scripts` section in `pyproject.toml`; no deleted-module entry; CI `quality-checks7 / Python 3.13 static` success (the job runs `poetry check --lock`). | `gh run view 47109545499 --json jobs` | Newly PASS; check-off owned by orchestrator at S9 |
| 13 | AC-13 sidecar logging, imports, guard | PASS | `configure_logging()` inside `main()` before `serve`; imports absolute; guard kept; tests pass. | code read; final-QC pytest | Already checked |
| 14 | AC-14 resolver module and test | PASS | Scenarios covered; 11/11, 6/6; entry in `shellProductionFiles`. | `sidecar-command.test.ts`; `jest.config.cjs` diff | Already checked |
| 15 | AC-15 main entry spawns resolved command hidden, in CI | PASS | `index.test.ts` asserts the resolved executable and `windowsHide: true`; CI `desktop / TypeScript toolchain` success. | `gh run view 47109545499 --json jobs` | Newly PASS; check-off owned by orchestrator at S9 |
| 16 | AC-16 electron-builder configuration and scripts | PASS | `win.target: dir`, `extraResources`, `directories.output: artifacts/desktop-build/electron`; `package:*` scripts match DPK-10; built in CI. | file reads; run 47109545499 | Already checked |
| 17 | AC-17 smoke passes on head; Workflow lint passes | PASS | `Handshake with the frozen sidecar` and `Require the packaged sidecar executable` success; `Workflow lint` steps `Lint workflows (actionlint)` and `Require commit-SHA pinned actions` success. Run head `375d0dd` is code-identical to the reviewed head. | `gh run view 47109545499 --json jobs` | Newly PASS; check-off owned by orchestrator at S9 |
| 18 | AC-18 job in both `needs`; Required Gate succeeds | PASS | `needs` of `full-run-marker` and `ci-required-gate` include `desktop-package-smoke`; `CI full run` and `CI Required Gate` success. | `git diff 2afadf2..HEAD -- .github/workflows/ci.yml`; run 47109545499 | Newly PASS; check-off owned by orchestrator at S9 |
| 19 | AC-19 dependencies placed; PR body lists them | UNVERIFIED | `pyinstaller` in optional group `packaging`; `openpyxl` main; `electron-builder` in `devDependencies`. No pull request body; drafted in `pr-statements.2026-12-03T12-37.md`. | `pyproject.toml`, `package.json` diffs | pending-PR; placement half PASS |
| 20 | AC-20 potential entry declined | PASS | `Status: Declined`, `## Resolution`, Next Step checked. | file read | Already checked |
| 21 | AC-21 docs describe desktop interface | PASS | `docs/README.md` and `docs/developer-tooling.md` content verified. | file reads | Already checked |
| 22 | AC-22 `CLAUDE.md` updated | PASS | Architecture, Toolchain, Trunk and CI sections updated. | `git diff 2afadf2..HEAD -- CLAUDE.md` | Already checked |
| 23 | AC-23 clean toolchain pass, no file above 800 | PASS | Final-QC records exit 0 in one pass; CI green; no changed covered file at or above 700 lines. | final-QC records; logical line counts | Already checked |
| 24-46 | U-1 to U-23 | Same as rows 1-23 | Identical criteria and evidence. | as rows 1-23 | U-3, U-12, U-15, U-17, U-18 newly PASS (check-off at S9); U-11, U-19 UNVERIFIED (pending-PR); the other 16 PASS, already checked |

---

## Summary

**Overall Feature Readiness:** PASS for every criterion that can be verified before the pull request exists; two criteria per source wait for the pull request body.

**Criteria summary:**
- **PASS:** 42 criteria (21 spec, 21 user story)
- **PARTIAL:** 0 criteria
- **UNVERIFIED:** 4 criteria (AC-11, AC-19, U-11, U-19; pending-PR)
- **FAIL:** 0 criteria

**Top gaps preventing PASS:**

1. No pull request body yet: AC-11 and AC-19 (text drafted in `pr-statements.2026-12-03T12-37.md`). This is an orchestrator step, not a defect.

**Assessment of the disclosed handling:**

- New resolver module instead of extending `python-command.ts`: follows the AC path names; leaves an unused export (Medium, code review).
- Edits to two upstream sidecar test files: required by the deletion and the AC-7 search (Low, code review).
- Merged-tree differences: conform to the merged tree. Acceptable.

**Recommended follow-up verification steps:**

1. Open the pull request into `epic/gui-modernization-integration` with the text of `pr-statements.2026-12-03T12-37.md`.
2. At the S9 CI green gate, confirm the pull-request run on the final head and check off the seven remaining criteria in each source.

---

## Acceptance Criteria Check-off

Per the acceptance-criteria tracking rules:
- The 16 PASS criteria per source that do not depend on CI were already checked at the committed head.
- The five CI-dependent criteria per source (AC-3, AC-12, AC-15, AC-17, AC-18) are evaluated PASS from run 47109545499. The `### CI-Dependent Criteria` rule assigns their check-off to the item's orchestrator run at S9, after `ci_gate.head_sha` equals the final PR head, so this review does not edit the source files.
- AC-11 and AC-19 stay unchecked (pending-PR).
- No criterion was newly checked off by this review.

### AC Status Summary

- Source: `.dev/active/0050-desktop-packaging-tk-retirement/spec.md`, `.dev/active/0050-desktop-packaging-tk-retirement/user-story.md`
- Total AC items: 46 (23 spec, 23 user story)
- Checked off (delivered): 32 (16 spec, 16 user story)
- Remaining (unchecked): 14 (7 spec, 7 user story)
- Items remaining (each source): five CI-dependent criteria evaluated PASS and awaiting the S9 check-off ("The packaging smoke build succeeds in CI on `windows-latest`."; "`pyproject.toml` declares no console script ...; `poetry check --lock` passes in `quality-checks7 / Python 3.13 static`."; "The Electron main entry spawns the command returned by `resolveSidecarCommand` with `windowsHide: true` ..."; "`Desktop packaging smoke` passes on the branch head ...; and `Workflow lint` passes ..."; "`desktop-package-smoke` is listed in `needs` ... and `CI Required Gate` succeeds on the branch head."), and two pending-PR criteria ("`docs/README.md` records the Probe tab as an intended difference ...; the pull request body states the same."; "`pyinstaller` is in Poetry group `packaging` ... and the pull request body lists each with its reason.")

| Source File | Total AC | Checked (PASS) | Unchecked | Notes |
|-------------|----------|----------------|-----------|-------|
| `.dev/active/0050-desktop-packaging-tk-retirement/spec.md` | 23 | 16 | 7 | Checkbox-backed; 5 unchecked are PASS awaiting S9 check-off, 2 are pending-PR. |
| `.dev/active/0050-desktop-packaging-tk-retirement/user-story.md` | 23 | 16 | 7 | Checkbox-backed; same items. |
