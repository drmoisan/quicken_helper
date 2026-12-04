---
name: all-in-one-epic-review-checks
description: Epic #62 (all-in-one helper) children - integration_only CI handling, and the settings/storage interaction checks that unit tests missed in the #63 review
metadata:
  type: project
---

Epic #62 children run with `child_ci: integration_only`: no child pull request and no workflow run exist at review time, so CI-dependent criteria (new CI jobs, Privacy scan, Postgres round trips) are a blocking `awaiting_ci` finding, not failures. The orchestrator asked for that classification in the #63 review (2026-12-04, head ee63acd).

The #63 review found a defect that 100% coverage did not catch: with an `invalid_file` settings source, `StorageSelector` probes the default SQLite engine and its identity adoption calls `SettingsStore.update`, overwriting the user's invalid file (a `postgres` config becomes `sqlite`). Raised as blocking, autonomous, design scope; US7 unchecked. A reviewer script using `tests/storage/selection_fakes.make_selector` reproduced it in seconds (run with `env -u VIRTUAL_ENV poetry run python <scratch script>`).

**Why:** downstream children (orders, categorizer, splits) build on the selector and settings store; cross-component write paths are where defects hide.
**How to apply:** on later #62 children, check every code path that writes settings or credentials outside an explicit `settings.update`, and check ordering of file writes vs vault side effects (the #63 `update_settings` writes before the retailer-password deletion; Medium note). Also: executors pre-check AC boxes that include a CI half (US2 "on Postgres") - uncheck those as pending-CI. Related: [[review-validator-format]], [[desktop-epic-review-checks]].
