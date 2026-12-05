# Privacy Scan (cycle 2)

Timestamp: 2026-12-05T08-42
Command: env -u VIRTUAL_ENV poetry run python -m scripts.privacy.check_private_data --mode range --base 8145e0421efb369615de4185337fcf3aadf2d78f --head 69299aded91718a469797554f92b6be3213244ff; env -u VIRTUAL_ENV poetry run python -m scripts.privacy.check_private_data --mode tree; git add -- .dev/active/0064-order-model-matcher; env -u VIRTUAL_ENV poetry run python -m scripts.privacy.check_private_data --mode staged
EXIT_CODE: 0
Output Summary: all three runs exit 0 with PRV001 to PRV012 at 0 and no unbaselined finding. Range (merge base of the integration tip and HEAD, which is the integration tip 8145e04, to the merge commit 69299ad): baselined 0, stale 0. Tree: baselined 3, stale 0. Staged (the #64 feature folder after `git add`): baselined 0, stale 0. Owner patterns were not supplied (the local run has no `.privacy-deny-patterns` file), so the generic rules ran; CI supplies owner patterns from its repository secret. No `.qif`, `.csv`, `.db`, or `.sqlite` file is in the range (`git diff --name-only` filter count 0).

| Mode | Exit | Findings (unbaselined) | Baselined | Stale |
|---|---|---|---|---|
| range | 0 | 0 | 0 | 0 |
| tree | 0 | 0 | 3 | 0 |
| staged | 0 | 0 | 0 | 0 |
