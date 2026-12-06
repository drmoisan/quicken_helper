# Local QC gate (S9, fast mode, child_ci integration_only) - merged head

EXIT_CODE: 0
Timestamp: 2026-12-06T01-32
Head: 01b2fba4d4b0ad605cbc5c9c57a71c9c7cc73ca1
Command: final QA loop on the merged tree (Tier: CURRENT for pytest and jest), one clean pass - Python static (poetry check --lock, black --check, ruff check --no-fix, pyright), full pytest with coverage through the launcher, TypeScript static (format:check, lint, typecheck, lint:arch, build:renderer), full Jest with coverage through the launcher, per-file coverage check, scope check, privacy tree scan
Output Summary:
- This head is the merge of the integration tip 03a3d8f185e430ecda62ae00d2297733219efd87 (sibling #65, Amazon export adapter) into the feature branch; 12 conflicted files were resolved as a union of both features (remediation-plan.2026-12-06T00-52.md).
- Step 1 Python static: exit 0 - final-qc-python-static.2026-12-06T01-12.md
- Step 2 pytest full: exit 0 (3475 passed, 0 failed; line 99.70%, branch 98.53%; Phase 0 baseline line 99.59%, branch 98.44%) - final-qc-pytest.2026-12-06T01-15.md
- Step 3 TypeScript static: exit 0 - final-qc-typescript-static.2026-12-06T01-14.md
- Step 4 Jest full: exit 0 (99 suites, 996 tests, 0 failed; line 100%, branch 100%) - final-qc-jest.2026-12-06T01-15.md
- Step 5 per-file coverage: exit 0 (every changed production file at or above 85% line and 75% branch; no drop against the baseline) - coverage-per-file.2026-12-06T01-15.md
- Scope check and privacy tree scan: 0 findings - scope-check.2026-12-06T01-16.md, privacy-tree-scan.2026-12-06T01-19.md
- Review at this head: PASS with no blocking finding - policy-audit.2026-12-06T01-35.md, code-review.2026-12-06T01-35.md, feature-audit.2026-12-06T01-35.md. 149 of 149 acceptance criteria are checked.
- Pending integration CI (not a condition of this gate): Desktop packaging smoke, Privacy scan owner-pattern leg, Postgres integration (Linux); the pull request body statements for pypdf and risk K1 are pending the integration pull request.
- The only changes after this head are feature-folder files: the three review artifacts, this file, and the stage-timing record.
