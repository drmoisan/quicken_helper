# Self-review against the policy-audit, code-review, and feature-audit templates (P2-T7, remediation cycle 2)

Timestamp: 2026-12-06T01-59
Command: git diff 337f4ebd77681bc6b1e7e9e1abd90e5378ebdb0c HEAD (walked against the three templates under SCRATCH/templates/), with a scan of the added lines under quicken_helper, desktop, and tests for suppression, temporary-file, and timer tokens
EXIT_CODE: 0
Head: 1767361e4758b4af70a43ab3e8ae92c3ec20f037 (merged head; code tree of cfa66ea5143a2ffc487374c0f0ec989364c89d37)
Output Summary: 208 rows: 165 PASS, 0 FAIL, 42 N/A, 1 pending integration CI. Templates: `SCRATCH/templates/policy-audit.yyyy-MM-ddTHH-mm.md`, `SCRATCH/templates/code-review.yyyy-MM-ddTHH-mm.md`, `SCRATCH/templates/feature-audit.yyyy-MM-ddTHH-mm.md`; all three were present. Scope: 256 files changed against `BASE` (the integration tip 337f4eb); this cycle changed 105 files under `quicken_helper`, `desktop`, and `tests` against the pre-merge head cfd0462, of which all but the conflict resolutions and three pin edits are the unmodified content of the integration tip. No FAIL row was found, so P2-T1 to P2-T6 ran once.

Evidence referenced below, all under `evidence/qa-gates/` with the greatest stamp: `final-qc-python-static`, `final-qc-typescript-static`, `final-qc-pytest`, `final-qc-jest`, `coverage-comparison`, `invariants-privacy`, `ac-recheck`, `phase-gate.P1`. Under `evidence/other/`: `merge-conflicts`, `task-check.P1-T2` to `task-check.P1-T9`, `preflight-fixes`. Baselines: `evidence/baseline/pytest-baseline.2026-12-05T13-53.md`, `evidence/baseline/jest-baseline.2026-12-05T13-53.md`. A row that says "unchanged" refers to `self-review.2026-12-06T01-15.md`: no file of this branch behind that row changed in this cycle other than through the merge, and the full gates pass on the head above.

## A. Policy audit template

### A0. Header, coverage evidence checklist, and cleanup

| # | Item | Status | Evidence |
|---|---|---|---|
| A0-1 | Python baseline coverage artifact | PASS | `pytest-baseline`: line 99.65%, branch 98.65%. |
| A0-2 | Python post-change coverage artifact | PASS | `final-qc-pytest`: line 99.75%, branch 98.92%. |
| A0-3 | TypeScript baseline coverage artifact | PASS | `jest-baseline`: 100% lines and branches. |
| A0-4 | TypeScript post-change coverage artifact | PASS | `final-qc-jest`: 100% lines and branches. |
| A0-5 | PowerShell baseline and post-change artifacts | N/A | No PowerShell file is in the branch diff. |
| A0-6 | Per-language comparison summary | PASS | `coverage-comparison`: 44 file rows and 2 repo-wide rows, all PASS. |
| A0-7 | Temporary scripts deleted | PASS | Helper scripts are under SCRATCH, outside the repository; none is tracked. |
| A0-8 | Ongoing tooling scripts tested | N/A | No tooling script was added to the repository. |

### A1. General unit test policy

