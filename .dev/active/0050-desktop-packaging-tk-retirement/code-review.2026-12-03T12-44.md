# Code Review: Desktop Packaging and Tk Retirement (#50)

---

**Review Date:** 2026-12-03
**Reviewer:** feature-review agent
**Feature Folder:** `.dev/active/0050-desktop-packaging-tk-retirement`
**Feature Folder Selection Rule:** The folder named in the delegation and matching the branch issue number 50.
**Base Branch:** `origin/epic/gui-modernization-integration` (merge base `2afadf2ba22c49ede8871a1185ca5ade17ba4515`)
**Head Branch:** `feature/desktop-packaging-tk-retirement-50` (reviewed head `dad1709142f088e867a38de1f99d05926e4bcf16`; pushed, no pull request yet)
**Review Type:** Initial review (pre-PR)

---

## Executive Summary

The review covers the full diff `2afadf2..dad1709` (90 paths). Evidence reviewed: every added or modified production file in full (`desktop/main/sidecar-command.ts`, `desktop/main/index.ts`, `desktop/main/python-command.ts`, `quicken_helper/sidecar/__main__.py`, `conversion_pipeline.py`, `io_service.py`, the two relocated modules), the added and modified tests, `electron-builder.yml`, the `package.json` scripts, the `pyproject.toml` changes, the new CI job, the documentation changes, the final-QC and task-check records, the three deviation records, `artifacts/python/coverage.json` and `artifacts/typescript/coverage/coverage-summary.json`, and `artifacts/pr_context.summary.txt` (generated 2026-12-03 12:41:27 UTC at the reviewed head).

**What changed:**
- Tk retirement: `quicken_helper/gui_viewers/` (10 modules) and `tests/gui_viewers/` (12 files) deleted; filters moved to `controllers/transaction_filters.py`, CSV writers to `utilities/csv_profiles.py`; importers and monkeypatch targets updated; `config/file-size-baseline.json` emptied; the `probe_tab.py` Ruff ignore removed.
- Packaging: `electron-builder.yml`; npm scripts `package:sidecar` (PyInstaller CLI of DPK-10), `package:desktop`, `package`; `pyinstaller` in optional Poetry group `packaging`; `openpyxl` in main dependencies; `electron-builder` in npm dev dependencies.
- Shell: pure `resolveSidecarCommand` in `desktop/main/sidecar-command.ts`; `index.ts` resolves the packaged executable, sets `QUICKEN_HELPER_LOG_DIR` from `app.getPath("logs")`, spawns hidden with the resolved env and the resources folder as `cwd` when packaged.
- Sidecar: `main()` calls `configure_logging()` before serving.
- CI: job `desktop-package-smoke` (`Desktop packaging smoke`) with a frozen-sidecar handshake and a packaged-executable check, required by `CI full run` and `CI Required Gate`.

**Top 3 risks:**
1. The packaging job has not run in CI. PyInstaller hidden imports, electron-builder downloads, and the `--only main,packaging` install of an optional group are verified only by a local build (`task-check.P2-T3`, `task-check.P2-T4`). This is the blocking `awaiting_ci` item.
2. `desktop/main/python-command.ts` keeps an exported `resolveSidecarCommand` that no production module calls, alongside the new export of the same name in `sidecar-command.ts` (Medium).
3. `electron-builder` adds a high-severity `npm audit` finding (`tar` 7.5.24, build-time transitive) (Medium).

**PR readiness recommendation:** **Not ready until CI** — no code change is required; open the pull request and confirm the CI green gate, including `Desktop packaging smoke`.

---

## Findings Table

