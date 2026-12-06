# Local Final QC (cycle 2, merged head)

Timestamp: 2026-12-05T08-46
Head: 69299aded91718a469797554f92b6be3213244ff
Command: env -u VIRTUAL_ENV poetry run black --check .; env -u VIRTUAL_ENV poetry run ruff check --no-fix; env -u VIRTUAL_ENV poetry run pyright; env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov --cov-branch --cov-report=term-missing; npm ci; npm run format:check; npm run lint; npm run typecheck; npm run lint:arch; sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest --coverage; npm run build:renderer; env -u VIRTUAL_ENV poetry run python -m scripts.privacy.check_private_data --mode range|tree|staged
EXIT_CODE: 0
Output Summary: one clean final pass of both toolchains on the merge commit 69299aded91718a469797554f92b6be3213244ff (parents 797251f, the #64 head, and 8145e04, the integration tip), with no restart. Python: Black 316 unchanged, Ruff 0, Pyright 0 errors; pytest 2649 passed, 0 failed; totals 99.59% line, 98.44% branch; `quicken_helper/sidecar/context.py` and `quicken_helper/sidecar/dispatcher.py` 100%/100%; 0 of 147 files below 85%/75%. TypeScript: Prettier, ESLint, tsc clean; dependency-cruiser 0 violations; Jest 70 suites, 720 tests passed, 0 failed; totals 100%/100%; `desktop/shared/protocol/v1-methods.ts` and `desktop/renderer/app.tsx` 100%/100%; renderer build exit 0. Privacy scans range, tree, staged: 0 unbaselined findings. Self-review: no FAIL row.

## Artifacts

- evidence/qa-gates/final-qc-python-static.2026-12-05T08-33.md
- evidence/qa-gates/final-qc-pytest.2026-12-05T08-37.md
- evidence/qa-gates/final-qc-typescript-static.2026-12-05T08-37.md
- evidence/qa-gates/final-qc-jest.2026-12-05T08-42.md
- evidence/qa-gates/coverage-per-file.2026-12-05T08-42.md
- evidence/qa-gates/privacy-scan.2026-12-05T08-42.md
- evidence/qa-gates/self-review.2026-12-05T08-45.md
- evidence/qa-gates/phase-gate.P1.2026-12-05T08-32.md
- evidence/other/merge-start.2026-12-05T07-59.md, evidence/other/merge-commit.2026-12-05T08-11.md
