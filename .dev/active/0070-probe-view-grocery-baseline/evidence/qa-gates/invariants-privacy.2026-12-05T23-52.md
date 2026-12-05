# Invariants and privacy (P6-T6)

Timestamp: 2026-12-05T23-51
Command: env -u VIRTUAL_ENV poetry run python -m scripts.privacy.check_private_data --mode tree (first of the checks listed below)
EXIT_CODE: 0
Head: 87c168720380a163435b4ec2fc5fa786798802ff
Output Summary: 13 local checks, all pass on the head above with a clean tree. `BASE` is the merge base of `origin/epic/all-in-one-helper-integration` and `HEAD`. The first pass, on head `97429315c687196451bbff2158ed4e6f6d22a407`, failed check 8; the cause was fixed in commit `87c168720380a163435b4ec2fc5fa786798802ff` and P6-T1 to P6-T6 were re-run. The CI `Privacy scan` job is pending integration CI and is not part of this task.

## Checks

| # | Check | Command | Exit code | Result |
|---|---|---|---|---|
| 1 | Privacy scanner, tree mode | `env -u VIRTUAL_ENV poetry run python -m scripts.privacy.check_private_data --mode tree` | 0 | PASS: `PRV001=0` to `PRV012=0`, `baselined=3 stale=0`. Every feature path is committed, so the tracked tree holds them; nothing was staged with a repository-wide add. |
| 2 | Privacy scanner, range mode | `env -u VIRTUAL_ENV poetry run python -m scripts.privacy.check_private_data --mode range --base BASE --head HEAD` | 0 | PASS: `PRV001=0` to `PRV012=0`, `baselined=0 stale=0`. |
| 3 | Legacy probe unchanged | `git diff --name-only BASE...HEAD -- quicken_helper/legacy/qdx_probe.py tests/legacy/test_qdx_probe.py tests/legacy/test_qdx_probe_cli.py` | 0 | PASS: no file listed. |
| 4 | No `float` token | Grep, case-insensitive, for `float` in `quicken_helper/grocery/`, `quicken_helper/sidecar/handlers_grocery.py`, `quicken_helper/sidecar/payloads_grocery.py` | 0 | PASS: 0 matches. |
| 5 | No override table or working list tracked | `git ls-files quicken_helper/grocery/data tests/grocery "*.overrides.json" "*grocery-price*" "*grocery-lists*"` | 0 | PASS: the only tracked list file is the synthetic default resource `quicken_helper/grocery/data/grocery-lists.default.json`; no override table and no working list file is tracked. |
| 6 | File size | `sh SCRATCH/issue-70-p6-linecount.sh` (logical lines of the 111 added or modified `.py`, `.ts`, `.tsx`, `.cjs`, `.mjs` files) | 0 | PASS: 0 files above 800 lines; maximum 784. |
| 7 | `v1-methods.ts` line count (D-R12) | same script | 0 | Recorded: `desktop/shared/protocol/v1-methods.ts` has 784 logical lines, inside the 700-line advisory tier (non-blocking Warning) and below the 800-line hard limit. |
| 8 | `common.schema.json` scope | `git diff --numstat BASE...HEAD -- contracts/sidecar-protocol/v1/common.schema.json` and the full diff | 0 | PASS: 76 lines added, 0 removed, in two hunks, each inside a `grocery` settings object (the settings document and the partial changes object). |
| 9 | Existing method schemas unchanged | `git diff --name-status --diff-filter=MDR BASE...HEAD -- contracts/sidecar-protocol/v1/methods` | 0 | PASS: no file listed; the six method schemas in the diff are additions. |
| 10 | Upstream packages unchanged | `git diff --name-only BASE...HEAD -- quicken_helper/categorization quicken_helper/orders quicken_helper/categories quicken_helper/credentials` | 0 | PASS: no file listed. |
| 11 | Storage and settings edits limited | `git diff --name-only BASE...HEAD -- quicken_helper/storage quicken_helper/settings` | 0 | PASS: exactly `quicken_helper/storage/catalog.py`, `quicken_helper/settings/model.py`, `quicken_helper/settings/validation.py`. |
| 12 | No new dependency (NFR-10) | `git diff --name-only BASE...HEAD -- pyproject.toml poetry.lock package-lock.json` and `git diff --numstat BASE...HEAD -- package.json` | 0 | PASS: the three files are unchanged; `package.json` changes one line, the `package:sidecar` script, which gains `--collect-data quicken_helper.grocery`. |
| 13 | Bridge unchanged (NFR-4) | `git diff --name-only BASE...HEAD -- desktop/preload desktop/main desktop/shared/ipc` | 0 | PASS: no file listed; `npm run lint:arch` exited 0 in P6-T2. |

## Finding of the first pass and its remediation

- Check 8 on head `97429315c687196451bbff2158ed4e6f6d22a407`: the diff of `common.schema.json` also removed `"minLength": 1` from the nullable `categorization.model` property in both settings objects. That property is outside the two `grocery` objects and belongs to an upstream child. The removal entered in the P3-T5 commit.
- Remediation: the `BASE` text was restored in commit `87c168720380a163435b4ec2fc5fa786798802ff` (one file, four lines added, two removed). The full pytest and Jest gates pass on that head, including `test_every_example_validates`, `test_dispatcher_messages_validate`, and the settings schema tests.

## Additional observations

- Other files at or above the 500-line guidance tier (no gate): `tests/desktop/contracts/protocol-v1.contract.test.ts` 686, `tests/sidecar/test_sidecar_handlers_grocery.py` 593, `tests/sidecar/test_sidecar_contract.py` 571, `tests/sidecar/sidecar_harness.py` 526. Every new production module is below 500 lines (maximum 485, `quicken_helper/grocery/model.py`).
- User data locations: `quicken_helper/grocery/grocery_settings.py` resolves the list and override paths under the user data directory and reads the optional BLS key from the credential store (`BLS_API_KEY`); no such value is in the repository.
- The scanner ran with generic rules only, because no owner pattern file is supplied locally; the owner patterns apply in the CI `Privacy scan` job (pending integration CI).