| Severity | File | Location | Finding | Recommendation | Rationale | Evidence |
|---|---|---|---|---|---|---|
| Blocker | `.github/workflows/ci.yml` | job `desktop-package-smoke`; `needs` of `full-run-marker` and `ci-required-gate` | Rule `modified-workflow-needs-green-run`: the branch modifies the workflow and no run of workflow `CI` exists for the head or any predecessor head. Classified `awaiting_ci`. | Open the pull request and wait for workflow `CI`; the S9 CI green gate confirms success on the final head. | A new required job can block every later merge into the integration branch if it fails in CI. | `gh run list --branch feature/desktop-packaging-tk-retirement-50`: empty; `pr_context.summary.txt` "CI status (HEAD): not available" |
| Medium | `desktop/main/python-command.ts` | `resolveSidecarCommand` (lines 32-48), `sidecar_not_packaged` branch | After the wiring change, no production module calls `python-command.ts` `resolveSidecarCommand`; only `tests/desktop/main/python-command.test.ts` does. Two exported functions named `resolveSidecarCommand` now exist in `desktop/main/`, and the unused one answers `sidecar_not_packaged` for packaged mode, which contradicts the shipped behavior. Its tests keep it at 100% coverage, so the coverage figure includes unreachable production code. | In a follow-up, remove the unused `resolveSidecarCommand` and its tests from `python-command.ts` (keep `resolveInterpreter`), or rename the remaining module function so one name has one meaning. | One source of truth for sidecar command resolution; avoids an import of the wrong function. | Grep of `desktop/` for `resolveSidecarCommand`: production imports only from `./sidecar-command`; `deviation-resolver-module.2026-12-03T12-20.md` records the choice |
| Medium | `package-lock.json` | `electron-builder` 26.18.0 transitive tree | `npm audit` reports 24 findings (23 moderate, 1 high) against 18 moderate at the merge base; the high finding is `tar` 7.5.24 via `app-builder-lib`, used only at build time. No `npm audit` job exists in CI. | State the finding in the pull request body (already drafted in `pr-statements.2026-12-03T12-37.md`) and let the grouped Dependabot update raise `electron-builder` when a fixed `tar` is available. | The dependency runs on the build host only, not in the packaged application, which limits exposure. | `task-check.P2-T3.2026-12-03T12-27.md` `## Observation` |
| Low | `tests/sidecar/test_sidecar_main.py` | `DENIED_MODULES`; `test_sidecar_modules_import_no_network_or_schema_module` | `tkinter` was removed from the sidecar import guard so that the AC-7 `git grep` over `tests` returns no match. The guard no longer detects a GUI-toolkit import in the sidecar package. The repository-wide AC-1 search covers `quicken_helper/` only when it is run. | Optional: express the denied name without the literal (for example a constructed string) so the guard is kept, or record the trade-off in the test docstring. | The sidecar must not import a GUI toolkit; a test is a continuous check, a one-time search is not. | `deviation-sidecar-test-references.2026-12-03T12-13.md` |
| Low | `desktop/main/index.ts` | `sidecarEnv` (line 39), `resolveLaunchCommand`, `spawn` adapter | The resolved environment is passed from `resolveCommand` to `spawn` through module-level mutable state, because the upstream `SpawnOptions` port has no `env` field and DPK-8 limits edits to upstream files. The two calls are sequential inside `SidecarLifecycle`, so the value is consistent. | Optional follow-up: add `env` to `SpawnOptions` in `ports.ts` and carry it in the resolution. | Removes hidden coupling between two callbacks. | Code read; `desktop/main/ports.ts` lines 60-64 |
| Low | `desktop/main/index.ts` | `resolveLaunchCommand` options | DPK-8 permits only obtaining the command from `resolveSidecarCommand` and `windowsHide: true`. The change also sets `cwd` to `process.resourcesPath` when packaged and passes the resolved `env`. Both are needed (the application path is an archive when packaged; the log directory reaches the child only through env) and both are tested and listed in `pr-statements.2026-12-03T12-37.md`. | None beyond stating the two additions in the pull request body, as drafted. | Transparency for an edit to an upstream-owned file. | `index.test.ts` `packaged mode spawns the resolved sidecar hidden` |
| Info | `quicken_helper/utilities/csv_profiles.py` | `write_csv_quicken_mac` `except Exception`; unannotated return types | Pre-existing code moved unchanged per DPK-5; Ruff and Pyright strict pass. | Optional follow-up: narrow to `ValueError` and annotate `-> None`. | Not introduced by this branch. | `git diff -M` shows R097 with only the path comment changed |
| Info | `desktop/renderer/merge/useSidecarTask.ts` | — | The #49 review recommended addressing FU-2 (task resolution after a sidecar restart) before this packaging child. It is outside the #50 spec and remains open. | Keep FU-2 scheduled. | Carried forward for visibility. | `.dev/active/0049-desktop-merge-views/code-review.2026-12-03T11-37.md` |
| Info | `.dev/active/0050-desktop-packaging-tk-retirement/evidence/qa-gates/final-qc-pytest.2026-12-03T12-33.md` | `## Test Count Change` | The drop from 1465 to 1323 tests (net 142) is consistent with the deletion but is not reconciled to an exact collected count, because the deleted folder cannot be collected after its production modules were removed. The reviewer did not reconstruct the count. The diff confirms that no test file outside `tests/gui_viewers/` was deleted. | None. | Recorded for audit completeness. | `git diff --name-status 2afadf2..HEAD -- tests` |
| Info | `.github/workflows/ci.yml` | handshake step | The step converts each output line with `ConvertFrom-Json`; a non-JSON stdout line would fail the step. `main()` redirects `sys.stdout` to stderr, so stdout carries only protocol frames. | None. | Confirms the step is not fragile to log output. | `quicken_helper/sidecar/__main__.py` `sys.stdout = sys.stderr` |

