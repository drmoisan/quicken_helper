# follow-ups

Timestamp: 2026-12-04T22-19
Command: none (recorded follow-ups and integration pull request text)
EXIT_CODE: 0
Output Summary:
- Seven follow-up entries, each with a reason, and the Integration Pull Request Statements section.

## Follow-ups

- Runtime loading of `psycopg_binary` and the keyring backend in the frozen sidecar. Reason: unverified risk. Engine and credential-store construction are lazy, so the packaging handshake smoke does not import them, and the explicit `WinVaultKeyring` selection avoids entry-point discovery; loading both in the PyInstaller build has not been exercised.
- Running the Postgres container helper from the packaged desktop build. Reason: follow-up. The helper runs as `python -m quicken_helper.storage.postgres_container` from the development environment only.
- Pinning the Postgres image by digest. Reason: `deploy/postgres/compose.yaml` and the CI service use the `postgres:16` tag, which can move to a new minor release.
- Postgres password rotation. Reason: `POSTGRES_PASSWORD` applies only when the volume is first initialized; rotating the vaulted password needs an `ALTER ROLE` step that is out of scope.
- The `credentials.status` sidecar method for child 5. Reason: child 5 needs to report which credentials are stored without reading them; this child adds the store and policy only.
- Missing-field default decision of [P2-T2]. Reason: the spec does not state whether a settings file that omits a field is invalid; the implementation takes the default for a missing section or field (an older file stays valid) while unknown keys inside a known section stay errors. The owner should confirm this decision.
- Docker installation on the owner's host. Reason: the container helper requires Docker with the Compose plugin and a running engine; without it, `up` exits 1 with remediation text and SQLite remains the engine.

## Integration Pull Request Statements

Text for the integration pull request into `main` (this child opens none):

- Dependency reasons (D8):
  - `sqlalchemy = "^2.1"`: SQL Core layer for the two storage engines and the dialect-specific upsert (E2).
  - `psycopg = {version = "^3.3", extras = ["binary"]}`: PostgreSQL 16 driver used by SQLAlchemy; the binary extra provides Windows wheels without a local libpq (E2).
  - `keyring = "^25.7"`: access to the Windows credential vault for the database password, Claude API key, and opt-in retailer passwords (E3).
- E2 refinement (AC24): SQLite is used when Postgres is not configured; a configured but unreachable Postgres puts storage in the `unavailable` state without falling back to SQLite or prompting (child 1, decision D1). The E2 bullet of `.dev/epics/all-in-one-helper/epic.md` states this.
- CI evidence pending: the CI evidence for AC23 (the `Postgres integration (Linux)` job), the `Privacy scan` CI job part of AC29, and US13, and the first green run of the changed workflow `.github/workflows/ci.yml`, is pending the integration pull request CI run.
