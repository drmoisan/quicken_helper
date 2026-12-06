# Phase Gate P1 ([P1-T7])

Timestamp: 2026-12-05T14-25
Command: sh SCRATCH/issue-69-gate.sh <pytest union> --cov=quicken_helper.orders.adapters --cov-branch --cov-report=term-missing -- (no Jest union)
EXIT_CODE: 0
Output Summary: One clean pass. Black 335 files would be left unchanged; Ruff All checks passed!; Pyright 0 errors; npm format:check, lint, typecheck, and lint:arch exit 0 (lint:arch: no dependency violations found); contract suites: `tests/sidecar/test_sidecar_contract.py` 88 passed, `tests/desktop/contracts/protocol-v1.contract.test.ts` 1 suite, 7 tests passed; unit stage pytest 128 passed, 0 failed; unit stage Jest: no selected tests.

## Stages

| Stage | Command | Result |
|---|---|---|
| 1 Format (Python) | `poetry run black --check .` | 335 files would be left unchanged |
| 1 Format (TypeScript) | `npm run format:check` | exit 0 |
| 2 Lint (Python) | `poetry run ruff check --no-fix` | All checks passed! |
| 2 Lint (TypeScript) | `npm run lint` | exit 0 |
| 3 Type check (Python) | `poetry run pyright` | 0 errors, 0 warnings, 0 informations |
| 3 Type check (TypeScript) | `npm run typecheck` | exit 0 |
| 4 Architecture | `npm run lint:arch` | exit 0; no dependency violations found (69 modules, 200 dependencies cruised) |
| 6 Contract (Python) | `run-test-suite.sh pytest tests/sidecar/test_sidecar_contract.py` | 88 passed |
| 6 Contract (TypeScript) | `run-test-suite.sh jest tests/desktop/contracts/protocol-v1.contract.test.ts` | 1 suite, 7 tests passed |
| 5 Unit (pytest union) | `run-test-suite.sh pytest <union>` | 128 passed, 0 failed |
| 5 Unit (Jest union) | none | no selected tests |

## Union and Rule

Rule (`### Test Selections`): the union of the task-check selections of [P1-T1] to [P1-T6]; [P1-T4] selected no tests (no reader of `pyproject.toml` or `poetry.lock` under `tests/`). No TypeScript file changed in Phase 1, so the Jest union is empty.

- `tests/orders/adapters/receipts/test_receipt_amounts.py`
- `tests/orders/adapters/receipts/test_receipt_lines.py`
- `tests/orders/adapters/receipts/test_receipt_quantities.py`
- `tests/orders/adapters/receipts/test_receipt_reconcile.py`
- `tests/orders/adapters/receipts/test_receipt_parser.py`
- `tests/orders/adapters/receipts/test_receipt_pdf_text.py`
- `tests/orders/adapters/receipts/test_receipt_adapter.py`
- `tests/orders/adapters/test_not_imported.py`
- `tests/orders/adapters/test_adapters_source_scan.py`

## Informational Coverage (not a gate measure)

The unit run carried `--cov=quicken_helper.orders.adapters --cov-branch` for early visibility; the gate itself measures no coverage. Line/branch statements: `not_imported.py` 100%, `receipts/adapter.py` 97%, `amounts.py` 100%, `lines.py` 100%, `parser.py` 99%, `pdf_text.py` 100%, `quantities.py` 100%, `reconcile.py` 95%; package total 98%. Final per-file figures come from [P6-T1] and [P6-T3].

## Queue

The launcher waited for the machine test-suite lock held by another repository's suite; waits were retried and are queue timeouts, not failures.
