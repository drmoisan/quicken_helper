EXIT_CODE: 0

# Local Final QC: order-model-matcher (#64)

Timestamp: 2026-12-05T07:41:41Z
Head: e124e7a21b07249b8a7b85b82d1d03c73dac3cac
Branch: feature/order-model-matcher-64-r1
Child CI: integration_only (epic fast mode; this file is the local_qc_gate evidence)

## Review Binding

- Last review outcome: PASS at `e124e7a21b07249b8a7b85b82d1d03c73dac3cac` (delta review `code-review.2026-12-05T07-55.md`, carrying over the cycle-1 reaudit PASS at `f429bfa9a0dd54cca96eb1d70b1a5f848d3e7adf`: `policy-audit.2026-12-05T07-35.md`, `code-review.2026-12-05T07-35.md`, `feature-audit.2026-12-05T07-35.md`).
- Remediation cycle 1 resolved finding `orders-backend-stale-after-settings-update` (commit `f429bfa`).

## Toolchain (one clean pass at the head above)

| Stage | Command | Exit | Result |
|---|---|---|---|
| Format | `env -u VIRTUAL_ENV poetry run black --check .` | 0 | 280 files would be left unchanged |
| Lint | `env -u VIRTUAL_ENV poetry run ruff check --no-fix` | 0 | All checks passed |
| Type check | `env -u VIRTUAL_ENV poetry run pyright` | 0 | 0 errors, 0 warnings, 0 informations |
| Test | `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov --cov-branch --cov-report=term` | 0 | 2323 passed |

The first test invocation exited 75 (test-suite lock queue timeout while another repository held the machine lock; no test ran). The retry above exited 0.

## Coverage

Thresholds from `CLAUDE.md`: line >= 85%, branch >= 75%.

| Scope | Lines covered | Line % | Branches covered | Branch % |
|---|---|---|---|---|
| Repository total (`artifacts/python/coverage.json`) | 6804 / 6836 | 99.53% | 1743 / 1774 | 98.25% |
| `quicken_helper/sidecar/context.py` | 113 / 113 | 100.00% | 10 / 10 | 100.00% |
| `quicken_helper/sidecar/handlers_settings.py` | 46 / 46 | 100.00% | 4 / 4 | 100.00% |

## TypeScript

No file under `desktop/`, `tests/desktop/`, or `contracts/` changed since the TypeScript final QC (`final-qc-typescript-static.2026-12-05T05-57.md`, `final-qc-jest.2026-12-05T05-57.md`); the commits since then (`f18467e`, `f429bfa`, `e124e7a`) touch only Python sidecar files, their tests, feature-folder Markdown, and agent memory.

## Conclusion

All gates pass at the head above.
