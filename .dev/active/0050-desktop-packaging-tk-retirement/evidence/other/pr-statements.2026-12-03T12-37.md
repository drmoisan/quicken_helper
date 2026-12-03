# Pull Request Statements (issue #50)

Timestamp: 2026-12-03T12-37
Command: compiled from spec `## Dependencies`, DPK-6, DPK-8, and the task checks of [P1-T1] to [P3-T3]
EXIT_CODE: 0
Output Summary: Text for the pull request body: added dependencies with reasons, the Probe intended difference, the DPK-8 edits to upstream-owned files, the recorded deviations, and the CI evidence that is pending.

## Added Dependencies

- `pyinstaller` `^6.22.3` (development, new optional Poetry group `packaging`, with the marker `python = ">=3.12,<3.16"` because PyInstaller 6.22.3 declares `<3.16`): freezes the sidecar into a one-folder Windows build (D12). Installed only by the packaging job (`poetry install --only main,packaging`), so the test jobs do not grow.
- `electron-builder` `^26.18.0` (npm `devDependencies`): packages the Electron shell for Windows with the unpacked-directory target and the sidecar as an extra resource (D12).
- `openpyxl` `^3.1.5` (runtime, main dependencies; it was absent from `pyproject.toml` at execution time): `excel_io.read_excel_df` and `CategoryMatchSession.apply_to_excel` need an Excel engine for `.xlsx`, and the frozen build bundles only declared packages.

No already-locked Poetry version changed (lock comparison: 9 packages added, 0 changed, 0 removed). After `electron-builder` was added, `npm audit` reports 24 findings (23 moderate, 1 high) against 18 moderate at BASE; the high finding is `tar` 7.5.24, a build-time transitive dependency of `electron-builder`.

## Probe Tab: Intended Difference

The Tk Probe tab has no desktop view. This is an intended difference: the epic scope names Convert and Merge only, the sidecar protocol defines no probe method, and the probe is a diagnostic. The command-line tool remains: `python -m quicken_helper.legacy.qdx_probe --qdx <file> [--data_model <qif>] [--out <path>]`. `docs/README.md` records the same (`### QDX Probe`).

## Edits to Upstream-Owned Files (DPK-8)

- `quicken_helper/sidecar/__main__.py`: `main()` calls `configure_logging()` before serving.
- `desktop/main/index.ts`: the sidecar command comes from `resolveSidecarCommand` of the new `desktop/main/sidecar-command.ts`; the spawn passes the resolved environment and keeps `windowsHide: true`; the working directory is the resources folder when packaged.
- `desktop/main/python-command.ts`: `resolveInterpreter` exported (no logic change) to supply the development default interpreter.
- `tests/sidecar/test_sidecar_main.py`, `tests/sidecar/test_sidecar_convert_parity.py`: references to the deleted `gui_viewers` package and `tkinter` removed (see `evidence/other/deviation-sidecar-test-references.2026-12-03T12-13.md`); a logging-order test was added.

## Recorded Deviations

- `evidence/other/deviation-merged-tree.2026-12-03T12-06.md`
- `evidence/other/deviation-sidecar-test-references.2026-12-03T12-13.md`
- `evidence/other/deviation-resolver-module.2026-12-03T12-20.md`

## CI Evidence Pending

AC-3, AC-17, and AC-18 depend on the CI run of the branch head (`Desktop packaging smoke`, `Workflow lint`, `CI Required Gate`). The orchestrator records the `ci-run` artifact. The packaging build and the handshake step passed locally (see `evidence/other/task-check.P2-T3.2026-12-03T12-27.md` and `task-check.P2-T4.2026-12-03T12-29.md`).
