# Acceptance-criteria check-off (issue 73)

Timestamp: 2026-12-07T13-14
Command: `gh run view 47612043001 --json conclusion,headSha,status,workflowName,event`; `gh pr checks 71`; reads of spec.md, user-story.md, committed evidence, and code and tests on `origin/main` for features 63, 65, 66, 67, 68, 69, 70
EXIT_CODE: 0
Output Summary: 34 lines decided: 16 checked with cited evidence, 18 left unchecked (15 non-criteria, 1 criterion unsupported by CI evidence, 2 pull-request-body items with no pull request). CI run 47612043001 (workflow `CI`, head of integration pull request 71) concluded success with nine checks passing. The closing section holds the totals.

Rules applied: a line changes from `- [ ]` to `- [x]` only when evidence that was inspected supports the criterion; the criterion text is unchanged; a generic Definition of Done statement or a seeded test-condition list item is classified as a non-criterion and left unchanged, while a Definition of Done item that names a CI job or CI environment result is treated as a criterion; an unsupported criterion stays unchecked with the reason. No `issue.md` of a child folder was edited.

## CI evidence

Section name used by every decision below: `CI evidence`.

- Run 47612043001: workflow `CI`, event `pull_request`, status `completed`, conclusion `success`, head 49fba672262ff91e17aa9534a8061e5e72d545d1 (the head of integration pull request 71, merged into `main` as b363c6d, an ancestor of `origin/main`).
- Pull request 71 base is `main`; the run covers the integration of all eight epic children (63, 64, 65, 66, 67, 68, 69, 70).

| Check (workflow `CI`) | Conclusion |
|---|---|
| Workflow lint | pass |
| quality-checks7 / Python 3.13 static | pass |
| quality-checks7 / Code Quality & Tests (3.13) | pass |
| desktop / TypeScript toolchain | pass |
| Desktop packaging smoke | pass |
| Privacy scan | pass |
| Postgres integration (Linux) | pass |
| CI full run | pass |
| CI Required Gate | pass |

## Feature 63 - storage-settings-foundation

Folder `.dev/active/0063-storage-settings-foundation`. Existing in-folder evidence: `evidence/other/ac-verification.2026-12-04T22-47.md` (cycle 1; AC23, AC29, US2, US13 pending the integration CI run) and `evidence/qa-gates/local-final-qc.2026-12-04T23-00.md`. The remaining checked criteria were already checked by the feature.

| File | Criterion text (abbreviated) | Classification | Decision | Evidence or reason |
|---|---|---|---|---|
| spec.md | AC23: `tests/storage/test_storage_postgres_integration.py` is marked `integration`, skips when the URL is unset, exercises migrations, decimal round trip, upsert, identity, passes in `postgres-integration` on the PR head | criterion | checked | The file sets `pytestmark = pytest.mark.integration` and skips at module level with a reason when `QUICKEN_HELPER_TEST_POSTGRES_URL` is unset; tests `test_postgres_migrations_apply_once`, `test_postgres_exact_decimal_round_trip`, `test_postgres_upsert_inserts_and_updates`, `test_postgres_identity_adopted_then_mismatch`; `.github/workflows/ci.yml` job `postgres-integration` runs `pytest -m integration tests/storage` against a `postgres:16` service; CI evidence section: `Postgres integration (Linux)` pass at head 49fba67 |
| spec.md | AC29: `GitRepositoryReader` and `default_runner` pass the pinned argument lists and the `-c core.quotePath=true` prefix, and `Privacy scan` passes on the branch | criterion | checked | `tests/scripts/privacy/test_privacy_sources.py`: `test_reader_passes_exact_git_arguments` (staged_changes, range_changes, commits, tracked_paths, read_blob with the pinned lists) and `test_default_runner_success` (argv with `-c core.quotePath=true`); `quality-checks7 / Code Quality & Tests (3.13)` pass and `Privacy scan` pass in the CI evidence section |
| spec.md | Definition of Done: Behavior matches acceptance criteria in all documented environments | non-criterion (Definition of Done item) | unchanged | not an acceptance criterion; left as written |
| spec.md | Definition of Done: Telemetry/logging added or updated (if applicable) | non-criterion (Definition of Done item) | unchanged | not an acceptance criterion; left as written |
| spec.md | Seeded test condition: Integration scenarios: Postgres engine against a real Postgres 16 (integration lane) | non-criterion (test-condition list item) | unchanged | not an acceptance criterion; the corresponding criterion is AC23 (checked above) |
| user-story.md | US2: every stored amount reads back as an exact `Decimal` on SQLite and Postgres; rounding or binary float input is rejected | criterion | checked | `tests/storage/test_storage_types.py`: `test_exact_decimal_round_trips_on_sqlite`, `test_exact_decimal_rejects_non_decimal_types`, `test_exact_decimal_rejects_invalid_values`; Postgres leg `test_postgres_exact_decimal_round_trip` in `tests/storage/test_storage_postgres_integration.py`; `Postgres integration (Linux)` pass (CI evidence section) |
| user-story.md | US13: Postgres-specific behavior is verified by integration-marked tests in a Linux CI job; unit tests use in-memory SQLite and fakes | criterion | checked | `.github/workflows/ci.yml` job `postgres-integration` (`ubuntu-latest`, `postgres:16` service); `Postgres integration (Linux)` pass and `quality-checks7 / Code Quality & Tests (3.13)` pass (CI evidence section); spec AC30 (no temporary files, network, Docker, or vault in unit tests) is already checked |

