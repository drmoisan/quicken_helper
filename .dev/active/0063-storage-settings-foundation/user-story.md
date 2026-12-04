# `storage-settings-foundation` — User Story

- Issue: #63
- Epic: #62 (all-in-one-helper), child 1, wave 0
- Owner: repository owner
- Status: Ready for planning
- Last Updated: 2026-12-03T17-40
- Spec: `.dev/active/0063-storage-settings-foundation/spec.md`

## Story Statement

- As the desktop application user, I want my orders, matches, categories, and splits stored in a local database that never silently splits across two engines, so that the data I review is complete and consistent.
- As the desktop application user, I want my settings kept in my own data directory and my secrets kept in the Windows credential vault, so that nothing personal is stored in the repository or in plain text.
- As the desktop application user, I want the application to report a storage outage as a status instead of prompting me, so that processing is not blocked and affected work is flagged for review.
- As a developer of a downstream child of the epic, I want a fixed storage, migration, settings, and credential contract, so that I can add my own tables, repository class, and settings reads without editing shared files in parallel with other children.
- As the repository maintainer, I want the privacy scanner to read git-quoted paths correctly and to be unaffected by local git configuration, so that the public repository stays free of personal data.

## Problem / Why

The all-in-one helper epic (#62) needs persistent storage for orders, matches, categories, learned rules, and splits, a local settings file, and a secure place for secrets (database password, Claude API key, optional retailer passwords). No storage, settings, or credential layer exists today, and every downstream child of the epic depends on one shared contract (epic decisions E2 and E3). Two privacy-scanner follow-ups from issue #60 also remain open: diff parsing does not unquote git-quoted paths, and the scanner's `git diff` and `git log` calls do not pin their output options, so user git configuration can change the parsed format.

## Personas & Scenarios

- Persona: Desktop application user (the repository owner using the application on Windows)
  - Uses Quicken for Windows and the quicken_helper desktop application to enrich retailer transactions.
  - Cares about correct amounts to the cent, complete data, and privacy of financial data and credentials.
  - Constraints: a Windows workstation; Docker may or may not be installed; limited time for manual steps.
  - Goals: start the application and have storage work with no configuration; optionally move to Postgres with one command. Frustrations: prompts that block processing, lost or duplicated data, secrets in plain text.
  - Motivation: the epic goal of matched, categorized, and split retailer transactions with little manual work.
- Persona: Downstream child developer (an engineer or agent implementing children 2 to 8)
  - Implements a package such as `quicken_helper/orders/` or `quicken_helper/categorization/`.
  - Cares about a stable, precisely documented contract and tests that run without a database server.
  - Constraints: works in parallel with other children of the same wave; must not edit another child's files.
  - Goals: register migrations in a private namespace, write a repository class, read typed settings, and fetch secrets through one interface. Frustrations: merge conflicts in shared files and ambiguous error behavior.
- Scenario: First start with the default engine
  - The user starts the desktop application for the first time; no settings file exists.
  - The renderer calls `settings.get`, which returns the defaults with `source` equal to `"defaults"`, including an order sync start date of 2025-01-01.
  - The first storage request creates the SQLite file in the user data directory, applies the core migration, writes a storage identity, and records it in `storage.database_id`.
  - `storage.status` reports engine `sqlite` and state `ready`. The user is not asked anything.
- Scenario: Moving to the dedicated Postgres container
  - The user has Docker installed and runs `python -m quicken_helper.storage.postgres_container up`.
  - The helper confirms Docker is running and that no foreign container uses the dedicated name, generates a password, stores it in the Windows credential vault, and starts the container bound to `127.0.0.1` with its own named volume.
  - The helper writes `storage.engine = "postgres"` and the connection settings. Because the new database has a different identity from the stored SQLite identity, `storage.status` reports `identity_mismatch`; the user accepts the new database by clearing `storage.database_id` through the settings method, and the next status check reports `ready`.
  - If Docker is missing, the helper reports the missing prerequisite with remediation text and exits with a non-zero code; nothing is changed.
- Scenario: Postgres is down
  - The container is stopped while `storage.engine` is `postgres`.
  - The next storage request fails to connect within the configured timeout; storage enters `unavailable` with a non-secret detail, and dependent work is flagged instead of written to SQLite.
  - After the container is started again, `storage.status` with `refresh: true` reports `ready`; no data was written to a second engine in between.
- Scenario: A downstream child adds its tables
  - The child 3 developer adds `quicken_helper/orders/migrations.py` with a `register(registry)` function that registers package `quicken_helper.orders` version 1, and adds that function to `MIGRATION_PROVIDERS`.
  - Unit tests build an in-memory database with the registry and exercise `OrdersRepository` using `upsert`, with money columns declared as `ExactDecimal`.
  - A duplicate version or a gap fails fast with a specific error during the test run.

## Acceptance Criteria

- [x] US1: On a first start with no settings file, the application uses SQLite in the user data directory, reports storage `ready`, and asks the user nothing.
- [ ] US2: Every stored amount reads back as an exact `Decimal` equal to the value written, on SQLite and on Postgres, and a value that would need rounding or arrives as a binary float is rejected instead of stored.
- [x] US3: When Postgres is configured but not reachable, storage reports `unavailable` with a non-secret detail, never writes to SQLite, and returns to `ready` after a refresh once the server is reachable.
- [x] US4: A replaced or switched database is detected through the storage identity and reported as `identity_mismatch`, and the user accepts the new database by a settings change rather than a prompt.
- [x] US5: Running the container helper starts a dedicated, localhost-bound Postgres 16 container with its own named volume and a vaulted generated password, never reuses or alters another Compose project's container, and reports missing prerequisites with remediation text and a non-zero exit code.
- [ ] US6: No password, API key, or other secret appears in a committed file, argv, log record, settings file, or sidecar response.
- [x] US7: Settings live in the per-user data directory, are validated on load, provide every documented default including an order sync start date of 2025-01-01, and an invalid file is reported with its errors while the defaults are used and the file is left unchanged.
- [x] US8: Settings updates are partial, validated before writing, and atomic, so a failed write leaves the previous settings file intact.
- [x] US9: Retailer passwords are stored only for a retailer the user has opted in, and turning the opt-in off removes the stored password.
- [x] US10: The desktop application can read settings, update settings, and read storage status through the sidecar methods `settings.get`, `settings.update`, and `storage.status`, with schemas, examples, and contract tests on the Python and TypeScript sides, and no existing method changes.
- [x] US11: A downstream child can register its own migrations in its own package namespace, add one provider entry, and follow the documented repository-class pattern; migrations apply once, in order, atomically, and a database newer than the code is refused.
- [ ] US12: The privacy scanner reports correct paths for git-quoted file names and for names containing spaces, and its git output format does not depend on the user's git configuration.
- [ ] US13: Postgres-specific behavior is verified by integration-marked tests in a Linux CI job, while unit tests run on in-memory SQLite and fakes without temporary files, network, Docker, or the credential vault. (pending integration CI)
- [ ] US14: The epic narrative for E2 and the repository guidance in `CLAUDE.md` describe the delivered storage behavior, CI job, and packages.

## Non-Goals

- No renderer settings panel or other renderer UI (child 2 owns `desktop/renderer/settings/` per E14).
- No downstream domain tables, repositories, or migrations beyond the core `storage_identity` table.
- No data migration or copy between SQLite and Postgres; switching engines is a deliberate settings change.
- No rotation of the Postgres password after the volume is initialized.
- No running of the container helper from the packaged desktop build (the build does not ship `deploy/`; recorded follow-up).
- No sidecar method that reads or writes a secret; a credentials status method is left to child 5.
- No Alembic, ORM, or settings-validation library.
- No Postgres service on the Windows CI runner, and no local run of the integration lane.
- No background service or automatic retry loop for an unavailable database.