| # | Item | Status | Evidence |
|---|---|---|---|
| A1-1 | Independence | PASS | The full pytest run uses `-n auto` and Jest uses parallel workers; both pass with zero failures on the merged tree. |
| A1-2 | Isolation | PASS | Unchanged; the merge kept every test of both sides in its mirrored file. |
| A1-3 | Fast execution | PASS | 4041 pytest tests in 35 seconds; 1039 Jest tests in a 5-second launcher run. |
| A1-4 | Determinism | PASS | Unchanged; the scan of the added lines found no wall-clock read, sleep, or timer. |
| A1-5 | Readability and maintainability | PASS | Unchanged; the three pin edits carry a comment or docstring that states the merged count. |
| A1-6 | Baseline coverage documented | PASS | Rows A0-1 and A0-3. |
| A1-7 | No coverage regression | PASS | Repo-wide pytest +0.10 line, +0.27 branch against the baseline; Jest unchanged at 100%; no file row drops against the earlier comparison. |
| A1-8 | New code coverage at least 90% | PASS | Every production file of the branch diff reads 100% line and 100% branch. |
| A1-9 | Comprehensive coverage | PASS | No uncovered statement or branch in any file of the branch diff, including the five conflict-resolved production files. |
| A1-10 | Positive flows | PASS | Unchanged. |
| A1-11 | Negative flows | PASS | Unchanged. |
| A1-12 | Edge cases | PASS | Unchanged. |
| A1-13 | Error handling | PASS | Unchanged. |
| A1-14 | Concurrency | PASS | The two start-up busy tests of `tests/desktop/renderer/app.startup-busy.test.tsx` pass on the merged `App`, which now also mounts `ReviewView` (`final-qc-jest`, section `Start-up busy re-run`). |
| A1-15 | State transitions | PASS | Unchanged. |
| A1-16 | Clear failure messages | PASS | Unchanged; the pins compare exact counts and tuples. |
| A1-17 | Arrange, Act, Assert | PASS | Unchanged. |
| A1-18 | Document intent | PASS | Unchanged; the merged test files keep the docstrings and titles of both sides. |
| A1-19 | Avoid external dependencies | PASS | Unchanged. |
| A1-20 | Use mocks or stubs | PASS | Unchanged. |
| A1-21 | Environment stability, no temporary files | PASS | The scan of the added lines for `tmp_path`, `tempfile`, and `mkdtemp` returned no match. |
| A1-22 | Pre-submission review | PASS | This artifact. |

### A2. General code change policy

| # | Item | Status | Evidence |
|---|---|---|---|
| A2-1 | Clarify the objective | PASS | `remediation-inputs.2026-12-06T01-18.md`: one finding, the branch is behind the integration tip. |
| A2-2 | Read existing change plans | PASS | `remediation-plan.2026-12-06T01-18.md`; single-pass preflight with one trivial fix (`preflight-fixes.2026-12-06T01-29.md`). |
| A2-3 | Document the plan | PASS | The plan was executed in task order; every task is checked off. |
| A2-4 | Simplicity first | PASS | Each conflict is resolved by keeping the lines of both sides; no new abstraction was added. |
| A2-5 | Reusability | PASS | The handler tables, the provider tuple, and the method record are extended, not duplicated. |
| A2-6 | Extensibility | PASS | `SidecarServices` keeps the keyword fields of both sides; no existing field or signature changed. |
| A2-7 | Separation of concerns | PASS | Unchanged; `npm run lint:arch` reports no violation over 98 modules and 299 dependencies. |
| A2-8 | Cohesive modules | PASS | No module gained a second concern through the merge. |
| A2-9 | File size tiers | PASS | `invariants-privacy` check 6: no file above 800 lines. `v1-methods.ts` is at 795 (advisory tier, non-blocking); four other touched files are above the 500-line guidance tier. No split was needed under the rule of the plan. |
| A2-10 | Public and internal | PASS | Unchanged. |
| A2-11 | No circular dependencies | PASS | `lint:arch` and Pyright pass on the merged tree. |
| A2-12 | Descriptive names | PASS | No name was added by the resolution. |
| A2-13 | Docs and docstrings | PASS | The dispatcher docstring, the `App` comment, and the catalog test docstring name the entries of both sides. |
| A2-14 | Comment why, not what | PASS | The listener-count pin and the provider position pin carry a comment that states why the value changed. |
| A2-15 | Formatting | PASS | `final-qc-python-static`, `final-qc-typescript-static`. |
| A2-16 | Linting | PASS | Same artifacts: Ruff and ESLint, zero findings. |
| A2-17 | Type checking | PASS | Pyright `0 errors`; `tsc --noEmit` exit 0. |
| A2-18 | Testing | PASS | `final-qc-pytest`, `final-qc-jest`. |
| A2-19 | Full toolchain loop | PASS | One pass on head 1767361; no restart in the final QA loop. The sync check of P1-T11 restarted once after the provider position pin failed (`phase-gate.P1`). |
| A2-20 | Explicit reporting | PASS | Commands and exit codes are in the task-check, phase-gate, and final-QC artifacts. |
| A2-21 | Summarize changes | PASS | The merge commit 21a21b6 lists the resolved files; cfa66ea states the pin change. |
| A2-22 | Design choices explained | PASS | Plan `## Binding Decisions`; `merge-conflicts` records the ordering rule per file. |
| A2-23 | Update supporting documents | PASS | The feature folder holds the plan, the inputs, and the evidence. |
| A2-24 | Provide next steps | PASS | S-25 and the CI-only checks are listed as pending integration CI. |

