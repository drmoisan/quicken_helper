# storage-settings-foundation (Issue #63)

- Date captured: 2026-12-03
- Author: repository owner
- Status: Promoted -> .dev/active/0063-storage-settings-foundation/ (Issue #63)

- Issue: #63
- Issue URL: https://github.com/drmoisan/quicken_helper/issues/63
- Last Updated: 2026-12-03
- Work Mode: full-feature
- Epic: #62 (all-in-one-helper), integration branch epic/all-in-one-helper-integration

## Problem / Why

The all-in-one helper epic (#62) needs persistent storage for orders, matches, categories, learned rules, and splits, a local settings file, and a secure place for secrets (database password, Claude API key, optional retailer passwords). No storage, settings, or credential layer exists today, and every downstream child of the epic depends on one shared contract (epic decisions E2 and E3). Two privacy-scanner follow-ups from issue #60 also remain open: diff parsing does not unquote git-quoted paths, and the scanner's `git diff` and `git log` calls do not pin their output options, so user git configuration can change the parsed format.

## Proposed Behavior

- `quicken_helper/storage/`: one storage interface with a PostgreSQL 16 engine and a SQLite fallback engine (SQLAlchemy 2.x Core, no ORM, `psycopg` 3 driver). Money is `NUMERIC` on Postgres and decimal text on SQLite, and is always read back as `Decimal`. An ordered, versioned migration framework with a registry that downstream children extend with their own migrations, and a documented pattern for a per-package repository class. SQLite is selected when Postgres is not configured; when Postgres is configured but unreachable, the behavior is specified so that data never silently splits across two engines and no prompt blocks processing.
- `deploy/postgres/compose.yaml`: a dedicated Postgres 16 container with its own named volume, bound to localhost only, with the password supplied from the credential vault, plus a helper that generates the password, stores it in the vault, and starts the container. No other container on the host is reused.
- `quicken_helper/settings/`: a validated JSON settings file in the per-user data directory (`%APPDATA%/quicken_helper/`), typed accessors, and defaults including the order sync start date 2025-01-01. Nothing in the repository holds user settings.
- `quicken_helper/credentials/`: a `CredentialStore` interface backed by the Windows credential vault through `keyring`, with an in-memory fake for tests; entries for the database password, the Claude API key, and optional retailer passwords (off by default, opt-in per retailer).
- Sidecar methods (additive, `protocol_version` stays `1.0`) for settings read and write and storage status, with schemas, examples, and contract tests on the Python and TypeScript sides.
- Privacy scanner: `parse_diff` in `scripts/privacy/sources.py` unquotes git-quoted paths, and every `git diff` or `git log` the scanner runs pins its output options.

## Acceptance Criteria (early draft)

- [ ] A storage interface with SQLite and PostgreSQL engines exists under `quicken_helper/storage/`, and money round-trips as `Decimal` on both engines.
- [ ] Ordered, versioned migrations apply once, in order, through a registry that downstream packages extend.
- [ ] Engine selection uses SQLite when Postgres is not configured and never splits data across two engines when Postgres is configured but unreachable.
- [ ] `deploy/postgres/compose.yaml` defines a dedicated, localhost-bound Postgres 16 service with its own named volume and no committed password; a helper generates and vaults the password and starts the container.
- [ ] A validated settings file in the per-user data directory provides typed accessors and defaults, including an order sync start date of 2025-01-01.
- [ ] A `CredentialStore` interface backed by `keyring` and an in-memory fake store the database password, the Claude API key, and opt-in retailer passwords.
- [ ] Additive sidecar methods for settings read and write and storage status have schemas, examples, and contract tests on both sides.
- [ ] The privacy scanner unquotes git-quoted diff paths and pins the output options of every `git diff` and `git log` it runs.
- [ ] Unit tests use in-memory SQLite and fakes; Postgres tests are integration-marked.

## Constraints & Risks

- Public repository: only synthetic examples; no credentials or personal data in any committed file.
- New dependencies: `sqlalchemy`, `psycopg`, `keyring`.
- Windows target; CI Postgres availability on the Windows runner is uncertain.
- Downstream children rely on the storage and settings contracts exactly.

## Test Conditions to Consider

- [ ] Unit coverage areas: engine selection, decimal round-trip, migration ordering, settings validation, credential fake, sidecar handlers, diff unquoting.
- [ ] Integration scenarios: Postgres engine against a real Postgres 16 (integration lane).
- [ ] CLI/API examples: sidecar request and response examples.

## Next Step

- [ ] Promote to GitHub issue (feature request template)
- [ ] Create `.dev/active/storage-settings-foundation/` folder from the template