## Feature 65 - amazon-export-adapter

Folder `.dev/active/0065-amazon-export-adapter`. Existing in-folder evidence: `evidence/qa-gates/local-qc-gate.2026-12-06T00-27.md` (TypeScript format, lint, typecheck, `lint:arch`, `build:renderer` exit 0; Jest 770 tests pass; Python final QA of 2026-12-05 stands; re-audit PASS; the toolchain criterion stayed pending integration CI).

| File | Criterion text (abbreviated) | Classification | Decision | Evidence or reason |
|---|---|---|---|---|
| spec.md | The Python toolchain (Black, Ruff, Pyright strict) and the TypeScript toolchain pass, and the `Privacy scan` over the branch is green with only synthetic content | criterion | checked | CI evidence section: `quality-checks7 / Python 3.13 static` pass (Black, Ruff, Pyright), `quality-checks7 / Code Quality & Tests (3.13)` pass, `desktop / TypeScript toolchain` pass (format, lint, typecheck, `lint:arch`, Jest, `build:renderer`), `Privacy scan` pass at head 49fba67; in-folder `local-qc-gate.2026-12-06T00-27.md` |
| spec.md | Definition of Done: Acceptance criteria documented and mapped to tests or demos | non-criterion (Definition of Done item) | unchanged | not an acceptance criterion; left as written |
| spec.md | Definition of Done: Behavior matches acceptance criteria in all documented environments | non-criterion (Definition of Done item) | unchanged | not an acceptance criterion; left as written |
| spec.md | Definition of Done: Tests updated/added (unit/integration as applicable) | non-criterion (Definition of Done item) | unchanged | not an acceptance criterion; left as written |
| spec.md | Definition of Done: Edge cases and error handling covered by tests | non-criterion (Definition of Done item) | unchanged | not an acceptance criterion; left as written |
| spec.md | Definition of Done: Docs updated (README, .dev/active/... links) | non-criterion (Definition of Done item) | unchanged | not an acceptance criterion; left as written |
| spec.md | Definition of Done: Telemetry/logging added or updated (if applicable) | non-criterion (Definition of Done item) | unchanged | not an acceptance criterion; left as written |
| spec.md | Definition of Done: Toolchain pass completed (format, lint, type-check, test) | non-criterion (Definition of Done item) | unchanged | not an acceptance criterion; the toolchain criterion is checked above |
| spec.md | Seeded test condition: Unit coverage of column mapping, Decimal parsing, date filtering, return linking, and header validation | non-criterion (test-condition list item) | unchanged | not an acceptance criterion; covered by the checked criteria on parsing, dates, and returns |
| spec.md | Seeded test condition: Idempotent re-import against in-memory SQLite through the child 3 import service | non-criterion (test-condition list item) | unchanged | not an acceptance criterion; covered by the checked idempotent re-import criterion |
| spec.md | Seeded test condition: Sidecar contract tests in Python and TypeScript for the new method | non-criterion (test-condition list item) | unchanged | not an acceptance criterion; covered by the checked contract-test criteria |

## Feature 66 - llm-categorizer-rules

