# Preflight Fixes: Remediation Cycle 1 (#30)

Timestamp: 2026-12-02T19-32
Plan: .dev/active/0030-import-time-logging-configuration/remediation/2026-12-02T19-12/remediation-plan.md
Command: single-pass preflight (read-only probes under SCRATCH; no production or test file changed)
EXIT_CODE: 0
Output Summary: five trivial defects fixed in task text and preamble; no substantive defect; plan validator ok before and after the fixes.

## Fixes

1. `## Execution Terms` (Change type bullet) | literal form conflicting with Ruff | The prescribed `setattr(module, "<Name>", <class>)` form is reported by Ruff B010 (`Do not call setattr with a constant attribute value`), confirmed by a Ruff run on a SCRATCH probe file. Replaced with a `setattr(module, name, value)` loop over a name-to-value mapping or `vars(module)["<Name>"] = <class>`; both forms passed Ruff `--no-fix` and Pyright strict on the probe file. The no-suppression requirement is unchanged.
2. `[P1-T1]` | literal form conflicting with Pyright strict | Passing a `str` to `DataSession.load_qif(path: Path)` is a `reportArgumentType` error. The test text now passes the string as `cast("Path", <str>)`; the asserted coercion is unchanged.
3. `[P3-T1]` | isolation detail inconsistent with the Pre-Mortem claim | A fresh `importlib.import_module` rebinds the parent package attribute (`quicken_helper.gui_viewers.merge_tab` / `probe_tab`), which `monkeypatch.setitem` and `monkeypatch.delitem` do not restore. The helper text now records that attribute with `monkeypatch.setattr` so teardown restores it, as the `Test isolation` bullet states.
4. `[P5-T2]` | stale diff anchor | `git diff --name-only BASE` also lists the branch's earlier commits (for example `quicken_helper/gui_viewers/merge_tab.py`, `CLAUDE.md`, `.github/workflows/ci.yml`), so the "exactly these test files, no path under `quicken_helper/`" condition could not pass. The anchor is now `HEAD`, the cycle-start commit (the executor does not commit); the asserted cycle scope is unchanged. `git status --porcelain` remains the companion for created files.
5. `[P5-T2]` | count typo | The plan creates seven files (six test modules and `tests/gui_viewers/headless_tk.py`), not six; the acceptance text now names seven and identifies the helper.

## Verification Notes (no change required)

- `artifacts/python/coverage.json` counts match `### Target Files` (29/52 and 0/4; 38/269 and 0/112; 287/490 and 36/118; 23/130 and 0/22); repository totals 2880/4376 lines and 605/1354 branches. `artifacts/test-execution/run-scope.pytest.json` records scope `full` ending after the `final-qc-pytest.2026-12-02T19-01.md` stamp, so `[P0-T4]` takes the `--save` route.
- A SCRATCH probe that drives `QifFileParserEmitter` through the inputs named in `[P2-T1]` and `[P2-T2]` reached 243/269 lines of `qif_file_parser_emitter.py` (target 173) and confirmed each named behavior (split without amount and unknown cleared character raise `ValueError`; list-only Tag and Category parse; multi-account assignment).
- A SCRATCH probe imported the real `merge_tab` and `probe_tab`, installed stub `tkinter` modules, re-imported both, and constructed `MergeTab` and `ProbeTab` without a display, confirming the `[P3-T1]` approach.
