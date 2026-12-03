# Code Review: Desktop Packaging and Tk Retirement (#50)

---

**Review Date:** 2026-12-03
**Reviewer:** feature-review agent
**Feature Folder:** `.dev/active/0050-desktop-packaging-tk-retirement`
**Feature Folder Selection Rule:** The folder named in the delegation and matching the branch issue number 50.
**Base Branch:** `origin/epic/gui-modernization-integration` (merge base `2afadf2ba22c49ede8871a1185ca5ade17ba4515`)
**Head Branch:** `feature/desktop-packaging-tk-retirement-50` (reviewed head `7f3ff41acda521b601881b5eb839e4bf7b52c0ee`; pushed, no pull request yet)
**Review Type:** Re-review after `AWAITING_CI` (previous review `code-review.2026-12-03T12-44.md` at `dad1709`)

---

## Executive Summary

The review covers the full diff `2afadf2..7f3ff41` (96 paths). The code, tests, workflow, and configuration are identical to the previously reviewed head `dad1709`: the two later commits add the previous review records, one agent-memory update, and the CI-run record `evidence/qa-gates/ci-run.2026-12-03T12-52.md` (verified with `git diff --name-status dad1709..HEAD` and `git diff --quiet dad1709 375d0dd -- .github desktop quicken_helper tests package.json pyproject.toml electron-builder.yml jest.config.cjs config`). The detailed findings of the previous review therefore still apply, and this review re-states them against the new head.

New evidence: workflow `CI` run 47109545499 (`workflow_dispatch`, head `375d0dd`, the parent of the reviewed head) completed with conclusion `success`. The reviewer confirmed with `gh run view` that all seven jobs succeeded, and that every step of `Desktop packaging smoke` (`Install Python dependencies`, `Install Node dependencies`, `Build the desktop package`, `Handshake with the frozen sidecar`, `Require the packaged sidecar executable`) and the step `Enforce Python coverage thresholds` succeeded. The smoke job runs on `windows-latest`.

**What changed (unchanged since the previous review):**
- Tk retirement: `quicken_helper/gui_viewers/` (10 modules) and `tests/gui_viewers/` (12 files) deleted; filters moved to `controllers/transaction_filters.py`, CSV writers to `utilities/csv_profiles.py`; importers and monkeypatch targets updated; `config/file-size-baseline.json` emptied.
- Packaging: `electron-builder.yml`; npm scripts `package:sidecar`, `package:desktop`, `package`; `pyinstaller` in optional Poetry group `packaging`; `openpyxl` in main dependencies; `electron-builder` in npm dev dependencies.
- Shell: pure `resolveSidecarCommand` in `desktop/main/sidecar-command.ts`; `index.ts` resolves the packaged executable, sets `QUICKEN_HELPER_LOG_DIR`, spawns hidden.
- Sidecar: `main()` calls `configure_logging()` before serving.
- CI: job `desktop-package-smoke` required by `CI full run` and `CI Required Gate`.

**Top 3 risks:**
1. `desktop/main/python-command.ts` keeps an exported `resolveSidecarCommand` that no production module calls, alongside the new export of the same name in `sidecar-command.ts` (Medium).
2. `electron-builder` adds a high-severity `npm audit` finding (`tar` 7.5.24, build-time transitive) (Medium).
3. The green run is a `workflow_dispatch` run on the parent head; the pull-request run on the final head is still to be confirmed at S9 (process item, not a finding).

**PR readiness recommendation:** **Ready** — open the pull request with the text of `pr-statements.2026-12-03T12-37.md`.

---

## Findings Table

