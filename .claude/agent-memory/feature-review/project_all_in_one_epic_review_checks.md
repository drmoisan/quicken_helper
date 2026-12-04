---
name: all-in-one-epic-review-checks
description: Epic #62 (all-in-one helper) children - integration_only CI criteria are non-blocking pending items (not awaiting_ci), and the settings/storage interaction checks that unit tests missed in the #63 review
metadata:
  type: project
---

Epic #62 children run in fast mode with `child_ci: integration_only`: no child pull request and no workflow run exist, and the child never dispatches `CI`. The #63 re-audit (2026-12-04T22-52, head e620a83) records CI-dependent criteria (new CI jobs, Privacy scan, Postgres round trips) as **non-blocking pending-integration-CI items**, verdict PASS, no remediation-inputs file. The cycle-0 #63 review (head ee63acd) had recorded them as a blocking `awaiting_ci` finding; that was reversed because `.claude/skills/orchestrate/SKILL.md` (Child CI opt-out and Fast mode paragraphs) says CI-dependent AC "do not block the child's DONE" and `local_qc_gate` replaces `ci_gate`, so `AWAITING_CI` would wait for a run that never comes for the child head. Leave those AC unchecked; the run happens on the integration PR into `main`.

The #63 cycle-0 review found a defect that 100% coverage did not catch: with an `invalid_file` settings source, `StorageSelector` probed the default SQLite engine and identity adoption called `SettingsStore.update`, overwriting the invalid file. Fixed in cycle 1 (`SettingsStore.source()`, guard in `_probe`, invalidate after an update over an invalid file). A reviewer script using `tests/storage/selection_fakes.make_selector` reproduces such paths in seconds (run with `env -u VIRTUAL_ENV poetry run python <scratch script>`); pytest must go through the launcher `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest <files>` (a hook blocks direct `poetry run pytest`).

Open non-blocking notes after #63: `update_settings` writes before the retailer-password deletion (Medium); after an invalid load, `previous` is defaults so a vaulted retailer password is not deleted (Low).

**Why:** downstream children (orders, categorizer, splits) build on the selector and settings store; cross-component write paths are where defects hide.
**How to apply:** on later #62 children, check every code path that writes settings or credentials outside an explicit `settings.update`, and ordering of file writes vs vault side effects. `artifacts/pr_context.*` are often stale after a remediation cycle and the repo has no collector; use `git diff <merge-base>..HEAD` and say so. Executors pre-check AC boxes that include a CI half (US2 "on Postgres") - uncheck those as pending-CI. Related: [[review-validator-format]], [[desktop-epic-review-checks]].