### A3. Language-specific code change policy

| # | Item | Status | Evidence |
|---|---|---|---|
| A3-1 | Python: Black | PASS | `478 files would be left unchanged.` |
| A3-2 | Python: Ruff | PASS | `All checks passed!` |
| A3-3 | Python: Pyright | PASS | `0 errors, 0 warnings, 0 informations` |
| A3-4 | Python: Pytest | PASS | 4041 passed, 0 failed. |
| A3-5 | Python: strong typing | PASS | Unchanged; Pyright strict passes on the merged `context.py` and `dispatcher.py`. |
| A3-6 | Python: dataclasses for value objects | PASS | Unchanged. |
| A3-7 | Python: Protocols for interfaces | PASS | Unchanged. |
| A3-8 | Python: no utility classes | PASS | Unchanged. |
| A3-9 | Python: specific exceptions | PASS | Unchanged; the resolution added no `except` clause. |
| A3-10 | Python: logging over print | PASS | Unchanged. |
| A3-11 | Python: invariants at construction | PASS | Unchanged. |
| A3-12 | Python suppressions | PASS | The scan of the branch diff finds two `noqa: S310` lines in `quicken_helper/grocery/bls.py`, each with its reason on the line; both predate this cycle and were in the reviewed head. This cycle added no suppression. |
| A3-13 | TypeScript: Prettier, ESLint, tsc, dependency-cruiser | PASS | `final-qc-typescript-static`. |
| A3-14 | TypeScript suppressions and `any` | PASS | The scan found no `eslint-disable`, `@ts-ignore`, or `@ts-expect-error` in the added lines. |
| A3-15 | TypeScript layers | PASS | `lint:arch` passes; `invariants-privacy` check 13. |
| A3-16 to A3-31 | PowerShell 3B.1 to 3B.4 (16 items) | N/A | No PowerShell file is in the branch diff. |
| A3-32 to A3-37 | Bash 3C.1 and 3C.2 (6 items) | N/A | No Bash script is in the branch diff. |
| A3-38 | JSON: formatting tool | N/A | This repository has no `format_json` tool. |
| A3-39 | JSON: schema validation | PASS | The contract tests of both languages pass; the merged handshake example lists 29 methods. |
| A3-40 | JSON: required `$schema` | PASS | Unchanged. |
| A3-41 | JSON: strict JSON | PASS | The handshake example is parsed by the contract tests of both languages. |
| A3-42 | JSON: deterministic key order | N/A | The repository does not sort contract keys; the method list of the example stays sorted. |

### A4. Language-specific unit test policy

| # | Item | Status | Evidence |
|---|---|---|---|
| A4-1 | Use Pytest | PASS | Run through the launcher. |
| A4-2 | Coverage expectation | PASS | Branch-diff files 100%; repo-wide 99.75% line, 98.92% branch. |
| A4-3 | Focused unit tests | PASS | Unchanged. |
| A4-4 | Mocking sparingly | PASS | Unchanged. |
| A4-5 | Organization | PASS | Unchanged; no test file was moved. |
| A4-6 | Naming conventions | PASS | No test name collides after the merge: pytest collected 4041 tests with no collection error. |
| A4-7 | Docstrings and comments | PASS | Row A1-18. |
| A4-8 | Toolchain: Pytest | PASS | Row A3-4. |
| A4-9 | No alternative test runner | PASS | Pytest and Jest only, both through the launcher. |
| A4-10 to A4-22 | PowerShell 4B.1 to 4B.4 (13 items) | N/A | No PowerShell test is in the branch diff. |

## B. Code review template