Folder `.dev/active/0066-llm-categorizer-rules`. Existing in-folder evidence: `evidence/other/ac-verification.2026-12-05T13-06.md` (S-29, S-39, S-41 left pending integration CI; local parts pass), `evidence/qa-gates/coverage-per-file.2026-12-05T13-06.md` (30 rows PASS), `evidence/qa-gates/privacy-scan.2026-12-05T13-06.md`, `evidence/qa-gates/local-final-qc.2026-12-05T13-37.md`.

| File | Criterion text (abbreviated) | Classification | Decision | Evidence or reason |
|---|---|---|---|---|
| spec.md | Definition of Done: Behavior matches acceptance criteria in all documented environments | non-criterion (Definition of Done item) | unchanged | not an acceptance criterion; left as written (the in-folder verification records it as verified on one host only) |
| spec.md | Definition of Done: Docs updated (README, .dev/active/... links) | non-criterion (Definition of Done item) | unchanged | not an acceptance criterion; the in-folder verification records that no plan task changed `README.md` or `docs/` |
| spec.md | Storage follows D13: migrations registered through the child-1 registry, `tests/categorization/test_repository.py` round-trips every table on in-memory SQLite, and an integration-marked PostgreSQL test runs in CI only | criterion | left unchecked | The local part is delivered (`test_registry_builder_creates_the_five_tables` and the SQLite round-trip tests in `tests/categorization/test_repository.py`), but the integration-marked `test_postgres_round_trip_of_every_table` was not run by CI: `.github/workflows/ci.yml` job `postgres-integration` runs `pytest -m integration tests/storage` only, and the main pytest step runs `-m "not integration and not golden"`, so a test under `tests/categorization/` is never executed. The CI evidence section covers only `tests/storage` for the Postgres lane. A follow-up change to the CI path (outside this records-only change) would close it |
| spec.md | `pyproject.toml` declares `anthropic = "^2.16.0"`, `poetry check --lock` passes, the sidecar imports `quicken_helper.categorization.anthropic_adapter` at start, so `Desktop packaging smoke` succeeds | criterion | checked | `pyproject.toml` line `anthropic = "^2.16.0"`; `quicken_helper/sidecar/context.py` imports `AnthropicCategorizerLlm` from `quicken_helper.categorization.anthropic_adapter`; `tests/sidecar/test_sidecar_main.py::test_entry_module_import_chain_loads_anthropic_adapter`; CI evidence section: `quality-checks7 / Python 3.13 static` pass (runs `poetry check --lock`) and `Desktop packaging smoke` pass (frozen-sidecar handshake) at head 49fba67 |
| spec.md | Every production file added or modified meets per-file coverage thresholds, the toolchains pass in one clean pass, `Privacy scan` passes, and no test uses network access, temporary files, or real waits | criterion | checked | In-folder `coverage-per-file.2026-12-05T13-06.md` (EXIT_CODE 0, 30 rows PASS) and `local-final-qc.2026-12-05T13-37.md` (pytest 2990 passed, 99.64% line and 98.60% branch; Jest 739 passed, 100%); CI evidence section: `quality-checks7 / Code Quality & Tests (3.13)`, `quality-checks7 / Python 3.13 static`, `desktop / TypeScript toolchain`, and `Privacy scan` pass at head 49fba67; the in-folder verification passes the no-network, no-temporary-file, no-real-wait review |

## Feature 67 - category-configuration

Folder `.dev/active/0067-category-configuration`. Existing in-folder evidence: `evidence/other/ac-verification.2026-12-05T03-55.md` (AC-48 and AC-51 and the two user-story items left pending integration CI; local parts pass), `evidence/qa-gates/local-qc-gate.2026-12-05T04-17.md` (Python static 0 findings, pytest 2244 passed, TypeScript static exit 0, Jest 686 passed, per-file coverage 100% on the four feature files), `evidence/qa-gates/coverage-per-file.2026-12-05T04-16.md`.

