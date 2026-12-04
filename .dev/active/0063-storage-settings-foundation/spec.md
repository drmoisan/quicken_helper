# storage-settings-foundation — Spec

- **Issue:** #63
- **Parent (optional):** #62 (all-in-one-helper), child 1, wave 0
- **Owner:** repository owner
- **Last Updated:** 2026-12-03T17-40
- **Status:** Ready for planning
- **Version:** 1.0
- **Research:** `.dev/active/0063-storage-settings-foundation/research/research.2026-12-03T17-10.md`

## Overview

The all-in-one helper epic (#62) needs persistent storage for orders, matches, categories, learned rules, and splits, a local settings file, and a secure place for secrets (database password, Claude API key, optional retailer passwords). No storage, settings, or credential layer exists today, and every downstream child of the epic depends on one shared contract (epic decisions E2 and E3). Two privacy-scanner follow-ups from issue #60 also remain open: diff parsing does not unquote git-quoted paths, and the scanner's `git diff` and `git log` calls do not pin their output options, so user git configuration can change the parsed format.

This child delivers the foundation packages `quicken_helper/storage/`, `quicken_helper/settings/`, and `quicken_helper/credentials/`, the Postgres container definition and its helper, the sidecar methods `settings.get`, `settings.update`, and `storage.status`, a Linux CI job for the Postgres integration lane, and the two privacy-scanner fixes.

### Epic Decisions

- Implemented: E1 (the `storage/`, `settings/`, and `credentials/` packages), E2 (storage layer, refined as recorded in D1 below), E3 (settings, credentials, privacy-scanner follow-ups), E12 (additive sidecar methods), E13 (`sqlalchemy`, `psycopg`, `keyring`).
- Served: E6 (idempotent upsert helper, `orders.sync_start_date`), E7 and E10 (retailer settings and opt-in retailer passwords), E8 (Claude API key entry, `categorization.*` settings), E9 (`splits.mode`), E11 (`grocery.analysis_enabled`), E14 (renderer-visible settings methods for the child 2 settings panel).
- Owner Rules apply: no personal data, exact decimals, no blocking prompt, Windows target, per-file coverage thresholds, tests without temporary files, real waits, or network.

## Decisions

Each entry is a recorded planner decision fixed by the orchestrator for this spec.

- **D1 Engine selection.** SQLite is used when Postgres is not configured (setting `storage.engine`, default `"sqlite"`). When `storage.engine` is `"postgres"` and the server cannot be reached within the bounded connect timeout, storage enters the `unavailable` state, re-probes on demand, never opens SQLite in that state, and never prompts; dependent work is flagged instead. A storage identity row plus the stored `storage.database_id` setting detects a replaced or switched database. Reason: an automatic SQLite fallback would silently split data across two engines, and a foreground retry loop or prompt would block processing, which the Owner Rules prohibit. This narrows the E2 phrase "or not reachable"; the epic permits a refinement only with the narrative updated in the same change, so the implementation edits E2 in `.dev/epics/all-in-one-helper/epic.md` (AC24).
- **D2 Migrations.** A small in-house ordered, versioned registry keyed by package namespace and version; no Alembic. It detects duplicates, version gaps, and a database newer than the code; a re-run applies nothing; each migration is atomic. Reason: Alembic is a dependency outside E13, its single revision graph does not express independent per-package histories without branch labels, and it needs an on-disk script directory that the frozen sidecar would have to bundle.
- **D3 Money.** One exact-decimal column type: `NUMERIC(p, s)` on Postgres and decimal text on SQLite, read back as `Decimal`, rejecting `float` input and any value that would need rounding. Reason: E2 and the Owner Rule on exact decimals; SQLAlchemy's plain `Numeric` on SQLite stores binary floating point.
- **D4 Container.** `deploy/postgres/compose.yaml` defines a uniquely named project, container, and named volume, binds the port to `127.0.0.1` only, and reads the password from an environment variable that the helper supplies at run time from the credential vault. The helper is a Python module with injected process-runner and credential-store seams, so unit tests never run Docker, and it never reuses or touches a container of another Compose project. Reason: E2 ("never reuse other containers"), the public-repository rule (no committed password), and testability; the repository has no PowerShell coverage job in CI.
- **D5 CI.** A Linux job runs a Postgres 16 service container and executes the integration-marked Postgres tests, with no password literal committed. The Windows unit job carries coverage. Reason: GitHub service containers require a Linux runner, and the Windows image provides only a stopped Postgres 17. `CLAUDE.md` `## Trunk and CI` and `## Architecture` are updated in the same change (AC22).
- **D6 Renderer.** No renderer settings surface in this child; E14 assigns `desktop/renderer/settings/` to child 2. TypeScript changes are limited to `desktop/shared/protocol/v1-methods.ts` and the protocol contract tests. Reason: avoids a file-ownership conflict with child 2.
- **D7 Privacy scanner.** `parse_diff` in `scripts/privacy/sources.py` unquotes git C-style quoted paths and strips the trailing tab git appends to a `+++` name that contains a space; every `git diff` and `git log` call the scanner runs pins its output options (listed under Implementation Strategy). Reason: E3; user configuration must not change the parsed format.
- **D8 Dependencies.** `sqlalchemy`, `psycopg` with the `binary` extra, and `keyring` are added to the main dependency group; the pull request body carries the one-line reasons listed under Implementation Strategy. Reason: E13.
- **D9 Tests.** Unit tests use in-memory SQLite and fakes, no temporary files, no network, and no real waits. Postgres tests are integration-marked and run only in CI. Coverage thresholds from `CLAUDE.md` apply per new or modified production file. Reason: E2, Owner Rules, and the repository unit-test policy.
- **D10 Identity row writer (refinement of the research).** The core migration creates the `storage_identity` table; the storage selector writes the single identity row on first initialization with an injected identifier factory. Reason: migrations receive only a `Connection`, and an injected factory keeps identity creation deterministic in tests.
- **D11 Settings validation without a new dependency.** Settings are frozen dataclasses with explicit validation functions; no `pydantic`. Reason: E13 lists no settings dependency.

## Behavior

### Storage (`quicken_helper/storage/`)

- One `Database` object wraps one SQLAlchemy 2.x Core `Engine`. Repositories receive a `Database` and never create engines. No ORM is used.
- SQLite file engine: `sqlite+pysqlite` with the connect argument `autocommit=False` (Python 3.12+ transaction control, so DDL is transactional), and a `connect` listener that sets `PRAGMA foreign_keys=ON` and, for file databases, `PRAGMA journal_mode=WAL`.
- SQLite in-memory engine (tests): `StaticPool` with `check_same_thread=False` and `autocommit=False`, so every thread sees one database.
- Postgres engine: `postgresql+psycopg` URL built with `URL.create`, host and port from settings, password from the credential store, `connect_timeout` from settings, `pool_pre_ping=True`. Logged URLs use `render_as_string(hide_password=True)`. Engine creation does not connect.
- Money columns use `ExactDecimal(precision, scale)`; see D3 and Data & State.
- Engine selection, probing, and identity checking follow D1; states are listed under Data & State.

### Migrations

- Each package registers ordered migrations `(package, version)` starting at version 1 in its own namespace. The core package `quicken_helper.storage` is always ordered first. Packages may declare `depends_on` other packages; order is topological with ties broken by package name, then by version.
- Each migration runs in one transaction together with the insertion of its `schema_migrations` row; a failure rolls back that migration and stops the run, leaving later migrations unapplied.
- A second run against an up-to-date database applies nothing.
- A database containing a `(package, version)` row that the registry does not contain is newer than the code: the runner raises `SchemaAheadError`, applies nothing, and the storage state becomes `schema_ahead`.
- Migrations are frozen DDL: each `upgrade` builds its own `MetaData` and `Table` objects or issues explicit DDL, and does not import the package's live `schema.py` tables.

### Settings (`quicken_helper/settings/`)

- Settings are a JSON file `settings.json` in the per-user data directory. Data directory precedence: explicit override argument, then the `QUICKEN_HELPER_DATA_DIR` environment variable (non-blank), then `%APPDATA%/quicken_helper`, then on non-Windows hosts `$XDG_DATA_HOME/quicken_helper` or `~/.local/share/quicken_helper`.
- A missing file yields the defaults (`source = "defaults"`) and writes nothing. An invalid file yields the defaults in memory with every validation error listed (`source = "invalid_file"`), is logged at WARNING, and is not overwritten until the next successful update. While the source is `invalid_file`, storage reports `unavailable` with detail `settings file is invalid`, opens no engine, and writes no setting. Unknown top-level keys are preserved on write and logged; unknown keys inside a known section are validation errors.
- An update applies a partial change set, validates the merged result, and writes atomically (write `settings.json.tmp` in the same directory, flush, `os.replace`). A failed write leaves the previous file intact.
- No file in the repository holds user settings.

### Credentials (`quicken_helper/credentials/`)

- Secrets are read and written only through the `CredentialStore` protocol. The production adapter wraps `keyring`; on Windows the composition root selects `keyring.backends.Windows.WinVaultKeyring` explicitly.
- Stored retailer passwords are off by default. Storing one when `retailers.<id>.store_password` is `false` raises `CredentialPolicyError` and stores nothing. A settings update that turns the flag from `true` to `false` deletes the stored retailer password.
- Secrets never appear in logs, exception messages, settings, argv, or sidecar responses.

### Postgres container

- `deploy/postgres/compose.yaml` defines the dedicated service (shape under API / CLI Surface).
- `python -m quicken_helper.storage.postgres_container up` checks Docker, checks container ownership, reads or generates the vaulted password, starts the container with the password only in the child-process environment, waits for health, and writes the Postgres connection settings and `storage.engine = "postgres"`. `status` reports whether the owned container exists and is running. Failures are reported with remediation text and a non-zero exit code; there is no prompt.

### Sidecar

- `settings.get`, `settings.update`, and `storage.status` are synchronous, non-control methods (busy-gated with -32007 like every other non-control method). The handshake `methods` list grows by these names; `protocol_version` stays `1.0`; no existing method changes.
- Foundation services (settings store, credential store, storage selector) are built lazily on first use; nothing connects or imports the Postgres driver at sidecar start or handshake.

### Privacy scanner

- Quoted names in `+++ "b/..."`, `rename to "..."`, and `Binary files "a/..." and "b/..." differ` headers are unquoted per git `quote.c` `unquote_c_style`; a malformed quoted name raises `DiffParseError`, which the CLI maps to exit code 2.
- An unquoted `+++` name ending in one tab has that tab removed.
- With `--no-renames` pinned, a renamed file is scanned as a deletion plus a full addition, so its full content is checked.

## Inputs / Outputs

- Inputs:
  - Environment: `QUICKEN_HELPER_DATA_DIR` (optional data-directory override), `APPDATA`, `XDG_DATA_HOME`.
  - Files: `<data dir>/settings.json` (user settings), `<data dir>/quicken_helper.sqlite3` (default SQLite file).
  - Credential vault entries (keys under Data & State).
  - Container helper: `QUICKEN_HELPER_DB_PASSWORD` and `QUICKEN_HELPER_DB_PORT` are set by the helper in the Compose child-process environment only; they are never read from or written to a file.
  - Integration tests: `QUICKEN_HELPER_TEST_POSTGRES_URL` (CI only; tests skip with a reason when it is unset).
- Outputs:
  - Settings file writes (atomic), SQLite database file, Postgres schema and rows, `schema_migrations` and `storage_identity` tables.
  - Log records: settings load source and validation errors (WARNING for an invalid file), storage state transitions with non-secret `detail`, applied migrations at INFO. No secret is logged.
- Config keys and defaults (`schema_version` 1):

| Key | Type and constraint | Default | Consumer |
|---|---|---|---|
| `storage.engine` | `"sqlite"` or `"postgres"` | `"sqlite"` | E2 |
| `storage.sqlite_path` | path string or `null` | `null` (data-dir default file) | E2 |
| `storage.postgres.host` | non-empty string | `"127.0.0.1"` | E2 |
| `storage.postgres.port` | integer 1..65535 | `55432` | E2 |
| `storage.postgres.database` | non-empty string | `"quicken_helper"` | E2 |
| `storage.postgres.user` | non-empty string | `"quicken_helper"` | E2 |
| `storage.postgres.connect_timeout_seconds` | integer 1..60 | `5` | D1 |
| `storage.database_id` | string or `null` | `null` | D1 |
| `orders.sync_start_date` | ISO date string `YYYY-MM-DD` | `"2025-01-01"` | E6 |
| `retailers.amazon.store_password` | boolean | `false` | E3, E7 |
| `retailers.target.store_password` | boolean | `false` | E3, E10 |
| `retailers.walmart.store_password` | boolean | `false` | E3, E10 |
| `categorization.model` | non-empty string or `null` | `null` (child 5 sets the researched default) | E8 |
| `categorization.confidence_threshold` | decimal string in 0..1 | `"0.80"` | E8 |
| `splits.mode` | `"per_category_tag"` or `"per_item"` | `"per_category_tag"` | E9 |
| `grocery.analysis_enabled` | boolean | `true` | E11 |

- Versioning and compatibility: protocol additions are additive (E12). Settings carry `schema_version: 1`; a downstream child that refines a default states it in its own spec. Unknown top-level keys survive a round trip so an older build does not drop keys written by a newer one.

## API / CLI Surface

All module paths are repository-relative. Signatures are the contract downstream children rely on; private helpers are not listed.

### `quicken_helper/storage/errors.py`

- `class StorageError(Exception)`: base of every storage error.
- `class StorageUnavailableError(StorageError)`: storage is not in the `ready` state; attribute `status: StorageStatus`.
- `class InvalidMoneyValueError(StorageError, ValueError)`: NaN, infinity, a value that needs rounding at the column scale, or a value whose integer digits exceed `precision - scale`.
- `class MigrationError(StorageError)` with subclasses `DuplicateMigrationError`, `MigrationGapError`, `MigrationOrderError` (unknown package, unknown or cyclic dependency, migration registered for an unregistered package, invalid package name or version), and `SchemaAheadError` (attribute `unknown: tuple[SchemaVersion, ...]`).

### `quicken_helper/storage/types.py`

- `class ExactDecimal(TypeDecorator[Decimal])`: `__init__(self, precision: int, scale: int)`; `impl = Numeric`; `cache_ok = True`.
  - Dialect implementation: `Numeric(precision, scale, asdecimal=True)` on PostgreSQL, `String()` on SQLite.
  - Bind: `float`, `bool`, `int`, and every other non-`Decimal` value raise `TypeError`; NaN, infinity, inexact quantization, and precision overflow raise `InvalidMoneyValueError`; the value is quantized to `scale` with the `Inexact` trap enabled; SQLite receives `format(value, "f")` (never exponent form), PostgreSQL receives the quantized `Decimal`. `None` binds as SQL `NULL`.
  - Result: SQLite text becomes `Decimal(text)`; PostgreSQL returns `Decimal`. `Decimal("1.1")` stored at scale 2 reads back as `Decimal("1.10")` on both engines.

### `quicken_helper/storage/engines.py`

- `def create_sqlite_engine(path: Path) -> Engine`
- `def create_memory_engine() -> Engine`
- `def postgres_url(settings: PostgresSettings, password: str) -> URL`
- `def create_postgres_engine(settings: PostgresSettings, password: str) -> Engine`
- `class EngineFactory(Protocol)`: `sqlite(self, path: Path) -> Engine`; `postgres(self, settings: PostgresSettings, password: str) -> Engine`. `DefaultEngineFactory` implements it with the functions above.

### `quicken_helper/storage/database.py`

- `class Database`: `__init__(self, engine: Engine)`; `transaction(self) -> AbstractContextManager[Connection]` (one `engine.begin()` transaction); property `dialect_name -> Literal["sqlite", "postgresql"]`; `dispose(self) -> None`.
- `def create_memory_database(registry: MigrationRegistry | None = None, *, clock: Callable[[], datetime] | None = None) -> Database`: builds an in-memory database and, when a registry is supplied, applies it; intended for downstream unit tests.

### `quicken_helper/storage/upsert.py`

- `def upsert(connection: Connection, table: Table, rows: Sequence[Mapping[str, object]], *, key_columns: Sequence[str], update_columns: Sequence[str] | None = None) -> None`: dialect-specific `INSERT ... ON CONFLICT (key_columns) DO UPDATE`; `update_columns=None` updates every non-key column present in the rows; an empty `rows` is a no-op; an unknown dialect raises `StorageError`.

### `quicken_helper/storage/migrations.py`

- `@dataclass(frozen=True) class Migration`: `package: str` (dotted name beginning `quicken_helper.`), `version: int` (>= 1), `description: str`, `upgrade: Callable[[Connection], None]`.
- `@dataclass(frozen=True) class SchemaVersion`: `package: str`, `version: int`.
- `class MigrationRegistry`:
  - `register_package(self, package: str, *, depends_on: Sequence[str] = ()) -> None`: a repeated registration raises `MigrationOrderError`.
  - `register(self, migration: Migration) -> None`: a repeated `(package, version)` raises `DuplicateMigrationError`; an unregistered package raises `MigrationOrderError`.
  - `ordered(self) -> tuple[Migration, ...]`: validates and returns the run order; a non-contiguous version sequence raises `MigrationGapError`; an unknown or cyclic dependency raises `MigrationOrderError`.
- `class MigrationRunner`: `__init__(self, *, clock: Callable[[], datetime])`; `applied(self, database: Database) -> tuple[SchemaVersion, ...]`; `apply(self, database: Database, registry: MigrationRegistry) -> tuple[Migration, ...]` returns the migrations applied in this run (empty when up to date).
- Version table: `schema_migrations(package TEXT, version INTEGER, description TEXT, applied_at TEXT, PRIMARY KEY (package, version))`, created by the runner; `applied_at` is the injected clock's UTC ISO 8601 value.

### `quicken_helper/storage/catalog.py`

- `CORE_PACKAGE = "quicken_helper.storage"`.
- `def register(registry: MigrationRegistry) -> None`: registers the core package and its version 1 migration, which creates `storage_identity(id TEXT PRIMARY KEY, engine TEXT NOT NULL, created_at TEXT NOT NULL)`.
- `MIGRATION_PROVIDERS: tuple[Callable[[MigrationRegistry], None], ...]`: the explicit provider list; it contains the core `register` only in this child. A downstream package adds exactly one entry, its own `<package>.migrations.register`.
- `def build_registry() -> MigrationRegistry`: runs every provider in tuple order.

Downstream registration pattern (child 3 example):

```python
# quicken_helper/orders/migrations.py
PACKAGE = "quicken_helper.orders"

def register(registry: MigrationRegistry) -> None:
    registry.register_package(PACKAGE, depends_on=(CORE_PACKAGE,))
    registry.register(Migration(PACKAGE, 1, "create orders tables", _create_orders_v1))
```

Table names carry the last package segment as a prefix (`orders_order`, `categories_definition_version`, `categorization_learned_rule`); the core package owns `schema_migrations` and `storage_identity`.

### `quicken_helper/storage/selection.py`

- `StorageEngineName = Literal["sqlite", "postgres"]`.
- `StorageState = Literal["ready", "not_initialized", "unavailable", "schema_ahead", "identity_mismatch"]`.
- `@dataclass(frozen=True) class StorageStatus`: `engine: StorageEngineName`, `state: StorageState`, `detail: str | None` (non-secret), `schema_versions: tuple[SchemaVersion, ...]`, `credential_store: Literal["available", "unavailable"]`.
- `class StorageSelector`: `__init__(self, *, settings: SettingsStore, credentials: CredentialStore, engines: EngineFactory, registry: MigrationRegistry, data_dir: Path, clock: Callable[[], datetime], id_factory: Callable[[], str])`.
  - `cached_status(self) -> StorageStatus`: returns the last status without probing (`not_initialized` before the first probe).
  - `status(self, *, refresh: bool = False) -> StorageStatus`: probes once when no probe has run or when `refresh` is true; otherwise returns the cached status.
  - `database(self) -> Database`: returns the ready `Database`; when the state is not `ready` it re-probes once and raises `StorageUnavailableError` if the state is still not `ready`.
  - `invalidate(self) -> None`: disposes the current engine and resets the state to `not_initialized`; called after a settings update that changes `storage.*`, and after any successful settings update made while the settings source was `invalid_file`, so a status cached for the invalid file is not reported once the file is replaced.
  - A probe connects, applies pending migrations, and checks identity. It is serialized by a lock, performs no retry loop, and is bounded by `connect_timeout_seconds`.

### `quicken_helper/storage/postgres_container.py`

- `COMPOSE_PROJECT = "quicken-helper-postgres"`, `CONTAINER_NAME = "quicken-helper-postgres"`, `VOLUME_NAME = "quicken-helper-pgdata"`, `PASSWORD_ENV = "QUICKEN_HELPER_DB_PASSWORD"`, `PORT_ENV = "QUICKEN_HELPER_DB_PORT"`.
- `@dataclass(frozen=True) class ProcessResult`: `exit_code: int`, `stdout: str`, `stderr: str`.
- `ProcessRunner = Callable[[Sequence[str], Mapping[str, str]], ProcessResult]` (argv with resolved executable, extra environment).
- `def default_process_runner(argv: Sequence[str], extra_env: Mapping[str, str]) -> ProcessResult`: thin `subprocess.run` wrapper (no shell, captured output, `check=False`).
- `class ContainerError(Exception)` with subclasses `DockerNotFoundError`, `DockerEngineUnavailableError`, `ContainerOwnershipError`, `VaultPasswordMissingError`, `ComposeFailedError`. Messages contain remediation text and no secret.
- `class PostgresContainerHelper`: `__init__(self, *, runner: ProcessRunner, which: Callable[[str], str | None], credentials: CredentialStore, settings: SettingsStore, password_factory: Callable[[], str], compose_path: Path)`; `up(self) -> None`; `status(self) -> Literal["running", "stopped", "absent"]`.
- `def main(argv: Sequence[str] | None = None) -> int`: subcommands `up` and `status`; exit 0 on success, 1 on `ContainerError`, 2 on a usage error.

`deploy/postgres/compose.yaml`:

```yaml
name: quicken-helper-postgres
services:
  postgres:
    image: postgres:16
    container_name: quicken-helper-postgres
    restart: unless-stopped
    environment:
      POSTGRES_USER: quicken_helper
      POSTGRES_DB: quicken_helper
      POSTGRES_PASSWORD: ${QUICKEN_HELPER_DB_PASSWORD:?QUICKEN_HELPER_DB_PASSWORD is supplied by the helper from the credential vault}
    ports:
      - "127.0.0.1:${QUICKEN_HELPER_DB_PORT:-55432}:5432"
    volumes:
      - quicken-helper-pgdata:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U quicken_helper -d quicken_helper"]
      interval: 5s
      timeout: 3s
      retries: 10
volumes:
  quicken-helper-pgdata:
    name: quicken-helper-pgdata
```

`up` flow: resolve `docker` with `which` (absent: `DockerNotFoundError`); `docker info` (non-zero: `DockerEngineUnavailableError`); `docker ps -a --filter name=^quicken-helper-postgres$ --format {{.Label "com.docker.compose.project"}}` (a container of that name whose project label differs: `ContainerOwnershipError`); read the vaulted password, and when absent run `docker volume inspect quicken-helper-pgdata` (volume absent: generate with `password_factory`, which defaults to `secrets.token_urlsafe(32)` in `main`, and store it; volume present: `VaultPasswordMissingError`); `docker compose -f <compose path> -p quicken-helper-postgres up -d --wait` with `QUICKEN_HELPER_DB_PASSWORD=<generated>` in the extra environment only (non-zero: `ComposeFailedError`); write `storage.engine = "postgres"` and the `storage.postgres.*` connection settings.

### `quicken_helper/settings/`

- `paths.py`: `SETTINGS_FILE_NAME = "settings.json"`, `SQLITE_FILE_NAME = "quicken_helper.sqlite3"`, `DATA_DIR_ENV = "QUICKEN_HELPER_DATA_DIR"`; `def resolve_data_dir(environ: Mapping[str, str], *, override: Path | None = None, home: Path | None = None, is_windows: bool | None = None) -> Path`; raises `SettingsPathError` when no location resolves.
- `model.py`: frozen dataclasses `Settings(schema_version, storage, orders, retailers, categorization, splits, grocery, extra)`, `StorageSettings(engine, sqlite_path, postgres, database_id)`, `PostgresSettings(host, port, database, user, connect_timeout_seconds)`, `OrdersSettings(sync_start_date: date)`, `RetailersSettings(amazon, target, walmart)` of `RetailerSettings(store_password: bool)`, `CategorizationSettings(model: str | None, confidence_threshold: Decimal)`, `SplitsSettings(mode)`, `GrocerySettings(analysis_enabled: bool)`; `extra: Mapping[str, object]` holds preserved unknown top-level keys. `RetailerId = Literal["amazon", "target", "walmart"]`; `RETAILER_IDS`; `DEFAULT_SETTINGS: Settings`; `def retailer_settings(settings: Settings, retailer_id: RetailerId) -> RetailerSettings`.
- `validation.py`: `@dataclass(frozen=True) class FieldError(field: str, reason: str)` (`field` is the dotted key); `class SettingsValidationError(ValueError)` with `errors: tuple[FieldError, ...]`; `def parse_settings(document: object) -> Settings`; `def settings_to_document(settings: Settings) -> dict[str, object]`; `def apply_changes(settings: Settings, changes: Mapping[str, object]) -> Settings` (partial merge, then full validation).
- `store.py`: `class SettingsFileSystem(Protocol)`: `exists(path) -> bool`, `read_text(path) -> str`, `write_text_atomic(path, text) -> None`, `make_dirs(path) -> None`; `LocalSettingsFileSystem` (production adapter); `InMemorySettingsFileSystem` (fake, shipped in production code for downstream tests); `class SettingsIOError(OSError)`; `@dataclass(frozen=True) class SettingsSnapshot(settings: Settings, source: Literal["file", "defaults", "invalid_file"], errors: tuple[FieldError, ...])`; `class SettingsStore`: `__init__(self, *, path: Path, file_system: SettingsFileSystem)` (no default file system), `load(self) -> SettingsSnapshot`, `current(self) -> Settings`, `source(self) -> SettingsSource` (the source of the last load, loading on the first call; `"file"` after a successful update), `update(self, changes: Mapping[str, object]) -> SettingsSnapshot`.

### `quicken_helper/credentials/`

- `store.py`: `@dataclass(frozen=True) class CredentialKey(service: str, username: str)`; `class CredentialStore(Protocol)`: `get(self, key: CredentialKey) -> str | None`, `set(self, key: CredentialKey, secret: str) -> None`, `delete(self, key: CredentialKey) -> None` (an absent entry is not an error); `class InMemoryCredentialStore`; `class CredentialStoreUnavailableError(Exception)`; `class CredentialPolicyError(Exception)`.
- Keys (fixed labels; usernames are never personal data):
  - `DATABASE_PASSWORD_KEY = CredentialKey("quicken_helper/database", "postgres")`
  - `CLAUDE_API_KEY = CredentialKey("quicken_helper/anthropic", "api_key")`
  - `def retailer_password_key(retailer_id: RetailerId) -> CredentialKey` returns `CredentialKey(f"quicken_helper/retailer/{retailer_id}", "password")`; an unknown identifier raises `ValueError`.
- `policy.py`: `def set_retailer_password(store: CredentialStore, settings: Settings, retailer_id: RetailerId, secret: str) -> None` (raises `CredentialPolicyError` when not opted in); `def apply_retailer_password_policy(store: CredentialStore, previous: Settings, current: Settings) -> None` (deletes the password of each retailer whose flag changed from `true` to `false`).
- `keyring_store.py`: `class KeyringApi(Protocol)` with `get_password`, `set_password`, `delete_password`; `class KeyringCredentialStore`: `__init__(self, api: KeyringApi)` (no default); `keyring.errors.KeyringError` maps to `CredentialStoreUnavailableError`, `PasswordDeleteError` on delete is treated as absent; `def default_keyring_api() -> KeyringApi` is called only by composition roots.

### Sidecar methods (`contracts/sidecar-protocol/v1/`)

| Method | Params | Result | Errors |
|---|---|---|---|
| `settings.get` | `{}` (`common.schema.json#/$defs/empty_params`) | `{"settings": <settings>, "source": "file" \| "defaults" \| "invalid_file", "errors": [{"field": string, "reason": string}]}` | -32003 `io_error` when the file exists but cannot be read (`data.reason`) |
| `settings.update` | `{"changes": <settings_changes>}` | `{"settings": <settings>}` | -32602 with `data.param` = `changes.<dotted key>` and `data.reason`; -32003 for a write failure |
| `storage.status` | `{"refresh"?: boolean}` (default `false`) | `{"engine": "sqlite" \| "postgres", "state": <state>, "detail": string \| null, "schema_versions": [{"package": string, "version": integer}], "credential_store": "available" \| "unavailable"}` | envelope errors only |

- `<settings>` and `<settings_changes>` are `common.schema.json` `$defs/settings` and `$defs/settings_changes`; `settings_changes` makes every section and field optional; both use `additionalProperties: false` at every level, except that `settings` permits preserved unknown top-level keys only through the store, not through the protocol. Decimals are `common.schema.json#/$defs/decimal` strings; dates are `YYYY-MM-DD` strings.
- No method accepts or returns a secret.
- Example (synthetic):
  - Request: `{"jsonrpc": "2.0", "id": 7, "method": "storage.status", "params": {"refresh": true}}`
  - Response: `{"jsonrpc": "2.0", "id": 7, "result": {"engine": "postgres", "state": "unavailable", "detail": "connection refused at 127.0.0.1:55432", "schema_versions": [], "credential_store": "available"}}`
- Wiring: `quicken_helper/sidecar/handlers_settings.py` exports `SETTINGS_HANDLERS: dict[str, Handler]`, merged in `Dispatcher.__init__`. `SidecarServices` gains `read_settings: Callable[[], SettingsSnapshot]`, `update_settings: Callable[[Mapping[str, object]], SettingsSnapshot]`, `storage_status: Callable[[bool], StorageStatus]`, with lazy module-level defaults in `quicken_helper/sidecar/foundation_services.py`. That module also exports `def storage_error_to_rpc(error: StorageUnavailableError) -> RpcError`, which returns -32002 `invalid_state` with `data.required = "storage"`; downstream handlers use it so that storage outages flag work instead of prompting.
- TypeScript: `desktop/shared/protocol/v1-methods.ts` gains `SettingsDocument`, `SettingsChanges`, `SettingsGetResult`, `SettingsUpdateParams`, `SettingsUpdateResult`, `StorageStatusParams`, `StorageStatusResult`, and the three `MethodMap` entries. `RENDERER_METHOD_ALLOWLIST` admits them automatically (no `system.` prefix).

## Data & State

- Invariants:
  - Money is `Decimal` in Python, `NUMERIC(p, s)` on Postgres, and fixed-point decimal text on SQLite; no `float` ever holds money. Because SQLite stores money as text, repositories aggregate, compare, and sort money in Python, not in SQL; the repository-pattern document states this.
  - While `storage.engine` is `"postgres"`, no code path opens SQLite.
  - Each applied migration has exactly one `schema_migrations` row, written in the migration's own transaction.
- Storage states:

| State | Condition | Writes allowed |
|---|---|---|
| `not_initialized` | no probe has run since start or the last `invalidate()` | no |
| `ready` | connected, migrations applied, identity matches or was adopted | yes |
| `unavailable` | connect failed or timed out, database password absent from the vault, credential store unavailable, or the settings file unreadable (`settings file cannot be read`) or invalid (`settings file is invalid`); `detail` names the cause without a secret | no |
| `schema_ahead` | database holds a migration the registry lacks | no |
| `identity_mismatch` | `storage.database_id` is set and differs from the database's `storage_identity` row, or the database has no identity row | no |

- Identity: on a successful probe, when `storage.database_id` is `null`, the selector adopts the database's identity row (writing a new row from `id_factory` when the table is empty) and saves its identifier to `storage.database_id`. When the setting is set and differs, or the database is empty while the setting is set, the state is `identity_mismatch` and nothing is written. The user accepts the new database by setting `storage.database_id` to `null` through `settings.update`; that is a settings change, not a prompt.
- Persistence: settings in `<data dir>/settings.json`; SQLite file at `storage.sqlite_path` or `<data dir>/quicken_helper.sqlite3`; Postgres data in the named volume `quicken-helper-pgdata`; secrets in the Windows credential vault.
- Migration or backfill: none for existing data. Switching engines is a deliberate settings change; no data is copied between engines. `POSTGRES_PASSWORD` applies only when the volume is first initialized; rotating the password is out of scope and is documented.

## Constraints & Risks

- Public repository: only synthetic examples; no credentials or personal data in any committed file. Synthetic Claude API key fixtures must not match the scanner's `sk-ant-` secret form (PRV007). No committed `.env`, `.sqlite`, `.db`, or `.log` file (PRV008).
- New dependencies: `sqlalchemy`, `psycopg`, `keyring` (D8).
- Windows target; CI Postgres runs on Linux only (D5). Local runs never execute the integration lane; the plan records that as a non-blocking deviation citing the CI job.
- Downstream children rely on the storage, settings, and credential contracts exactly; the API surface above is the contract.
- Risk: the frozen sidecar may not load `psycopg_binary` or a keyring backend at run time. Mitigation: lazy engine and credential-store construction, so the packaging handshake smoke does not import them; the explicit `WinVaultKeyring` selection avoids entry-point discovery. Runtime loading in the frozen build is recorded as an unverified risk.
- Risk: `quicken_helper/sidecar/payloads.py` is near the 500-line guidance tier; new param readers and serializers go in `handlers_settings.py` (or a sibling `payloads_settings.py`), not in `payloads.py`.
- Risk: a test that builds a default settings store or credential store could touch the real vault or `%APPDATA%`. Mitigation: neither class has a default backend; only `foundation_services.py` and the helper's `main` wire real ones, and their tests inject fakes.
- The frozen desktop build does not ship `deploy/`; running the container helper from the packaged application is a recorded follow-up.

## Implementation Strategy

- Implementation scope (create unless marked edit):
  - Storage: `quicken_helper/storage/__init__.py`, `errors.py`, `types.py`, `engines.py`, `database.py`, `upsert.py`, `migrations.py`, `catalog.py`, `selection.py`, `postgres_container.py`, `README.md` (repository-class pattern).
  - Settings: `quicken_helper/settings/__init__.py`, `paths.py`, `model.py`, `validation.py`, `store.py`.
  - Credentials: `quicken_helper/credentials/__init__.py`, `store.py`, `policy.py`, `keyring_store.py`.
  - Sidecar: `quicken_helper/sidecar/handlers_settings.py`, `foundation_services.py`; edits to `context.py` (service fields), `dispatcher.py` (merge `SETTINGS_HANDLERS`, docstring), `__init__.py` (module list docstring).
  - Contracts: edit `contracts/sidecar-protocol/v1/common.schema.json`; create `methods/settings.get.schema.json`, `methods/settings.update.schema.json`, `methods/storage.status.schema.json`, and a request and a response example for each method under `examples/`.
  - TypeScript: edit `desktop/shared/protocol/v1-methods.ts`; edit `tests/desktop/contracts/protocol-v1.contract.test.ts` (fixtures), `tests/desktop/shared/protocol/v1-methods.test.ts` (method count 16 to 19 and title), `tests/desktop/shared/ipc/channels.test.ts` (allowlist length 13 to 16).
  - Python contract tests: edit `tests/sidecar/sidecar_harness.py` (`D3_METHODS`, sorted) and `tests/sidecar/test_sidecar_contract.py` (schema count 21 to 24, `drive_all_methods`, fake services).
  - Deploy: `deploy/postgres/compose.yaml`.
  - Privacy: edit `scripts/privacy/sources.py` and `tests/scripts/privacy/test_privacy_sources.py`.
  - Repository: edit `pyproject.toml`, `poetry.lock`, `.gitignore` (`*.sqlite3`, `*.sqlite`, `*.db`, `/settings.json`, `/.env`, `/deploy/postgres/.env`), `.github/workflows/ci.yml`, `CLAUDE.md`, `.dev/epics/all-in-one-helper/epic.md` (E2), `docs/developer-tooling.md` (Postgres container section).
- Test files (unique base names, because `tests/` has no `__init__.py`): `tests/storage/test_storage_types.py`, `test_storage_engines.py`, `test_storage_database.py`, `test_storage_upsert.py`, `test_storage_migrations.py`, `test_storage_catalog.py`, `test_storage_selection.py`, `test_storage_postgres_container.py`, `test_storage_postgres_integration.py`; `tests/settings/test_settings_paths.py`, `test_settings_model.py`, `test_settings_validation.py`, `test_settings_store.py`; `tests/credentials/test_credential_store.py`, `test_credential_policy.py`, `test_keyring_credential_store.py`; `tests/sidecar/test_sidecar_settings_handlers.py`, `test_sidecar_foundation_services.py`.
- Privacy option pins (D7), added as module constants in `scripts/privacy/sources.py`:
  - `default_runner`: `git -c core.quotePath=true <args>` (the `-c` pair precedes `args`, so `GitCommandError` still reports the subcommand).
  - `staged_changes`: `diff --cached -U0 --no-color --no-ext-diff --no-textconv --no-relative --no-renames --default-prefix --submodule=short`.
  - `range_changes`: `diff -U0 --no-color --no-ext-diff --no-textconv --no-relative --no-renames --default-prefix --submodule=short <base>...<head>`.
  - `commits`: `log --no-color --no-show-signature --encoding=UTF-8 --no-notes --format=%H%x00%ae%x00%ce%x00%B%x1e <base>..<head>`.
  - `ls-files -z` and `cat-file blob` need no pin.
  - Unquoting: `_unquote_c_style(token: str) -> str` accepts a token that starts and ends with `"`; escapes `\a \b \f \n \r \t \v` map to bytes 0x07, 0x08, 0x0C, 0x0A, 0x0D, 0x09, 0x0B; `\\` and `\"` map to themselves; `\` followed by a digit 0 to 3 and two octal digits maps to that byte; any other escape, a truncated octal escape, or a missing closing quote raises `DiffParseError` (a `SourceError` subclass). Bytes decode as UTF-8 with `surrogateescape`. The `_BINARY_HEADER` regular expression is replaced by a parser that accepts a quoted or unquoted `b/` side or `/dev/null`. The limitation sentence in the `parse_diff` docstring is removed.
- CI (D5): new job `postgres-integration`, display name `Postgres integration (Linux)`, on `ubuntu-latest`, with a `postgres:16` service container (`POSTGRES_HOST_AUTH_METHOD: trust`, health check, port 5432), Python 3.13, `poetry install --with dev`, and `poetry run pytest -m integration tests/storage` with `QUICKEN_HELPER_TEST_POSTGRES_URL` set to a password-free URL. Actions are pinned by commit SHA (existing `Workflow lint` rule). The job is added to `needs:` of `full-run-marker` and `ci-required-gate`. The Windows unit job keeps its `not integration and not golden` marker expression.
- `CLAUDE.md` updates: `## Trunk and CI` lists the new check and its sub-bullet and updates the check count and the `CI full run` and `CI Required Gate` bullets; `## Architecture` adds `storage`, `settings`, and `credentials` to the package list and names `deploy/postgres/`.
- Dependency changes and pull-request reasons (D8):
  - `sqlalchemy = "^2.1"`: SQL Core layer for the two storage engines and the dialect-specific upsert (E2).
  - `psycopg = {version = "^3.3", extras = ["binary"]}`: PostgreSQL 16 driver used by SQLAlchemy; the binary extra provides Windows wheels without a local libpq (E2).
  - `keyring = "^25.7"`: access to the Windows credential vault for the database password, Claude API key, and opt-in retailer passwords (E3).
- Logging: settings load source and validation errors (`quicken_helper.settings.store`), storage state transitions and applied migrations (`quicken_helper.storage.selection`, `quicken_helper.storage.migrations`), container helper steps without secrets (`quicken_helper.storage.postgres_container`).
- Rollout: SQLite is the default engine, so no existing workflow changes; Postgres is opt-in through the helper or a settings change.

## Acceptance Criteria

- [x] AC1: `pyproject.toml` and `poetry.lock` declare `sqlalchemy`, `psycopg` with the `binary` extra, and `keyring` in the main dependency group with the constraints in Implementation Strategy, `poetry check --lock` passes, and no `alembic` or `pydantic` dependency is added.
- [x] AC2: `ExactDecimal` round-trips `Decimal` values, including negative values and trailing-zero scale (`Decimal("1.1")` at scale 2 reads back as `Decimal("1.10")`), on in-memory SQLite, stores fixed-point text on SQLite, and compiles to `NUMERIC(p, s)` for the PostgreSQL dialect.
- [x] AC3: Binding a `float`, `int`, `bool`, or string to an `ExactDecimal` column raises `TypeError`, and binding NaN, infinity, a value that needs rounding at the column scale, or a value that exceeds the column precision raises `InvalidMoneyValueError`; nothing is written in each case.
- [x] AC4: `Database.transaction()` commits on success and rolls back on an exception; `create_memory_database()` shares one database across threads; the SQLite engine enables `foreign_keys`; and `create_postgres_engine` builds a `postgresql+psycopg` URL with the configured `connect_timeout` whose rendered log form hides the password.
- [x] AC5: `upsert` inserts new rows and updates existing rows keyed by `key_columns` on in-memory SQLite, an empty `rows` sequence is a no-op, and the statement compiled for the PostgreSQL dialect contains `ON CONFLICT` with the key columns.
- [x] AC6: `MigrationRegistry` raises `DuplicateMigrationError` for a repeated `(package, version)`, `MigrationGapError` for a non-contiguous version sequence, and `MigrationOrderError` for an unregistered package, an unknown dependency, or a dependency cycle.
- [x] AC7: `MigrationRunner.apply` applies pending migrations with the core package first, then in dependency order with ties broken by package name, then by version; records one `schema_migrations` row per migration with the injected clock's timestamp; and a second run applies nothing.
- [x] AC8: A migration that raises leaves no partial schema change and no version row for itself, and no later migration runs; a database holding a version row absent from the registry raises `SchemaAheadError` and applies nothing.
- [x] AC9: `catalog.build_registry()` registers the core package `quicken_helper.storage` version 1, which creates `storage_identity`; `MIGRATION_PROVIDERS` is an explicit tuple; and `quicken_helper/storage/README.md` documents the per-package `schema.py`, `migrations.py`, and `repository.py` pattern, table-name prefixes, frozen-DDL migrations, and Python-side money aggregation.
- [x] AC10: With `storage.engine` set to `"sqlite"` (the default), `StorageSelector` opens the configured or default SQLite file through the engine factory, applies migrations, and reports `ready`.
- [x] AC11: With `storage.engine` set to `"postgres"` and a connection failure from the engine factory, `StorageSelector` reports `unavailable` with a non-secret `detail`, never requests a SQLite engine from the factory, `database()` raises `StorageUnavailableError` after a single re-probe, and `status(refresh=True)` re-probes once.
- [x] AC12: A missing database password in the credential store, or a `CredentialStoreUnavailableError`, yields `unavailable` with `detail` naming the cause and no secret value, and `credential_store` reports `unavailable` for the latter.
- [x] AC13: On first initialization the selector writes one identity row from `id_factory` and saves it to `storage.database_id`; when the stored identifier differs from the database identity, or the database is empty while the setting is set, the state is `identity_mismatch` and no row is written; setting `storage.database_id` to `null` and re-probing adopts the database identity.
- [x] AC14: `deploy/postgres/compose.yaml` matches the shape in API / CLI Surface: project, container, and volume named `quicken-helper-postgres` / `quicken-helper-pgdata`, image `postgres:16`, port bound to `127.0.0.1`, and `POSTGRES_PASSWORD` taken only from `${QUICKEN_HELPER_DB_PASSWORD:?...}` with no password literal.
- [x] AC15: `PostgresContainerHelper.up`, driven by a recording fake runner, runs the Docker checks and `docker compose -f <path> -p quicken-helper-postgres up -d --wait`, generates and vaults a password only when the vault entry and the volume are both absent, passes the password only in the runner's environment mapping (never in argv, settings, or log records), and writes the Postgres connection settings and `storage.engine = "postgres"`.
- [x] AC16: `PostgresContainerHelper.up` raises `DockerNotFoundError`, `DockerEngineUnavailableError`, `ContainerOwnershipError` (a same-named container of a different Compose project, which is left untouched), `VaultPasswordMissingError` (volume present, no vaulted password), and `ComposeFailedError` in the corresponding fake-runner scenarios, and `main` maps them to exit code 1 and a usage error to exit code 2.
- [x] AC17: `resolve_data_dir` follows the precedence override, `QUICKEN_HELPER_DATA_DIR`, `%APPDATA%/quicken_helper`, then the XDG or home fallback on non-Windows hosts, and `DEFAULT_SETTINGS` holds every default in the Config keys table, including `orders.sync_start_date` equal to `date(2025, 1, 1)` and every `retailers.<id>.store_password` equal to `false`.
- [x] AC18: `SettingsStore.load` returns `source="defaults"` without writing for a missing file, `source="file"` for a valid file, and `source="invalid_file"` with every `FieldError` listed, defaults in memory, and the file unchanged for invalid JSON, wrong types, an out-of-range port or timeout, an invalid date, an invalid decimal threshold, or an unknown key inside a known section.
- [x] AC19: `SettingsStore.update` merges a partial change set, rejects an invalid merged result with `SettingsValidationError` and no write, preserves unknown top-level keys, writes through `write_text_atomic`, and leaves the previous file intact when the atomic write fails; the production adapter writes a temporary file in the same directory and calls `os.replace`, verified with monkeypatched file operations and no real file.
- [x] AC20: `InMemoryCredentialStore` and `KeyringCredentialStore` (with a fake `KeyringApi`) return `None` for an absent key, treat deleting an absent key as success, and the keyring adapter maps `KeyringError` to `CredentialStoreUnavailableError`; `DATABASE_PASSWORD_KEY`, `CLAUDE_API_KEY`, and `retailer_password_key` produce the documented keys, and an unknown retailer identifier raises `ValueError`.
- [x] AC21: `set_retailer_password` raises `CredentialPolicyError` and stores nothing when the retailer's `store_password` is `false`, stores the secret when it is `true`, and `apply_retailer_password_policy` deletes the stored password of a retailer whose flag changes from `true` to `false`.
- [x] AC22: `.github/workflows/ci.yml` defines job `postgres-integration` (`Postgres integration (Linux)`) on `ubuntu-latest` with a `postgres:16` service container using trust authentication and no password literal, running `pytest -m integration` over `tests/storage`; the job is in `needs:` of `full-run-marker` and `ci-required-gate`; and `CLAUDE.md` `## Trunk and CI` and `## Architecture` describe the new check and packages.
- [ ] AC23: `tests/storage/test_storage_postgres_integration.py` is marked `integration`, skips with a reason when `QUICKEN_HELPER_TEST_POSTGRES_URL` is unset, exercises migrations, decimal round trip, upsert, and identity against Postgres 16, and passes in the `postgres-integration` CI job on the pull request head. (pending integration CI)
- [x] AC24: `.dev/epics/all-in-one-helper/epic.md` E2 states that SQLite is used when Postgres is not configured and that a configured but unreachable Postgres puts storage in the `unavailable` state without falling back to SQLite or prompting.
- [x] AC25: The handshake `methods` list includes `settings.get`, `settings.update`, and `storage.status`; `protocol_version` remains `1.0`; no existing method schema or example changes; and each new method has `params`, `result`, `request`, and `response` definitions plus a request and a response example that validate on the Python and TypeScript contract tests.
- [x] AC26: The `settings.get`, `settings.update`, and `storage.status` handlers, tested with fake services, return the documented result shapes, map an invalid change to -32602 with `data.param` naming the dotted key, map settings I/O failures to -32003, return -32007 while a task is busy, and never include a secret in a result or error; `storage_error_to_rpc` returns -32002 with `data.required` equal to `"storage"`.
- [x] AC27: `foundation_services.py` builds the settings store, credential store, and storage selector lazily on first use (none at import or handshake), and a `settings.update` that changes a `storage.*` key invalidates the selector and applies the retailer password policy.
- [x] AC28: `parse_diff` returns the unquoted path for quoted `+++`, `rename to`, and `Binary files` headers, including every letter escape, `\\`, `\"`, and octal UTF-8 sequences; strips one trailing tab from an unquoted `+++` name; and raises `DiffParseError` for each malformed quoted form, with a `hypothesis` property test of the quote-then-unquote round trip.
- [ ] AC29: `GitRepositoryReader` and `default_runner` pass the exact pinned argument lists listed in Implementation Strategy for `staged_changes`, `range_changes`, `commits`, and the `-c core.quotePath=true` prefix, and the `Privacy scan` CI job passes on the branch. (pending integration CI)
- [x] AC30: Unit tests for this feature use in-memory SQLite and fakes with no temporary files, network, Docker process, credential-vault access, or real waits; the Black, Ruff, Pyright, pytest, and TypeScript toolchains pass; and every production file added or modified on the branch meets the `CLAUDE.md` line and branch coverage thresholds.
- [x] AC31: A `LICENSE` file at the repository root holds the standard MIT License text with the copyright line `Copyright (c) 2026 drmoisan`; its first line is `MIT License`; and the privacy scan in tree mode (`scripts/privacy/check_private_data.py`) stays clean.

## Definition of Done

- [x] Acceptance criteria documented and mapped to tests or demos
- [ ] Behavior matches acceptance criteria in all documented environments
- [x] Tests updated/added (unit/integration as applicable)
- [x] Edge cases and error handling covered by tests
- [x] Docs updated (`quicken_helper/storage/README.md`, `docs/developer-tooling.md`, `CLAUDE.md`, epic E2)
- [ ] Telemetry/logging added or updated (if applicable)
- [x] Toolchain pass completed (format → lint → type-check → test)

## Seeded Test Conditions (from potential)

- [x] Unit coverage areas: engine selection, decimal round-trip, migration ordering, settings validation, credential fake, sidecar handlers, diff unquoting.
- [ ] Integration scenarios: Postgres engine against a real Postgres 16 (integration lane).
- [x] CLI/API examples: sidecar request and response examples.
