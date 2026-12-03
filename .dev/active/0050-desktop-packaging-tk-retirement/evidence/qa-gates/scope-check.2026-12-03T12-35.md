# Scope Check

Timestamp: 2026-12-03T12-35
Command: sh SCRATCH/issue-50-p3t3.sh (AC-7 and AC-10 `git grep` as written and with `--untracked`; `git diff --name-status BASE`; `git status --porcelain --untracked-files=all`; logical line counts of tracked and new files under `quicken_helper/`, `tests/`, `desktop/`)
EXIT_CODE: 0
Output Summary: AC-7 search (`git grep -n -E "gui_viewers|tkinter" -- quicken_helper tests pyproject.toml config .github CLAUDE.md docs/README.md docs/developer-tooling.md`): exit 1, no match; with `--untracked`: exit 1, no match. AC-10 search (`git grep -n -E "fmt_excel_row|decode_best_effort|TextWidgetProtocol" -- quicken_helper tests`): exit 1, no match; with `--untracked`: exit 1, no match. Largest counted file: `tests/utilities/test_converters_scalar.py` 798 lines (unchanged from BASE); no counted file exceeds 800. BASE = 2afadf2ba22c49ede8871a1185ca5ade17ba4515.

## Changed Paths Outside FEATURE and .claude/agent-memory/

| Path | Status | Task |
|---|---|---|
| `quicken_helper/controllers/transaction_filters.py` | R from `gui_viewers/helpers.py` | [P1-T2] |
| `tests/controllers/test_transaction_filters.py` | A | [P1-T2] |
| `quicken_helper/controllers/conversion_pipeline.py` | M | [P1-T2] |
| `tests/controllers/test_conversion_pipeline_run.py`, `test_conversion_pipeline_properties.py` | M | [P1-T2] |
| `quicken_helper/utilities/csv_profiles.py` | R from `gui_viewers/csv_profiles.py` | [P1-T3] |
| `tests/utilities/test_csv_profiles.py` | R from `tests/gui_viewers/` | [P1-T3] |
| `quicken_helper/controllers/io_service.py` | M | [P1-T3] |
| `quicken_helper/gui_viewers/*` (10 files), `tests/gui_viewers/*` (12 files) | D | [P1-T5] |
| `quicken_helper/__init__.py`, `config/file-size-baseline.json`, `pyproject.toml` | M | [P1-T5] (pyproject also [P2-T3]) |
| `tests/sidecar/test_sidecar_convert_parity.py`, `tests/sidecar/test_sidecar_main.py` | M | [P1-T5] deletion references (`evidence/other/deviation-sidecar-test-references.2026-12-03T12-13.md`); `test_sidecar_main.py` also [P1-T6] |
| `quicken_helper/sidecar/__main__.py` | M | [P1-T6] (DPK-8) |
| `desktop/main/sidecar-command.ts`, `tests/desktop/main/sidecar-command.test.ts`, `jest.config.cjs` | A, A, M | [P2-T1] |
| `desktop/main/index.ts`, `desktop/main/python-command.ts`, `tests/desktop/main/index.test.ts` | M | [P2-T2] |
| `package.json`, `package-lock.json`, `poetry.lock`, `electron-builder.yml` | M, M, M, A | [P2-T3] |
| `.github/workflows/ci.yml` | M | [P2-T4] |
| `docs/README.md`, `docs/developer-tooling.md`, `CLAUDE.md`, `.dev/potential/2026-12-03-merge-tab-value-based-transaction-lookup.md` | M | [P2-T5] |

No other path changed. The two `tests/sidecar/` files are outside the plan's named file sets; their edits are mechanically required by the [P1-T5] deletion (a `gui_viewers` reference in a docstring and in the import-denial test) and are recorded in the deviation file above.

## Notes

- `git diff --name-status BASE -- docs/archive` and `git status --porcelain -- docs/archive`: empty. No root `README.md`.
- Build outputs of the local packaging verification are under the ignored `artifacts/desktop-build/` and do not appear in `git status`.