| File | Criterion text (abbreviated) | Classification | Decision | Evidence or reason |
|---|---|---|---|---|
| spec.md | AC-48: `Privacy scan` passes, and no schema, example, test, or evidence file contains an absolute host path other than the `C:/Users/user/...` placeholder | criterion | checked | CI evidence section: `Privacy scan` pass at head 49fba67 (pull request 71 into `main`); a content scan of `.dev/active/0067-category-configuration`, `contracts/`, and `tests/` for drive-letter `Users` paths found no host path (two remaining matches are the documentation placeholder `<name>` in the feature research note and a literal in `tests/scripts/privacy/test_privacy_rules.py`); in-folder `privacy-tree-scan.2026-12-05T00-38.md` |
| spec.md | AC-51: Python toolchain (Black, Ruff, Pyright strict, pytest) and TypeScript toolchain (format, lint, typecheck, `lint:arch`, Jest with coverage, `build:renderer`) pass, and `CI Required Gate` succeeds | criterion | checked | CI evidence section: `CI Required Gate` pass, `quality-checks7 / Python 3.13 static` pass, `quality-checks7 / Code Quality & Tests (3.13)` pass, `desktop / TypeScript toolchain` pass at head 49fba67; in-folder `local-qc-gate.2026-12-05T04-17.md` |
| user-story.md | Tests use only `child-N` labels and invented dates, create no temporary files, and the privacy scanner stays green (spec AC-47, AC-48) | criterion | checked | spec AC-47 was already checked (`scope-check.2026-12-05T03-53.md`: no temporary-file or real-wait token in the new tests); spec AC-48 checked above (`Privacy scan` pass) |
| user-story.md | Every new or modified production file meets 85% line and 75% branch coverage, and the toolchains and CI pass (spec AC-49 to AC-51) | criterion | checked | spec AC-49 and AC-50 already checked (`coverage-per-file.2026-12-05T04-16.md`: four files at 100% line and branch); spec AC-51 checked above |

Note for feature 67: `tests/categories/test_categories_version_repository.py` holds an integration-marked Postgres test that the `postgres-integration` job (path `tests/storage`) does not select; no criterion of this folder names a Postgres run, so no row depends on it.

## Feature 68 - split-builder-review-screen

Folder `.dev/active/0068-split-builder-review-screen`. Existing in-folder evidence: `evidence/qa-gates/local-qc-gate.2026-12-06T01-12.md` and `evidence/qa-gates/local-qc-gate.2026-12-06T00-48.md` (local final QA before the fast-mode merge).

| File | Criterion text (abbreviated) | Classification | Decision | Evidence or reason |
|---|---|---|---|---|
| spec.md | The Python and TypeScript toolchains of `CLAUDE.md` pass in one clean pass, including `npm run lint:arch`, and CI reports every required check green | criterion | checked | CI evidence section: all nine checks of workflow `CI` pass at head 49fba67, including `quality-checks7 / Python 3.13 static`, `quality-checks7 / Code Quality & Tests (3.13)`, `desktop / TypeScript toolchain` (runs `lint:arch`), and `CI Required Gate`; in-folder `local-qc-gate.2026-12-06T01-12.md` |
| spec.md | Definition of Done: Behavior matches acceptance criteria on Windows CI (pending integration CI) | Definition of Done item that names a CI result (treated as a criterion) | checked | The application targets Windows and both Windows jobs, `quality-checks7 / Code Quality & Tests (3.13)` and `desktop / TypeScript toolchain`, pass at head 49fba67 (CI evidence section); every acceptance criterion of the file is now checked |

## Feature 69 - target-walmart-sync-receipts

Folder `.dev/active/0069-target-walmart-sync-receipts`. All four unchecked lines are Definition of Done items. Existing in-folder evidence: `evidence/qa-gates/local-qc-gate.2026-12-06T02-11.md`, `evidence/other/ac-verification.2026-12-06T00-20.md`, `evidence/other/pypdf-premises.2026-12-05T14-13.md`, and `evidence/other/pr-statements.2026-12-06T00-10.md` (prepared pull request statements; this child had no pull request of its own under fast mode).