| # | Item | Status | Evidence |
|---|---|---|---|
| B-1 | Findings table: Blocker or Major findings | PASS | None open. The one finding of the inputs file is closed in row D-1. |
| B-2 | Findings table: Minor and Info | PASS | Info: `v1-methods.ts` at 795 lines, 5 below the hard limit. Info: the plan stated that `tests/grocery/test_grocery_migrations.py` asserts membership only; it held a position pin, fixed in cfa66ea. Info: `node --check jest.config.cjs` was refused by the test-execution hook; the syntax is shown by Prettier, ESLint, and the Jest runs. |
| B-3 | Python: what changed well | PASS | The registration tables hold the entries of both sides in the recorded order, and each table has a test that pins the merged set. |
| B-4 | Python: typing and API notes | PASS | Pyright strict, 0 errors. `SidecarServices` has the four added fields of both sides; `MIGRATION_PROVIDERS` has five entries with grocery last. No existing signature changed. |
| B-5 | Python: error handling and logging | PASS | Unchanged. |
| B-6 | TypeScript: what changed well | PASS | `app.tsx` differs from the integration tip only by the probe and grocery view lines (`invariants-privacy` check 14). |
| B-7 | TypeScript: type safety and maintainability | PASS | `tsc --noEmit` exit 0; the method record holds 51 names, pinned by `v1-methods.test.ts`. |
| B-8 | TypeScript: error handling and logging | PASS | Unchanged. |
| B-9 | PowerShell implementation audit | N/A | No PowerShell change. |
| B-10 | C# implementation audit | N/A | No C# code in the repository. |
| B-11 | Test quality: determinism | PASS | Row A1-4. |
| B-12 | Test quality: isolation | PASS | Row A1-2. |
| B-13 | Test quality: speed | PASS | Row A1-3. |
| B-14 | Test quality: diagnostics | PASS | Row A1-16. |
| B-15 | No secrets in code | PASS | Privacy scanner tree and range modes exit 0 (`invariants-privacy` checks 1 and 2). |
| B-16 | No unsafe subprocess or command construction | PASS | Unchanged; the resolution added no process call. |
| B-17 | Input validation at boundaries | PASS | Unchanged. |
| B-18 | Error handling remains explicit | PASS | Row A3-9. |
| B-19 | Configuration and path handling is safe | PASS | Unchanged. |
| B-20 | Research log | N/A | No external research was needed. |
| B-21 | Pre-Mortem review checks (plan) | PASS | Count pins outside the conflict list were derived from the merged tree (`task-check.P1-T9`); no name has two meanings (`merge-conflicts`); the start-up busy tests pass on the merged `App`. |

## C. Feature audit template

Work mode: `full-feature`; sources `spec.md` and `user-story.md`. Base: `epic/all-in-one-helper-integration` at merge base 337f4ebd77681bc6b1e7e9e1abd90e5378ebdb0c.

### C1. `spec.md` acceptance criteria (in file order)

