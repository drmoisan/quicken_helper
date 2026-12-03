# Parity Precondition (DPK-1)

Timestamp: 2026-12-03T12-06
Command: Read of .dev/active/0047-desktop-python-sidecar/spec.md, .dev/active/0048-desktop-convert-view/spec.md (`## Parity Table`), .dev/active/0049-desktop-merge-views/spec.md (`## Parity Table`), research section 3; ls and grep of the upstream paths below; grep of pyproject.toml for openpyxl; read of quicken_helper/sidecar/__main__.py
EXIT_CODE: 0
Output Summary: Every upstream contract path is present and every Tk behavior of research section 3 maps to a parity row or a recorded intended difference. No gap; no premise_falsified stop. openpyxl is ABSENT from pyproject.toml. quicken_helper/sidecar/__main__.py does NOT call configure_logging.

## Upstream Contracts

| Contract (decision) | Path checked | Present |
|---|---|---|
| Sidecar package, `python -m quicken_helper.sidecar` (D5) | `quicken_helper/sidecar/__main__.py` (`main`, `if __name__ == "__main__"` guard) | yes |
| Protocol schemas (D3) | `contracts/sidecar-protocol/v1/` (`envelope.schema.json`, `methods/system.handshake.schema.json`, `methods/system.shutdown.schema.json`, `examples/system.handshake.request.json`, `examples/system.shutdown.request.json`) | yes |
| Root toolchain (D6, D11) | `package.json`, `package-lock.json`, `run-jest.cjs`, `jest.config.cjs`, sources under `desktop/`, tests under `tests/desktop/` | yes |
| TypeScript CI job (D11) | `.github/workflows/ci.yml` job `typescript-checks` (name `desktop / TypeScript toolchain`, `windows-latest`), in `needs` of `full-run-marker` and `ci-required-gate` | yes |
| Electron main and sidecar lifecycle (D7, D8) | `desktop/main/index.ts` (spawn), `desktop/main/sidecar-lifecycle.ts`, `desktop/main/python-command.ts` (reads `QUICKEN_HELPER_PYTHON`) | yes |
| Convert and Merge views (D9) | `desktop/renderer/convert/`, `desktop/renderer/merge/`; parity tables in specs 0048 and 0049 | yes |

## Behavior Mapping

| Tk behavior (research section 3) | Spec file | Table row | Disposition |
|---|---|---|---|
| Empty-input guard of `validate_conversion_paths` (issue #28) | `.dev/active/0048-desktop-convert-view/spec.md` `## Parity Table` | "Path validation (`validate_conversion_paths`)" | intentional difference (exact Tk messages in `validateForm`; existence checked by the sidecar); AC "The empty-input guard reproduces the exact messages" checked in that spec |
| QIF parse statistics message on load | `.dev/active/0049-desktop-merge-views/spec.md` `## Parity Table` | "Load info text with parse stats and warnings" (`_m_load`) | same; Convert side: 0048 row "Parse statistics report" (intentional difference, inline text) |
| Apply-and-save with `apply_excel_splits(clear_top_category=True)` | 0049 `## Parity Table`; `.dev/active/0047-desktop-python-sidecar/spec.md` SD20 | "Apply Updates & Save" (`_m_apply_and_save`) -> `session.save`; SD20 `merged_qif` calls `match_excel.apply_excel_splits(session, clear_top_category=True)` (implemented in `quicken_helper/sidecar/context.py`) | same behavior; no "Done" dialog |
| Matched-only option | 0049 `## Parity Table`; 0047 SD20 | "\"Output Only Matched Items\" checkbox" -> `session.save` `only_matched` | same |
| Overwrite confirmation | 0049 `## Parity Table`; 0047 SD21 | "\"Confirm Overwrite\" dialog" -> native save dialog prompt and `overwrite: true` | intentional difference (MD9) |
| List export to text | 0049 `## Parity Table` | "Per-list \"Export…\"" (`_export_listbox`) | intentional difference: omitted, follow-up recorded (MD14) |
| "Why not" reason | 0049 `## Parity Table` | "\"Why not matched?\"" (`_m_why_not`) -> reason request (`explain_bank_index`) | same, disabled with follow-up if the upstream field is absent |
| `compute_category_sets` in sidecar `match.categories.run` | 0049 `## Parity Table`; 0047 SD13 | "Category sets from matched QIF and workbook" (`compute_category_sets`) -> `match.categories.run` sources | same row; SD13 builds QIF names from every loaded transaction |

## Additional Recorded Facts

- `openpyxl` in `pyproject.toml`: absent (grep finds no match; it appears in `poetry.lock` only inside the pandas `excel` and `all` extras lists). [P2-T3] adds it to the main dependencies.
- `configure_logging` in `quicken_helper/sidecar/__main__.py`: absent. The module configures a standard-error handler on the `quicken_helper.sidecar` logger only. [P1-T6] adds the call.
- Relative imports in `quicken_helper/sidecar/__main__.py`: none (all imports are absolute).
- Probe tab: no desktop row (DPK-6); recorded as an intended difference in [P2-T5].
