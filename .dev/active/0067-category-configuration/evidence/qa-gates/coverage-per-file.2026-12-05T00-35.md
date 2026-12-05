# Coverage per file (final)

Timestamp: 2026-12-05T00-35
Command: sh SCRATCH/issue-67-scope.sh (runs SCRATCH/issue-67-coverage.py --files over the 25 new and modified production files; --compare phase0 for dispatcher.py and context.py; --compare phase0-ts for v1-methods.ts and app.tsx), reading the final-QC reports artifacts/python/coverage.json and artifacts/typescript/coverage/coverage-summary.json
EXIT_CODE: 0
Head: 1ece43763f86ff8d967581a1548ff689cab6291b
Output Summary:
- --files: 27 PASS, 0 FAIL, 0 MISSING (exit 0). Thresholds 85% line, 75% branch.
- --compare phase0: no FAIL (exit 0). --compare phase0-ts: no FAIL (exit 0).
- Source reports: final-qc-pytest.2026-12-05T00-32.md (Head 1ece437) and final-qc-jest.2026-12-05T00-33.md (Head 7ddbe84, same production tree).

## New production files (no pre-change run; judged against the thresholds)

| File | Line | Branch | Verdict |
|---|---|---|---|
| quicken_helper/categories/__init__.py | 100.0% | 100.0% | PASS |
| quicken_helper/categories/binding.py | 100.0% | 100.0% | PASS |
| quicken_helper/categories/content_hash.py | 100.0% | 100.0% | PASS |
| quicken_helper/categories/date_rules.py | 100.0% | 100.0% | PASS |
| quicken_helper/categories/file_store.py | 100.0% | 100.0% | PASS |
| quicken_helper/categories/model.py | 100.0% | 100.0% | PASS |
| quicken_helper/categories/parser.py | 100.0% | 100.0% | PASS |
| quicken_helper/categories/profile.py | 100.0% | 100.0% | PASS |
| quicken_helper/categories/profile_store.py | 100.0% | 100.0% | PASS |
| quicken_helper/categories/references.py | 100.0% | 100.0% | PASS |
| quicken_helper/categories/validator.py | 100.0% | 100.0% | PASS |
| quicken_helper/categories/version_repository.py | 100.0% | 100.0% | PASS |
| quicken_helper/categories/versions.py | 100.0% | 100.0% | PASS |
| quicken_helper/categories/working_copy.py | 100.0% | 100.0% | PASS |
| quicken_helper/sidecar/handlers_categories.py | 100.0% | 100.0% | PASS |
| quicken_helper/sidecar/payloads_categories.py | 100.0% | 100.0% | PASS |
| desktop/renderer/settings/DefinitionStatusPanel.tsx | 100.0% | 100.0% | PASS |
| desktop/renderer/settings/FamilyProfileEditor.tsx | 100.0% | 100.0% | PASS |
| desktop/renderer/settings/SettingsView.tsx | 100.0% | 100.0% | PASS |
| desktop/renderer/settings/SettingsViewHost.tsx | 100.0% | 100.0% | PASS |
| desktop/renderer/settings/familyProfileForm.ts | 100.0% | 100.0% | PASS |
| desktop/renderer/settings/settingsApiAdapter.ts | 100.0% | 100.0% | PASS |
| desktop/renderer/settings/settingsState.ts | 100.0% | 100.0% | PASS |

`desktop/renderer/settings/settingsApi.ts` is type-only (no executable code) and carries no coverage entry, as `jest.config.cjs` states.

New-code coverage (the new files above): line 100.0%, branch 100.0% for every file.

## Modified production files (compared with the Phase 0 baseline)

| File | Phase 0 line -> final | Phase 0 branch -> final | Verdict |
|---|---|---|---|
| quicken_helper/sidecar/dispatcher.py | 100.0% -> 100.0% | 100.0% -> 100.0% | PASS |
| quicken_helper/sidecar/context.py | 100.0% -> 100.0% | 100.0% -> 100.0% | PASS |
| desktop/shared/protocol/v1-methods.ts | 100.0% -> 100.0% | 100.0% -> 100.0% | PASS |
| desktop/renderer/app.tsx | 100.0% -> 100.0% | 100.0% -> 100.0% | PASS |

Repo-wide: Python line 99.42% -> 99.51%, branch 97.9% -> 98.17%; Jest line 100% -> 100%, branch 100% -> 100%.

No `omit`, `exclude`, or `coveragePathIgnorePatterns` entry appears in the `git diff BASE` of `pyproject.toml` (unchanged) or `jest.config.cjs`; no production file is excluded from measurement.