| # | Criterion (abbreviated) | Status | Evidence |
|---|---|---|---|
| C1-1 | Probe report text parity | PASS | Unchanged; full pytest run. |
| C1-2 | Legacy tests and `qdx_probe.py` unchanged | PASS | `invariants-privacy` check 3. |
| C1-3 | Missing QDX returns -32003 | PASS | Unchanged. |
| C1-4 | Finished paths and error mapping | PASS | Unchanged. |
| C1-5 | Schemas and examples for six methods | PASS | The contract tests of both languages pass with the fixtures of both sides. |
| C1-6 | Added methods subset on both sides | PASS | Schema pin 57 and method count 51 hold on the merged tree. |
| C1-7 | Protocol version 1.0, no existing method schema modified | PASS | `invariants-privacy` check 9, including the schemas of #65 and #68. |
| C1-8 | `List` and `Judgment` tagging (S-8) | PASS | `ac-recheck`. |
| C1-9 | Deposit inheritance | PASS | Unchanged. |
| C1-10 | Organic, premium brand, chicken nuggets | PASS | Unchanged. |
| C1-11 | `grocery.lists.correct` | PASS | Unchanged. |
| C1-12 | Baseline resolution order (S-12) | PASS | `ac-recheck`. |
| C1-13 | BLS v1 and v2, fallbacks | PASS | Unchanged. |
| C1-14 | Unit conversion and reasons | PASS | Unchanged. |
| C1-15 | Line arithmetic and research example | PASS | Unchanged. |
| C1-16 | Partition and mismatch (S-16) | PASS | `ac-recheck`. |
| C1-17 | `hypothesis` properties | PASS | Unchanged. |
| C1-18 | Storage through migrations, `Decimal` read-back | PASS | The grocery migration is the fifth provider; `test_grocery_migration_changes_no_other_table` passes with the merged tuple. |
| C1-19 | Disabled setting | PASS | The settings document holds `splits` and `grocery`; the settings tests of both sides pass. |
| C1-20 | Judgment payload fields | PASS | Unchanged. |
| C1-21 | Grocery report view | PASS | Unchanged; `tests/desktop/renderer/grocery/` passes. |
| C1-22 | Probe view | PASS | Unchanged; `tests/desktop/renderer/probe/` passes. |
| C1-23 | Per-file coverage thresholds | PASS | `coverage-comparison`; `jest.config.cjs` keeps the threshold entries of both sides. |
| C1-24 | No `float`, fixed-point decimals | PASS | `invariants-privacy` check 4. |
| C1-25 | Synthetic data, files not committed, CI `Privacy scan` (S-25) | pending integration CI | Local parts pass (`invariants-privacy` checks 1, 2, 5). The criterion stays unchecked. |
| C1-26 | `lint:arch`, bridge unchanged, file size | PASS | `final-qc-typescript-static`; `invariants-privacy` checks 6 and 13. |

### C2. `spec.md` Definition of Done

| # | Item | Status | Evidence |
|---|---|---|---|
| C2-1 | Acceptance criteria documented and mapped to tests | PASS | `ac-recheck`. |
| C2-2 | Behavior matches acceptance criteria on Windows | PASS | Both full gates ran locally on Windows with zero failures. |
| C2-3 | Tests updated or added (unit and contract) | PASS | No test of either side was dropped; three pins outside the conflict list were set to the merged values. |
| C2-4 | Edge cases and error handling covered | PASS | Unchanged. |
| C2-5 | Docs updated (feature folder) | PASS | Plan, inputs, and evidence under the feature folder. |
| C2-6 | Logging added per Implementation Strategy | PASS | Unchanged. |
| C2-7 | Toolchain passes in the `CLAUDE.md` order | PASS | The four final-QC artifacts on one head. |

### C3. `user-story.md` acceptance criteria (in file order)

| # | Criterion (abbreviated) | Status | Evidence |
|---|---|---|---|
| C3-1 | Probe path fields and Browse buttons | PASS | Unchanged. |
| C3-2 | Report text equals `run_probe`; CLI tests unchanged | PASS | Rows C1-1, C1-2. |
| C3-3 | CLI summary lines | PASS | Unchanged. |
| C3-4 | Inline missing-QDX error | PASS | Unchanged. |
| C3-5 | Analysis starts on open | PASS | The start-up busy tests pass on the merged `App`. |
| C3-6 | Classification and source tag per item | PASS | Row C1-8. |
| C3-7 | Deposit classification | PASS | Row C1-9. |
| C3-8 | Organic and premium-brand equivalents | PASS | Row C1-10. |
| C3-9 | Correction updates the list file | PASS | Row C1-11. |
| C3-10 | Baseline source per necessary item | PASS | Row C1-12. |
| C3-11 | Pack sizes and estimated lines | PASS | Row C1-14. |
| C3-12 | Bucket definitions | PASS | Row C1-15. |
| C3-13 | Exact sums and mismatch error (U-13) | PASS | `ac-recheck`. |
| C3-14 | Analysis-off state | PASS | Unchanged. |
| C3-15 | LLM receives description and merchant only | PASS | Row C1-20. |
| C3-16 | Exact decimals, no export | PASS | Unchanged. |
| C3-17 | User data stays local; repository holds synthetic examples | PASS | `invariants-privacy` checks 1, 2, 5. |
| C3-18 | Protocol version 1.0 with schemas, examples, and contract tests | PASS | Rows C1-5 to C1-7. |

## D. Finding of the inputs file, conflicted files, and OD-29

