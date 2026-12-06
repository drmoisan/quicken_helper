# Local QC gate (S9, fast mode, child_ci integration_only)

EXIT_CODE: 0
Timestamp: 2026-12-06T00-45
Head: 1056fe684010433b5e4a6f612219b312220388ba
Command: final QA loop (Tier: CURRENT for pytest and jest), pass 4 - Python static (black --check, ruff check --no-fix, pyright), full pytest with coverage through the launcher, TypeScript static (format:check, lint, typecheck, lint:arch, build:renderer), full Jest with coverage through the launcher, per-file coverage check, scope check, privacy tree scan
Output Summary:
- Step 1 Python static: exit 0 - final-qc-python-static.2026-12-06T00-18.md
- Step 2 pytest full: exit 0 (3292 passed, 0 failed; line 99.68%, branch 98.48%; Phase 0 baseline line 99.59%, branch 98.44%) - final-qc-pytest.2026-12-06T00-18.md
- Step 3 TypeScript static: exit 0 - final-qc-typescript-static.2026-12-06T00-18.md
- Step 4 Jest full: exit 0 (96 suites, 964 tests, 0 failed; line 100%, branch 100%) - final-qc-jest.2026-12-06T00-18.md
- Step 5 per-file coverage: exit 0 (every changed production file at or above 85% line and 75% branch) - coverage-per-file.2026-12-06T00-18.md
- Scope check and privacy tree scan: 0 findings - scope-check.2026-12-06T00-18.md, privacy-tree-scan.2026-12-06T00-22.md
- Confirmation on the reviewed head in the -r3 resume worktree at 2026-12-06T00:34Z: the pytest gate through the launcher with coverage exited 0 with 3292 passed, 0 failed.
- Review at this head: PASS with no blocking finding - policy-audit.2026-12-06T00-39.md, code-review.2026-12-06T00-39.md, feature-audit.2026-12-06T00-39.md. 149 of 149 acceptance criteria are checked.
- Pending integration CI (not a condition of this gate): Desktop packaging smoke, Privacy scan owner-pattern leg, Postgres integration (Linux); the pull request body statements for pypdf and risk K1 are pending the integration pull request.
- The only changes after this head are feature-folder files: the three review artifacts, this file, and the stage-timing record.
