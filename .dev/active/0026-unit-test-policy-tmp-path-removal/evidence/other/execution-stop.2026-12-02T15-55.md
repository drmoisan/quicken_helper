# Execution Stop at [P3-T2] (issue #26)

Timestamp: 2026-12-02T15-55
Command: env -u VIRTUAL_ENV poetry run python SCRATCH/issue-26-ac-checks.py --task P3-T2
EXIT_CODE: 1
Output Summary: The acceptance condition of [P3-T2] ("C0 ... and C8 print PASS") cannot pass as written. C8 requires the source of `test_read_bytes_reads_exact_file_bytes` and `test_count_qif_transactions_counts_caret_lines` to contain the literal `cast(Path`. The repository Ruff configuration (`[tool.ruff.lint]` selects `TCH`) reports TC006 for any unquoted type expression in `typing.cast()`, so the unquoted form fails the Ruff stage of the same task check and of AC-10. The only Ruff-clean form is `cast("Path", stub)`, which C8 does not match. Per the plan's `## Stop Conditions` and the delegation instruction, execution stopped: [P3-T2] and every later task are unchecked.

## Observations

- Ruff probe: a copy of `tests/legacy/test_qdx_probe.py` with `cast("Path", ` replaced by `cast(Path, `, checked with `ruff check --no-fix --config pyproject.toml --select TC006`, reports `Found 10 errors.` (`SCRATCH/issue-26-ruff-probe.sh`). The same rule fired in [P1-T4] on `cast(Path, _StubPath())` and was resolved there with the quoted form (C4 does not assert the cast literal).
- Options outside the executor's authority: a `# noqa: TC006` (not pre-authorized; AC-10 forbids new suppressions), a per-file Ruff ignore (AC-8 forbids a `pyproject.toml` change), or a revision of the C8 literal to `cast("Path"` (plan change).
- State at stop: [P0-T1] to [P3-T1] are checked. The [P3-T2] edits are in the working tree and pass Black, Ruff, Pyright, and the selection (`20 passed`); all C0 lines and the other C8 lines pass.

## Required Plan Delta (for the planner)

- `### Check Elements`, C8: replace "the `read_bytes` and `count_qif_transactions` tests contain `cast(Path`" with "the `read_bytes` and `count_qif_transactions` tests contain `cast("Path"`" (Ruff TC006 requires the quoted type expression).
- [P3-T2] task text: replace "used through `cast(Path, stub)`" with "used through `cast("Path", stub)`".
- `## Execution Terms` or Spec reference (optional): spec `## Behavior` and research Q6 name `cast(Path, stub)`; the quoted form is the Ruff-compliant equivalent with the same runtime and type-checking meaning.

## Remaining Tasks (unchecked)

[P3-T2], [P3-T3], [P3-T4], [P4-T1], [P4-T2], [P4-T3], [P4-T4].