| # | Item | Status | Evidence |
|---|---|---|---|
| D-1 | Finding: the branch does not hold the integration tip with #65 and #68 | PASS | Merge commit 21a21b6941f90a1a096cb18450ef4c594d6c64e7 (parents cfd0462 and the tip 337f4eb), followed by the pin fix cfa66ea. Sync check: `phase-gate.P1.2026-12-06T01-48.md`. Final QC on head 1767361: `final-qc-python-static`, `final-qc-typescript-static`, `final-qc-pytest` (4041 passed), `final-qc-jest` (1039 passed), all stamped `2026-12-06T01-52`. The merge base of the branch and the integration tip is the tip. |
| D-2 | `quicken_helper/sidecar/context.py` | PASS | Both kept: the imports of both sides; fields `import_amazon_export`, `review_repository`, then `run_probe`, `grocery_service`. 100% coverage. |
| D-3 | `quicken_helper/sidecar/dispatcher.py` | PASS | Both kept: the handler tables of Amazon orders, review, probe, and grocery are all spread into the dispatch table. |
| D-4 | `quicken_helper/storage/catalog.py` | PASS | Both kept: providers register, orders, categorization, splits, grocery. |
| D-5 | `desktop/shared/protocol/v1-methods.ts` | PASS | Both kept: the imports of `v1-grocery` and `v1-review`, the `splits` and `grocery` settings members, `probe.run` and the review method record. 795 lines. |
| D-6 | `contracts/sidecar-protocol/v1/examples/system.handshake.response.json` | PASS | Both kept: `orders.amazon.import` and `probe.run` in the sorted list of 29 methods. |
| D-7 | `desktop/renderer/app.tsx` | PASS | Both kept: `ReviewView` of the tip and the probe and grocery hosts of this branch. |
| D-8 | `jest.config.cjs` | PASS | Both kept: the review, probe view, and grocery view threshold lists, each spread once. |
| D-9 | `tests/sidecar/test_sidecar_context.py` | PASS | Both kept: 10 tests. |
| D-10 | `tests/sidecar/test_sidecar_contract.py` | PASS | Both kept: 6 tests; the long-running set is the sorted union; schema pin 57. |
| D-11 | `tests/storage/test_storage_catalog.py` | PASS | Both kept; the tuple pin holds five providers. |
| D-12 | `tests/desktop/contracts/protocol-v1.contract.test.ts` | PASS | Both kept: the fixture imports and cases of both sides. |
| D-13 | `tests/desktop/shared/ipc/channels.test.ts` | PASS | Both kept; allowlist pin 48. |
| D-14 | `tests/desktop/shared/protocol/v1-methods.test.ts` | PASS | Both kept; `expectedCount` 51. |
| D-15 | `.claude/agent-memory/feature-review/MEMORY.md` | PASS | Both kept in one index line: the hooks of the tip, then the #70 hook. |
| D-16 | `.claude/agent-memory/feature-review/project_all_in_one_epic_review_checks.md` | PASS | Both kept: the paragraphs of #68 and #65, then the #70 paragraph. |
| D-17 | `.claude/agent-memory/atomic-planner/feedback_plan_design_traps.md` | PASS | Both kept: the bullets of the tip, then the bullets of this branch. This path is the sixteenth unmerged path, beyond the 15 of the inputs file. |
| D-18 | OD-29 (`accept_nonblocking_deviation`) | PASS | Honored. No history rewrite, amend, or forced push was run or scheduled. Each commit of this cycle (cfd0462, 21a21b6, cfa66ea, 1767361) ends with the one `Co-Authored-By` trailer and holds no `Claude-Session` line; the Phase 2 commit follows the same rule. The earlier commit with a session line stays in the history as a recorded non-blocking deviation. |

## Result

- Rows: 208. PASS rows: 165. FAIL rows: 0. N/A rows: 42. Pending integration CI: 1 (C1-25).
- Acceptance criteria status: `spec.md` 32 of 33 checkbox items checked; `user-story.md` 18 of 18. Remaining: S-25 (pending integration CI).
- Also pending integration CI, outside the checkbox items: `Desktop packaging smoke`, `Postgres integration (Linux)`, and the CI `Privacy scan` job with owner patterns.
