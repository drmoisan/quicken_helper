# pypdf Premises ([P1-T4])

Timestamp: 2026-12-05T14-13
Command: poetry lock; poetry install; poetry check --lock; poetry run python SCRATCH/issue-69-pypdf-probe.py
EXIT_CODE: 0
Output Summary: `pypdf` 7.2.0 locked (constraint `^7.2.0` under `[tool.poetry.dependencies]`); licence BSD-3-Clause; `extract_text` accepts `extraction_mode="layout"`; `PdfWriter` writes a page with a text layer (standard Type1 font, no font file) and an encrypted file to `io.BytesIO`. `poetry check --lock` exit 0.

## Facts

| Fact | Result |
|---|---|
| Locked version | `pypdf` 7.2.0 (the lock diff against BASE adds only the `pypdf` package entry; no other package version changes) |
| Licence field | package metadata `License-Expression: BSD-3-Clause` |
| Layout extraction mode | `PageObject.extract_text` has the parameter `extraction_mode`; `extract_text(extraction_mode="layout")` returned `'EXAMPLE MARKET'` for the probe page |
| In-memory writing without a font file | yes: a page whose content stream draws `(EXAMPLE MARKET) Tj` with the standard `/Helvetica` Type1 font was written to `io.BytesIO` and read back as `'EXAMPLE MARKET'`; a blank page encrypted with `encrypt("synthetic-password")` was written to `io.BytesIO` and read back with `is_encrypted` true. [P1-T5] therefore builds its PDF bytes with `PdfWriter` in the test module. |
| Library error base class | bytes that are not a PDF raise `PdfStreamError`, a subclass of `PdfReadError` and `PyPdfError` (`pypdf.errors`) |

## Scope Check

- `git diff --name-status BASE -- pyproject.toml poetry.lock`: `M poetry.lock`, `M pyproject.toml`.
- `git status --porcelain`: the other changed paths are under `FEATURE`, `quicken_helper/orders/adapters/`, and `tests/orders/adapters/` (earlier tasks); this task changed no other path.
- `Desktop packaging smoke` on the epic integration pull request: (pending integration CI).