| Severity | File | Location | Finding | Recommendation | Rationale | Evidence |
|---|---|---|---|---|---|---|
| Medium | `desktop/main/python-command.ts` | `resolveSidecarCommand` (lines 32-48), `sidecar_not_packaged` branch | After the wiring change, no production module calls `python-command.ts` `resolveSidecarCommand`; only `tests/desktop/main/python-command.test.ts` does. Two exported functions named `resolveSidecarCommand` exist in `desktop/main/`, and the unused one answers `sidecar_not_packaged` for packaged mode, which contradicts the shipped behavior. Its tests keep it at 100% coverage. | In a follow-up, remove the unused `resolveSidecarCommand` and its tests from `python-command.ts` (keep `resolveInterpreter`), or rename it so one name has one meaning. | One source of truth for sidecar command resolution; avoids an import of the wrong function. | Production imports only from `./sidecar-command`; `deviation-resolver-module.2026-12-03T12-20.md` |
| Medium | `package-lock.json` | `electron-builder` 26.18.0 transitive tree | `npm audit` reports 24 findings (23 moderate, 1 high) against 18 moderate at the merge base; the high finding is `tar` 7.5.24 via `app-builder-lib`, used only at build time. | State the finding in the pull request body (drafted in `pr-statements.2026-12-03T12-37.md`) and let the grouped Dependabot update raise `electron-builder` when a fixed `tar` is available. | Build-host-only dependency; not shipped in the packaged application. | `task-check.P2-T3.2026-12-03T12-27.md` `## Observation` |
| Low | `tests/sidecar/test_sidecar_main.py` | `DENIED_MODULES`; `test_sidecar_modules_import_no_network_or_schema_module` | `tkinter` was removed from the sidecar import guard so that the AC-7 `git grep` over `tests` returns no match. The guard no longer detects a GUI-toolkit import in the sidecar package. | Optional: express the denied name without the literal so the guard is kept, or record the trade-off in the test docstring. | A test is a continuous check; a one-time search is not. | `deviation-sidecar-test-references.2026-12-03T12-13.md` |
| Low | `desktop/main/index.ts` | `sidecarEnv` (line 39), `resolveLaunchCommand`, `spawn` adapter | The resolved environment passes from `resolveCommand` to `spawn` through module-level mutable state, because the upstream `SpawnOptions` port has no `env` field and DPK-8 limits edits to upstream files. The two calls are sequential inside `SidecarLifecycle`. | Optional follow-up: add `env` to `SpawnOptions` in `ports.ts`. | Removes hidden coupling between two callbacks. | `desktop/main/ports.ts` lines 60-64 |
| Low | `desktop/main/index.ts` | `resolveLaunchCommand` options | DPK-8 permits only the resolver call and `windowsHide: true`; the change also sets `cwd` to `process.resourcesPath` when packaged and passes the resolved `env`. Both are needed, tested, and listed in `pr-statements.2026-12-03T12-37.md`. | State the two additions in the pull request body, as drafted. | Transparency for an edit to an upstream-owned file. | `index.test.ts` `packaged mode spawns the resolved sidecar hidden` |
| Info | `quicken_helper/utilities/csv_profiles.py` | `write_csv_quicken_mac` `except Exception`; unannotated return types | Pre-existing code moved unchanged per DPK-5; Ruff and Pyright strict pass. | Optional follow-up: narrow to `ValueError` and annotate `-> None`. | Not introduced by this branch. | `git diff -M` R097 |
| Info | `desktop/renderer/merge/useSidecarTask.ts` | — | FU-2 (task resolution after a sidecar restart) from the #49 review is outside the #50 spec and remains open. | Keep FU-2 scheduled. | Carried forward for visibility. | `.dev/active/0049-desktop-merge-views/code-review.2026-12-03T11-37.md` |
| Info | `evidence/qa-gates/final-qc-pytest.2026-12-03T12-33.md` | `## Test Count Change` | The drop from 1465 to 1323 tests is consistent with the deletion but not reconciled to an exact count; no test file outside `tests/gui_viewers/` was deleted. | None. | Audit completeness. | `git diff --name-status 2afadf2..HEAD -- tests` |
| Info | `evidence/qa-gates/ci-run.2026-12-03T12-52.md` | Head SHA | The green run is on `375d0dd`, the parent of the reviewed head; the only later change is that record. The S9 gate confirms the pull-request run on the final head. | None. | Explains why the run satisfies `modified-workflow-needs-green-run` for this head. | `git diff --name-status 375d0dd..HEAD` |

---

## Detailed Review Notes

### Previous blocking item

- `modified-workflow-needs-green-run` (`awaiting_ci`): closed. Run 47109545499 exercised the modified workflow on code identical to the reviewed head, and `Desktop packaging smoke`, `Workflow lint`, `CI full run`, and `CI Required Gate` succeeded. The PyInstaller hidden imports, the `--only main,packaging` install of the optional group, and the electron-builder download, which the previous review listed as verified only locally, are now verified in CI on `windows-latest`.

### Resolver and wiring (DPK-8, DPK-9)

- `resolveSidecarCommand` matches the DPK-9 signature; packaged mode returns `resources/sidecar/quicken-helper-sidecar.exe` with `QUICKEN_HELPER_LOG_DIR` defaulted and overridable; development mode uses the trimmed override or `defaultPython`. No Electron import.
- `index.ts` passes `resolveInterpreter` as `defaultPython`, so development behavior is preserved.

### Packaging configuration

- `electron-builder.yml` limits `files` to `dist/desktop/**/*` and `dist/renderer/**/*`; `extraResources` maps the PyInstaller one-folder output to `resources/sidecar`; `win.target: dir`; no signing.
- `pyinstaller` is in an optional group, so the default install and the test jobs do not install it.

### CI job

- Pins reuse the existing SHAs; the handshake step sets `shell: pwsh`; the final presence step uses the workflow default `bash`. All steps succeeded in run 47109545499.

---

## File Size Advisory

No changed covered file is at or above 700 logical lines; the largest is `tests/controllers/test_conversion_pipeline_run.py` at 501 and the largest production file `quicken_helper/controllers/conversion_pipeline.py` at 391. No covered file changed after the previous review. No Warning row applies. `config/file-size-baseline.json` changed only by removing the two entries of deleted files.

---

## Verdict

No blocking finding. Two Medium, three Low, and four Info notes are non-blocking. Recommendation: open the pull request, confirm the pull-request CI run at S9, and schedule the Medium resolver cleanup as a follow-up.