| File | Criterion text (abbreviated) | Classification | Decision | Evidence or reason |
|---|---|---|---|---|
| spec.md | Definition of Done: The `Desktop packaging smoke` CI job passes on the pull request head with `pypdf` bundled | Definition of Done item that names a CI job (treated as a criterion) | checked | `pyproject.toml` declares `pypdf = "^7.2.0"` in the main dependencies; `quicken_helper/sidecar/receipt_handlers.py` imports `quicken_helper.orders.adapters.receipts.pdf_text`, which imports `pypdf`, so the frozen sidecar bundles it; CI evidence section: `Desktop packaging smoke` pass at head 49fba67 (integration pull request 71 head) |
| spec.md | Definition of Done: The `Privacy scan` CI job passes on the pull request head | Definition of Done item that names a CI job (treated as a criterion) | checked | CI evidence section: `Privacy scan` pass at head 49fba67 |
| spec.md | Definition of Done: The pull request body states the `pypdf` dependency, its licence, and its reason (E13), and carries no session link | Definition of Done item about a pull request body | left unchecked | This child merged by a fast-mode direct merge and has no pull request. The body of integration pull request 71 (`gh pr view 71 --json body`, searched for the tokens `pypdf`, `licen`, `E13`) states none of them, so no pull request body states the dependency; the statements exist only in the in-folder `pr-statements.2026-12-06T00-10.md`. The "no session link" half holds for pull request 71 but the item as written is not met |
| spec.md | Definition of Done: The known risk K1 is stated in the pull request body | Definition of Done item about a pull request body | left unchecked | Same reason: no pull request exists for this child, and the body of pull request 71 does not contain the token `K1` |

## Feature 70 - probe-view-grocery-baseline

Folder `.dev/active/0070-probe-view-grocery-baseline`. Existing in-folder evidence: `evidence/qa-gates/invariants-privacy.2026-12-06T02-58.md` (privacy scanner tree and range modes exit 0; no override table or working list tracked; the CI `Privacy scan` job was pending).

| File | Criterion text (abbreviated) | Classification | Decision | Evidence or reason |
|---|---|---|---|---|
| spec.md | Every fixture, example, list entry, and override table in the branch is synthetic, the override table and working list file are not committed, and the CI `Privacy scan` job passes | criterion | checked | In-folder `invariants-privacy.2026-12-06T02-58.md` (scanner tree and range modes exit 0, check 5: only the synthetic default resource `quicken_helper/grocery/data/grocery-lists.default.json` is tracked); on `origin/main`, a search for `baseline-overrides*.json` and `grocery-lists*.json` returns only `quicken_helper/grocery/data/grocery-lists.default.json`; CI evidence section: `Privacy scan` pass at head 49fba67 |

## Reconciliation and totals (P1-T11)

Read from `git diff --cached` after staging the nine files: 16 lines changed from `- [ ]` to `- [x]` (16 added `- [x]` lines, 16 removed `- [ ]` lines, 0 other added lines, so only the checkbox changed); no `issue.md` of a child folder is in the staged set.

| Feature | Rows | Checked | Unchecked |
|---|---|---|---|
| 63 | 7 | 4 | 3 (non-criteria) |
| 65 | 11 | 1 | 10 (non-criteria) |
| 66 | 5 | 2 | 3 (1 criterion, 2 non-criteria) |
| 67 | 4 | 4 | 0 |
| 68 | 2 | 2 | 0 |
| 69 | 4 | 2 | 2 (criterion-like items about a pull request body) |
| 70 | 1 | 1 | 0 |
| Total | 34 | 16 | 18 |

The recount of the nine files after the edits matches: 3, 0, 10, 3, 0, 0, 0, 2, 0 unchecked lines in the order spec.md and user-story.md of 63, 65, 66, 67 (2 files), 68, 69, 70, which is 18.

Unchecked lines and reasons:

- 63 spec.md, 3 lines: two Definition of Done items (generic process statements) and one seeded test-condition item; non-criteria left as written.
- 65 spec.md, 10 lines: seven Definition of Done items and three seeded test-condition items; non-criteria left as written.
- 66 spec.md, 3 lines: two Definition of Done items (non-criteria) and the storage D13 criterion, unchecked because the PostgreSQL round-trip test under `tests/categorization/` is not selected by any CI job (`postgres-integration` runs `tests/storage` only; the main pytest step excludes the integration lane).
- 69 spec.md, 2 lines: the pull request body statements (the `pypdf` dependency and licence, and the known risk K1); no pull request exists for the child and the body of pull request 71 does not state them.

Decision rule for Definition of Done items: an item that names a specific CI job or CI environment result was treated as a criterion and checked when CI evidence supports it (68: Windows CI; 69: `Desktop packaging smoke`, `Privacy scan`); a generic process statement or seeded test-condition list item was classified as a non-criterion and left unchanged.

Pending-CI criterion of issue 73 itself (the `CI` workflow on the pull request head of this change) is not decided here.
