# privacy-tree-scan

Timestamp: 2026-12-04T22-18
Command: sh SCRATCH/issue-63-stage.sh; git ls-files -- LICENSE; poetry run python -m scripts.privacy.check_private_data --mode tree (owner patterns not supplied)
EXIT_CODE: 0
Output Summary:
- Staged paths (cached diff against HEAD 583cd38): .dev/active/0063-storage-settings-foundation/ (plan file, deviation-final-qa-restart, coverage-per-file, scope-check, and the final-qc artifacts of passes 2 and 3), quicken_helper/settings/field_checks.py, quicken_helper/settings/validation.py, tests/scripts/privacy/test_privacy_sources.py, tests/settings/test_settings_field_checks.py, tests/storage/test_storage_postgres_container.py
- LICENSE: in the index (git ls-files lists it; staged in [P7-T5] and committed in 583cd38), so the tree scan reads it
- No [P0-T4] path staged ([P0-T4] recorded none); no unstaged or untracked path remains
- Summary: PRV001=0 PRV002=0 PRV003=0 PRV004=0 PRV005=0 PRV006=0 PRV007=0 PRV008=0 PRV009=0 PRV010=0 PRV011=0 PRV012=0 baselined=3 stale=0; owner patterns: not supplied; generic rules only
- The Privacy scan CI job part of AC29 is pending integration CI