---

## Detailed Review Notes

### Resolver and wiring (DPK-8, DPK-9)

- `resolveSidecarCommand` matches the DPK-9 signature. Packaged: `path.win32.join(resourcesPath, "sidecar", "quicken-helper-sidecar.exe")`, no arguments, `QUICKEN_HELPER_LOG_DIR` defaulted and overridable (inherited entries spread last). Development: trimmed override or `defaultPython`, `-m quicken_helper.sidecar`. Undefined entries are dropped; input is not mutated. No Electron import.
- The blank-value refinement (whitespace treated as unset) matches the existing `python-command.ts` behavior and is recorded.
- `index.ts` passes `resolveInterpreter` (the `.venv` lookup) as `defaultPython`, so the development behavior of the shell child is preserved.

### Packaging configuration

- `electron-builder.yml`: `files` limited to `dist/desktop/**/*` and `dist/renderer/**/*`; `package.json` `main` is `dist/desktop/main.cjs`, inside that set. `extraResources` maps the PyInstaller one-folder output to `resources/sidecar`. `win.target: dir`; no signing.
- `package:sidecar` matches the DPK-10 argument list exactly, including `--hidden-import openpyxl`.
- `pyinstaller` is in an optional group with a Python marker, so the default `poetry install` and the test jobs do not install it.

### CI job

- Pins reuse the existing `checkout`, `setup-python`, and `setup-node` SHAs. The workflow default shell is `bash`, so the final presence step is valid bash; the handshake step sets `shell: pwsh` explicitly. Every exit path is explicit.
- The handshake reads the committed protocol examples, so it stays aligned with `contracts/sidecar-protocol/v1/`.

### Typed-Python review

- `ConfigureLoggingRecorder` is typed (`__call__(**kwargs: object) -> Path`), and the autouse fixture patches both the entry attribute and the source module attribute, so `runpy`-based tests also avoid a real log file.
- `conversion_pipeline.py` keeps module-attribute calls (`transaction_filters.filter_date_range`), so `monkeypatch` on the source module still takes effect; the updated run test fails if the old module is called.
- `io_service.py` import order changed only through the moved module; Ruff isort passes.

---

## File Size Advisory

No changed covered file is at or above 700 logical lines; the largest is `tests/controllers/test_conversion_pipeline_run.py` at 501 and the largest production file `quicken_helper/controllers/conversion_pipeline.py` at 391. No Warning row applies. `config/file-size-baseline.json` changed only by removing the two entries of deleted files.

---

## Verdict

One blocking finding, classified `awaiting_ci` (`modified-workflow-needs-green-run`); no code change is required for it. Two Medium, three Low, and four Info notes are non-blocking. Recommendation: open the pull request, confirm the CI green gate (including `Desktop packaging smoke`), and schedule the Medium resolver cleanup as a follow-up.
