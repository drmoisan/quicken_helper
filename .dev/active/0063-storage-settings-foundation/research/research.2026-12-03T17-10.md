# Research: storage-settings-foundation (Issue #63)

- Epic: #62 (all-in-one-helper), child 1, wave 0
- Scope: storage (`quicken_helper/storage/`), settings (`quicken_helper/settings/`), credentials (`quicken_helper/credentials/`), additive sidecar methods, `deploy/postgres/compose.yaml` and its helper, two privacy-scanner follow-ups.
- Binding inputs: `.dev/epics/all-in-one-helper/epic.md` (Owner Rules; E1, E2, E3, E12, E13 fixed; E6 to E11 and E14 downstream consumers), `.dev/active/0063-storage-settings-foundation/issue.md`, `spec.md`.
- Paths are repository-relative. All examples are synthetic.

## 1. Current State Analysis

### 1.1 Sidecar (verified by reading every module under `quicken_helper/sidecar/`)

- Registration: each handler module exports a method table (`SESSION_HANDLERS` in `handlers_session.py`, `MATCH_HANDLERS` in `handlers_match.py`) of type `dict[str, Handler]`, where `Handler` (in `context.py`) is `Callable[[HandlerContext, JsonObject], JsonObject | DeferredStart]`. `Dispatcher.__init__` (`dispatcher.py`) merges the four control methods and both tables into `self._handlers`.
- Dispatch: `Dispatcher.dispatch_value` validates the envelope (`_envelope_error`), `_call` looks the method up (-32601 when absent), applies the busy gate (-32007 for every method outside `CONTROL_METHODS` while `context.tasks.is_busy`), and calls the handler. `RpcError` becomes an error response; any other exception becomes -32603 at the per-message boundary. A `DeferredStart` result is written before `start()` runs.
- Handshake: `Dispatcher._handshake` returns `"methods": self.method_names`, which is `sorted(self._handlers)`. A new table merged into `_handlers` therefore extends the handshake list with no other change. `PROTOCOL_VERSION = "1.0"` is in `quicken_helper/sidecar/__init__.py`.
- Params: `payloads.py` provides `ParamReader` (unknown-key rejection, `text`, `flag`, `integer`, `fraction`, `text_list`), `invalid_param(param, reason)` (-32602 with `data.param` and `data.reason`), and `read_no_params`. `payloads.py` is 489 lines, near the 500-line guidance tier, so new readers belong in a new module.
- Services: `SidecarServices` (`context.py`) is a frozen dataclass of callables with module-level production defaults that look their controller up at call time (SD24); tests pass fakes. `HandlerContext` is a frozen dataclass `(state, services, tasks)` constructed positionally in tests (`tests/sidecar/test_sidecar_contract.py` `Session.__init__`).
- TaskRunner: `quicken_helper/controllers/task_runner.py` (`TaskRunner`, `InlineExecutor`, `create_thread_pool_runner`); `TaskManager.begin(operation)` in `tasks.py` returns a `DeferredStart` whose result is `{"task_id": "task-<n>"}`. Long-running methods (six today) carry a `finished_result` definition. Settings and status methods are synchronous and short, so they do not use `TaskRunner`.
- Contract tree: `contracts/sidecar-protocol/v1/` holds `common.schema.json`, `envelope.schema.json`, `errors.schema.json`, `methods/<method>.schema.json` (each with `$defs` `params`, `result`, `request`, `response`, plus `finished_result` and `finished` for long-running methods), `notifications/`, and `examples/<method>.<kind>.json`. Decimals cross the protocol as `common.schema.json#/$defs/decimal` strings.
- Python contract tests: `tests/sidecar/test_sidecar_contract.py`:
  - `test_every_example_validates` validates each example against the schema its file name selects (`example_schema_uri`).
  - `test_contract_completeness` requires, for each name in `D3_METHODS` (`tests/sidecar/sidecar_harness.py`), the four `$defs` and request and response examples, rejects unexpected example files, and asserts `len(list(CONTRACT_ROOT.rglob("*.schema.json"))) == 21`.
  - `test_dispatcher_messages_validate` drives every method through `drive_all_methods` and asserts `answered == set(D3_METHODS)`.
  - `tests/sidecar/test_sidecar_dispatcher.py` asserts the handshake `result["methods"] == D3_METHODS`.
- TypeScript side: `desktop/shared/protocol/v1-methods.ts` (`MethodMap`, `methodNameRecord`, `METHOD_NAMES`); `desktop/shared/ipc/channels.ts` derives `RENDERER_METHOD_ALLOWLIST` as every method name that does not start with `system.`. Tests:
  - `tests/desktop/contracts/protocol-v1.contract.test.ts`: a typed fixture per `MethodName` (`methodFixtures`, a mapped type, so a new `MethodMap` key does not compile without a fixture), example validation with Ajv 2020 in strict mode, "method map keys equal the method schema files", and "renderer allowlist equals method map keys minus system methods" (`toHaveLength(METHOD_NAMES.length - 3)`).
  - `tests/desktop/shared/protocol/v1-methods.test.ts`: "METHOD_NAMES lists the sixteen v1 methods" (`expectedCount = 16`).
  - `tests/desktop/shared/ipc/channels.test.ts`: `expect(methods).toHaveLength(13)`.

### 1.2 Privacy scanner (verified by reading `scripts/privacy/`)

- Only `scripts/privacy/sources.py` starts git; `check_private_data.py`, `scan.py`, `rules.py`, and `baseline.py` call the `RepositoryReader` protocol.
- `default_runner(args)` resolves git with `shutil.which`, runs `subprocess.run([git, *args], capture_output=True, check=False)`, raises `GitCommandError(args[0], code)` on a non-zero exit, and decodes stdout as UTF-8 with `surrogateescape`.
- `GitRepositoryReader` git invocations (complete list):
  - `tracked_paths`: `["ls-files", "-z"]` (NUL-separated, never quoted).
  - `read_blob`: `["cat-file", "blob", ":" + path]` (no textconv or filters without `--textconv`/`--filters`).
  - `staged_changes`: `["diff", "--cached", "-U0"]` - a `git diff`.
  - `range_changes`: `["diff", "-U0", f"{base}...{head}"]` - a `git diff`.
  - `commits`: `["log", "--format=%H%x00%ae%x00%ce%x00%B%x1e", f"{base}..{head}"]` - a `git log`.
- `parse_diff` reads `diff --git` section starts, hunk headers (`_HUNK_HEADER`), and, outside hunks, `_header_path`: `+++ b/<path>`, `rename to <path>`, and `_BINARY_HEADER` (`^Binary files .* and (?:b/(?P<path>.+)|/dev/null) differ$`). Quoted paths are not unquoted (documented limitation in its docstring and in `.dev/active/0060-privacy-guard/evidence/other/follow-ups.2026-12-03T16-23.md`, entry "Diff-header quoting limitation").
- Rules that constrain this feature's committed files (`rules.py`): PRV007 secret forms include `sk-ant-[A-Za-z0-9_-]{20,}` (a synthetic Claude API key in a fixture must not match it); PRV008 forbids committed files named `.env` or `.env.*` and files ending `.sqlite`, `.db`, or `.log`.

### 1.3 Toolchain and CI facts

- `pyproject.toml`: runtime dependencies under `[tool.poetry.dependencies]` (pandas, pyparsing, openpyxl); `requires-python = ">=3.12"`; Pyright strict with `pythonPlatform = "Windows"`; pytest markers `integration` and `golden` are registered; coverage `source = ["quicken_helper", "scripts"]`, branch on.
- `pydantic` is not a dependency (no `name = "pydantic"` entry in `poetry.lock`). `platformdirs` is in the lock for the dev and lint groups only. `pywin32-ctypes` is in the lock for the packaging group only.
- Tests have no `__init__.py` and no `conftest.py` under `tests/`, so test module base names must be unique across the tree (existing names are prefixed, for example `test_sidecar_*`, `test_privacy_*`).
- No test is marked `integration` today. CI (`.github/workflows/ci.yml`, job `quality-checks`, Windows) runs `pytest -n auto -m "not integration and not golden"`. The local launcher excludes the lanes with the same marker expression and with `--ignore-glob=*_integration.py` (`.claude/skills/test-execution-policy/SKILL.md`). No CI job runs the integration lane.
- CI has eight checks (`CLAUDE.md` `## Trunk and CI`); `full-run-marker` and `ci-required-gate` list every job in `needs:`. The privacy scan runs on `ubuntu-latest`.
- `config/test-execution-policy.json` is absent, so the launcher defaults apply.

## 2. Sidecar Methods (Question 1)

### 2.1 Recommended methods

Three synchronous, busy-gated methods in a new module `quicken_helper/sidecar/handlers_settings.py` exporting `SETTINGS_HANDLERS`, merged in `Dispatcher.__init__`. The names avoid the `system.` prefix so that `RENDERER_METHOD_ALLOWLIST` admits them for the child 2 settings panel (E14) with no change to `channels.ts`.

| Method | Params | Result | Errors |
|---|---|---|---|
| `settings.get` | empty (`common.schema.json#/$defs/empty_params`) | `{"settings": <settings>, "source": "file" \| "defaults" \| "invalid_file", "errors": [{"field": str, "reason": str}]}` | -32003 when the file exists but cannot be read |
| `settings.update` | `{"changes": <settings_changes>}` | `{"settings": <settings>}` | -32602 with `data.param` = `changes.<section>.<field>` and `data.reason`; -32003 for a write failure |
| `storage.status` | `{"refresh"?: boolean}` (default `false`) | `{"engine": "sqlite" \| "postgres", "state": <state>, "detail": string \| null, "schema_versions": [{"package": str, "version": int}], "credential_store": "available" \| "unavailable"}` | none beyond the envelope errors |

- `<state>` is one of `ready`, `not_initialized`, `unavailable`, `schema_ahead`, `identity_mismatch` (section 4).
- `refresh: true` re-probes the configured engine with the bounded connect timeout; `false` returns the cached status.
- `<settings>` and `<settings_changes>` are defined once in `common.schema.json` as `$defs/settings` and `$defs/settings_changes` (every section and field optional in `settings_changes`, `additionalProperties: false` at each level). Keeping them in `common.schema.json` changes the schema file count only by the three method files.
- No method returns or accepts a secret. Credential presence appears only as booleans if a later child adds them (recommended for child 5: a `credentials.status` method that reports `claude_api_key_present: boolean`, never the value).
- `source: "invalid_file"` with `errors` lets the renderer flag an invalid file without a prompt; the in-memory settings are the defaults and the file is not overwritten until the next successful `settings.update`.
- Busy gate: the three methods are not added to `CONTROL_METHODS`; while a task runs they return -32007, as every non-control method does today (SD7 unchanged).

### 2.2 Wiring

- Add three callables to `SidecarServices` with lazy production defaults: `read_settings: Callable[[], SettingsSnapshot]`, `update_settings: Callable[[SettingsChanges], SettingsSnapshot]`, `storage_status: Callable[[bool], StorageStatus]`. The defaults are module-level functions in a new `quicken_helper/sidecar/foundation_services.py` that build the settings store, credential store, and storage selector once per process on first call (no construction at import time, consistent with SD24). Existing positional `HandlerContext(...)` construction in tests is unchanged.
- Param reading and result serialization for these methods live in `handlers_settings.py` (or a sibling `payloads_settings.py` if the handler module passes 400 lines), not in `payloads.py`.

### 2.3 Renderer surface

No renderer UI in this child. E14 assigns `desktop/renderer/settings/` to child 2. This child adds only the `MethodMap` entries and their typed contract fixtures in `desktop/shared/protocol/v1-methods.ts`; `RENDERER_METHOD_ALLOWLIST` picks the methods up automatically.

### 2.4 Existing tests whose assertions change (dispositions)

- `tests/sidecar/sidecar_harness.py` `D3_METHODS`: add the three names (sorted order is required by `test_sidecar_dispatcher.py` `result["methods"] == D3_METHODS`).
- `tests/sidecar/test_sidecar_contract.py`: schema count `21` becomes `24`; `drive_all_methods` sends the three methods; `Session` passes fakes for the three new services.
- `tests/desktop/shared/protocol/v1-methods.test.ts`: `expectedCount` `16` becomes `19` (test title updated).
- `tests/desktop/shared/ipc/channels.test.ts`: `toHaveLength(13)` becomes `16`.
- `tests/desktop/contracts/protocol-v1.contract.test.ts`: one fixture per new method (compile-enforced); other assertions are derived and need no edit.
- `tests/sidecar/test_sidecar_dispatcher.py`: unchanged (reads `D3_METHODS`).

## 3. Storage Design (Question 2)

### 3.1 Recommended approach: SQLAlchemy 2.x Core with a small in-house migration runner

#### Storage interface

- `Database` (class in `quicken_helper/storage/database.py`) wraps one SQLAlchemy `Engine`: `transaction()` (context manager yielding a `Connection` from `engine.begin()`), `dialect_name` (`"sqlite"` or `"postgresql"`), `dispose()`. Repositories receive a `Database`; they never create engines.
- `upsert(connection, table, values, key_columns, update_columns)` in `quicken_helper/storage/upsert.py` selects `sqlalchemy.dialects.sqlite.insert` or `sqlalchemy.dialects.postgresql.insert` by dialect and applies `on_conflict_do_update`. Both dialects support it (SQLAlchemy SQLite docs: "Added in version 1.4", SQLite 3.24.0 or later). E6 requires idempotent upserts keyed by retailer and order identifier, so child 3 consumes this helper.

#### Engines (`quicken_helper/storage/engines.py`)

- SQLite file: `create_engine("sqlite+pysqlite:///<data dir>/quicken_helper.sqlite3", connect_args={"autocommit": False})`. The SQLAlchemy 2.1 SQLite documentation section "Enabling modern sqlite3 transaction control via the autocommit connect parameter" (Python 3.12 and above) recommends this; with it, `sqlite3` begins a transaction before DDL as well as DML, so each migration is atomic on SQLite. The project requires Python 3.12 or later, so the event-based `BEGIN` recipe is not needed. A `connect` event listener sets `PRAGMA foreign_keys=ON` and, for file databases, `PRAGMA journal_mode=WAL` (read-loop and worker thread access).
- SQLite in memory (unit tests): `create_engine("sqlite+pysqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False, "autocommit": False})`. The default pool for `:memory:` is the per-thread single-connection pool (SQLAlchemy docs), so a test that runs an operation through `InlineExecutor` would see one database, but a worker thread would see another; `StaticPool` shares one connection across threads.
- PostgreSQL 16: `create_engine(URL.create("postgresql+psycopg", username=..., password=<from CredentialStore>, host="127.0.0.1", port=<setting>, database=...), connect_args={"connect_timeout": <setting, default 5>}, pool_pre_ping=True)`. The driver name is explicit (`postgresql+psycopg`) so no default-driver assumption applies. Logs use `url.render_as_string(hide_password=True)`. The password is never written to settings or logs.
- `create_engine` does not connect; the first `connect()` does. Unit tests cover the Postgres factory, the URL, and the dialect-specific type and upsert compilation with `postgresql.dialect()` and `stmt.compile(dialect=...)`, without a server.

#### Decimal type (`quicken_helper/storage/types.py`)

- `ExactDecimal(TypeDecorator[Decimal])` with `impl = Numeric`, `cache_ok = True`, constructor `(precision: int, scale: int)`.
- `load_dialect_impl`: PostgreSQL returns `Numeric(precision, scale, asdecimal=True)`; SQLite returns `String()` (decimal text).
- `process_bind_param`: rejects `float` and non-`Decimal` values (`TypeError`), rejects NaN and infinity, quantizes to `scale` with the `Inexact` trap enabled so a value that needs rounding raises instead of rounding silently, and on SQLite returns `format(value, "f")` (never exponent form). PostgreSQL receives the quantized `Decimal`.
- `process_result_value`: SQLite text becomes `Decimal(text)`; PostgreSQL already returns `Decimal`. Quantizing on bind on both engines makes the round trip identical (`Decimal("1.1")` stored at scale 2 reads back as `Decimal("1.10")` on both).
- Background: SQLAlchemy's plain `Numeric` on SQLite stores binary floating point and warns that pysqlite does not support `Decimal` natively (known SQLAlchemy behavior; not re-verified in this session). That conflicts with the Owner Rule on exact decimals, which is why the decorator is required.
- Contract for downstream repositories: money columns are text on SQLite, so SQL-side `SUM`, `ORDER BY`, and range comparisons on money are not valid on SQLite. Repositories aggregate and compare money in Python. This is stated in the repository-pattern document.

#### Migration framework (`quicken_helper/storage/migrations.py`)

- `Migration` frozen dataclass: `package: str` (dotted package name, for example `quicken_helper.orders`), `version: int` (1-based), `description: str`, `upgrade: Callable[[Connection], None]`.
- `MigrationRegistry`: `register(migration)` raises `DuplicateMigrationError` for a repeated `(package, version)`; `register_package(package, depends_on=(...))` records cross-package ordering; validation raises `MigrationGapError` when a package's versions are not contiguous from 1, and `MigrationOrderError` for an unknown or cyclic package dependency.
- Version table `schema_migrations(package TEXT, version INTEGER, description TEXT, applied_at TEXT, PRIMARY KEY (package, version))`, created by the runner before the first migration.
- `MigrationRunner.apply(database, registry, clock)`: orders packages topologically by `depends_on` (ties broken by package name), then each package by version; for each pending migration it opens one transaction that runs `upgrade` and inserts the version row. A second run applies nothing (idempotent). A version row present in the database but absent from the registry raises `SchemaAheadError` (database newer than the code) and the status becomes `schema_ahead`; nothing is applied in that case. `applied_at` comes from an injected clock (determinism rule).
- Namespacing so parallel children do not collide: the key is `(package, version)`, so two children in the same wave each start at version 1 in their own package. Table names carry a package prefix by convention (`orders_order`, `categories_definition_version`, `categorization_learned_rule`); the core package `quicken_helper.storage` owns `schema_migrations` and `storage_identity`.
- Migrations are frozen DDL: each `upgrade` builds its own `MetaData` and `Table` objects or issues explicit DDL, and does not import the package's live `schema.py` tables, so a later table change cannot alter an applied migration.
- Discovery: one explicit provider tuple `MIGRATION_PROVIDERS` in `quicken_helper/storage/catalog.py`, each entry a `register(registry)` function from a package's `migrations.py`. A child adds one line; two children in the same wave produce an additive one-line merge conflict at most. No entry-point or import scanning.
- Core migration `quicken_helper.storage` version 1 creates `storage_identity(id TEXT PRIMARY KEY, engine TEXT, created_at TEXT)` holding one generated identifier (section 4).

#### Repository-class pattern (documented in `quicken_helper/storage/README.md`)

- Per package: `<package>/schema.py` (Core `Table` objects on a package `MetaData`), `<package>/migrations.py` (`register(registry)`), `<package>/repository.py` (`class <Name>Repository` constructed with `Database`; methods take and return the package's frozen domain dataclasses, open one `database.transaction()` per public operation or accept a `Connection` for composition, and use `upsert` for idempotent writes). Domain dataclasses do not import SQLAlchemy.
- Unit tests build an in-memory `Database`, apply the registry through `MigrationRunner`, and exercise the repository; no temporary files.

### 3.2 Rejected alternatives

- Alembic: a fourth new dependency not listed in E13 (`sqlalchemy`, `psycopg`, `keyring`), so E13 would need an edit. Its revision graph links revisions by `down_revision`; per-package independent histories require branch labels and multiple bases, and a script directory with `env.py` on disk, which is a further PyInstaller bundling item. Autogenerate is not needed for Core tables written by hand. The in-house runner is about 150 lines, fully unit-testable on in-memory SQLite, and expresses the per-package registry directly.
- SQLAlchemy ORM: excluded by E2.
- Integer minor units for money on SQLite: would allow SQL arithmetic but contradicts E2 ("decimal text on SQLite").

## 4. Engine Selection When Postgres Is Unreachable (Question 3)

Options evaluated:

| Option | Splits data | Blocks on prompt | Verdict |
|---|---|---|---|
| Fall back to SQLite automatically | Yes: writes land in SQLite while the Postgres data stays behind | No | Rejected |
| Retry with backoff in the foreground | No | Delays processing; no background service exists (epic Non-Goals) | Rejected as the main behavior |
| Read-only SQLite fallback | No writes, but reads return stale or empty data presented as current | No | Rejected |
| Degraded `unavailable` state with a status flag, bounded connect timeout, re-probe on demand | No | No | Recommended |

Recommended behavior:

- The engine is an explicit setting, `storage.engine` (`"sqlite"` default, or `"postgres"`). SQLite is used when Postgres is not configured.
- When `storage.engine` is `"postgres"` and the connection fails within the connect timeout (default 5 seconds), the storage selector enters `unavailable` with a non-secret `detail` (for example `connection refused at 127.0.0.1:<port>`). It never opens SQLite in that state. Operations that need storage raise `StorageUnavailableError`, which the sidecar maps to -32002 `invalid_state` with `data.required = "storage"` (existing D4 code; no new error code). Callers flag affected work for review instead of prompting.
- `storage.status` with `refresh: true`, and the next storage operation, re-probe once (no loop). Application start probes once.
- Identity check against silent splits: the core migration writes one generated identifier into `storage_identity`. After the first successful initialization the identifier is saved in settings (`storage.database_id`). On a later connection, a different identifier (for example a recreated container volume or a switched engine) sets `identity_mismatch` and refuses writes until the user confirms the new database through `settings.update` (setting `storage.database_id` to `null`). This is a deliberate settings change, not a blocking prompt.
- Switching engines is a deliberate settings change; no data migration between engines is in scope.
- E2 text: E2 says SQLite is "the fallback when Postgres is not configured or not reachable". The recommended behavior keeps SQLite as the fallback when Postgres is not configured, and replaces the unreachable case with the `unavailable` state. The epic rule allows a child to refine a decision only by updating the epic narrative in the same change, so the plan must include an edit of E2 in `.dev/epics/all-in-one-helper/epic.md` stating this behavior.

## 5. Postgres Container and Helper (Question 4)

### 5.1 Compose file shape (`deploy/postgres/compose.yaml`)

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

- Unique project name, container name, and volume name; the host port is bound to `127.0.0.1` only and defaults to 55432 so it does not collide with a Postgres service on 5432.
- The `:?` interpolation makes `docker compose` fail when the variable is unset, so the file never runs without the vaulted password. No `.env` file is used (PRV008 would also reject a committed `.env`).
- `POSTGRES_PASSWORD` applies only when the volume is first initialized; changing the vaulted password later requires `ALTER ROLE` and is out of scope (documented).
- Pinning the image by digest and adding a Dependabot `docker-compose` ecosystem entry are optional follow-ups; the digest is not recorded here because it could not be read in this session.

### 5.2 Helper: Python module (recommended)

- Location: `quicken_helper/storage/postgres_container.py`, runnable as `python -m quicken_helper.storage.postgres_container up` (and `status`).
- Python over PowerShell: this repository has no Pester or PoshQC job in CI (`ci.yml`), so a PowerShell helper would have no coverage gate; the helper needs `CredentialStore` and the settings store, which are Python; and Python tests run in the existing Windows test job. Batch budget: the Python helper is one more production Python file; the plan already exceeds the three-file direct-mode cap and must run on the large route regardless.
- Flow of `up`:
  1. Resolve `docker` with `shutil.which` (S603 pre-authorized pattern); missing Docker is a reported error with remediation text, not a prompt.
  2. `docker info` must succeed (engine running).
  3. Ownership check: `docker ps -a --filter name=^quicken-helper-postgres$ --format "{{.Label \"com.docker.compose.project\"}}"`; a container with that name whose project label is not `quicken-helper-postgres` is an error. No other container is reused.
  4. Password: read from `CredentialStore`; when absent, `docker volume inspect quicken-helper-pgdata` decides: volume absent means generate `secrets.token_urlsafe(32)` and store it; volume present without a vaulted password is an error (never overwrite or regenerate against an initialized volume).
  5. `docker compose -f <compose path> -p quicken-helper-postgres up -d --wait`, with the password passed only in the child process environment (`QUICKEN_HELPER_DB_PASSWORD`), never in argv, a file, or a log.
  6. Write `storage.engine = "postgres"` and the connection settings (host, port, database, user) through the settings store.
- Testability: inject `ProcessRunner = Callable[[Sequence[str], Mapping[str, str]], ProcessResult]` (argv, extra environment; returns exit code and stdout), the `CredentialStore`, the settings store, a password generator, and the compose path. Tests use a recording fake runner and assert argv lists, that the password appears only in the environment mapping, and each error branch. The production runner is a thin `subprocess.run` wrapper tested with a monkeypatched `subprocess.run` and `shutil.which`, as `tests/scripts/privacy/test_privacy_sources.py` does for `default_runner`.
- Compose path: resolved relative to the source checkout. The frozen desktop build does not ship `deploy/`; running the helper from the packaged application is a follow-up (recorded, not in scope).

## 6. Settings (Question 5)

- Location: `resolve_data_dir(environ: Mapping[str, str], *, override: Path | None = None) -> Path` in `quicken_helper/settings/paths.py`. Precedence: explicit argument, then `QUICKEN_HELPER_DATA_DIR` (non-blank), then `%APPDATA%/quicken_helper`, then on non-Windows hosts (the Linux dev container) `$XDG_DATA_HOME/quicken_helper` or `~/.local/share/quicken_helper`. This mirrors `resolve_log_dir` in `quicken_helper/utilities/config_logging.py` (explicit, environment, default). Settings file: `<data dir>/settings.json`; SQLite file: `<data dir>/quicken_helper.sqlite3`.
- Validation: frozen dataclasses plus explicit validation functions; no new dependency. `pydantic` is not a dependency, and E13 lists none for settings.
- Model (`quicken_helper/settings/model.py`), `schema_version: 1`, sections and defaults:

| Section.field | Type | Default | Consumer |
|---|---|---|---|
| `storage.engine` | `"sqlite"` or `"postgres"` | `"sqlite"` | E2 |
| `storage.sqlite_path` | path or null | null (data dir default) | E2 |
| `storage.postgres.host` / `port` / `database` / `user` | str / int 1..65535 / str / str | `"127.0.0.1"` / 55432 / `"quicken_helper"` / `"quicken_helper"` | E2 |
| `storage.postgres.connect_timeout_seconds` | int 1..60 | 5 | section 4 |
| `storage.database_id` | str or null | null | section 4 |
| `orders.sync_start_date` | ISO date string | `"2025-01-01"` | E6 |
| `retailers.<amazon\|target\|walmart>.store_password` | bool | false | E3, E10 |
| `categorization.model` | str or null | null (categorizer default chosen by child 5 research) | E8 |
| `categorization.confidence_threshold` | decimal string in 0..1 | `"0.80"` (child 5 may refine) | E8 |
| `splits.mode` | `"per_category_tag"` or `"per_item"` | `"per_category_tag"` | E9 |
| `grocery.analysis_enabled` | bool | true | E11 |

- Child 1 defines every section now so that wave 1 to wave 3 children read settings without editing the same model file in parallel; a child that refines a default states it in its spec (epic rule on refining fields).
- Load behavior: a missing file yields defaults (`source: "defaults"`) without writing; an invalid file yields defaults in memory with every error listed (`source: "invalid_file"`), is logged at WARNING, and is not overwritten until the next successful update. Unknown top-level keys are preserved on write and logged, so an older build does not drop keys written by a newer one; unknown keys inside a known section are validation errors.
- `settings.update` applies a partial change set, validates the merged result, and writes atomically.
- Atomic write: write `settings.json.tmp` in the same directory, flush, then `os.replace` onto `settings.json`. File access goes through an injected `SettingsFileSystem` protocol (`read_text`, `write_text_atomic`, `exists`, `make_dirs`); unit tests use an in-memory fake, and the production adapter's tests monkeypatch `os.replace` and the opener, so no test creates a file.
- `.gitignore` additions (defensive; the data directory is outside the repository): `*.sqlite3`, `*.sqlite`, `*.db`, `/settings.json`, `/.env`, `/deploy/postgres/.env`.

## 7. Credentials (Question 6)

- `keyring` API used: `get_password(service, username) -> str | None`, `set_password(service, username, password)`, `delete_password(service, username)` (raises `keyring.errors.PasswordDeleteError` when absent), `keyring.errors.KeyringError` and its subclass `NoKeyringError` (raised when no usable backend exists, for example on a Linux host without a secret service). The Windows backend is `keyring.backends.Windows.WinVaultKeyring` (Windows Credential Manager). keyring ships `py.typed` (verified in the upstream repository listing), so Pyright strict needs no stubs; the `errors.py` class names are from prior knowledge and are confirmed by Pyright during implementation.
- Interface (`quicken_helper/credentials/store.py`): `CredentialKey` frozen dataclass `(service, username)`; `CredentialStore` protocol with `get(key) -> str | None`, `set(key, secret) -> None`, `delete(key) -> None` (idempotent: an absent entry is not an error); errors `CredentialStoreUnavailableError` (wraps `KeyringError`) and `CredentialPolicyError`.
- Keys (service names are namespaced with the application name; usernames are fixed labels, never personal data):
  - Database password: `CredentialKey("quicken_helper/database", "postgres")`.
  - Claude API key: `CredentialKey("quicken_helper/anthropic", "api_key")`.
  - Retailer password: `CredentialKey(f"quicken_helper/retailer/{retailer_id}", "password")`, where `retailer_id` is one of `amazon`, `target`, `walmart` (validated). The retailer login name, if child 7 needs one, is a separate key under the same service (`"login"`).
- Opt-in: `set_retailer_password` checks `retailers.<id>.store_password`; when false it raises `CredentialPolicyError` and stores nothing. Turning the setting off deletes the stored password.
- Fake: `InMemoryCredentialStore` (dict-backed) in production code under `quicken_helper/credentials/`, so downstream children's tests import it.
- Adapter (`quicken_helper/credentials/keyring_store.py`): `KeyringCredentialStore(api: KeyringApi)` where `KeyringApi` is a protocol of the three functions; the constructor has no default, and only the composition root (`quicken_helper/sidecar/foundation_services.py` and the helper's `main`) passes the real `keyring` module. A test therefore cannot reach the real vault by accident. On Windows the composition root selects `WinVaultKeyring()` explicitly instead of relying on entry-point backend discovery, which reduces the risk that the PyInstaller-frozen sidecar finds no backend (that risk is plausible but not verified in this session).
- Secrets are never logged, never included in exception messages, and never returned over the sidecar protocol.

## 8. Privacy Follow-Ups (Question 7)

### 8.1 Option pins

Every git call that produces parsed output goes through `GitRepositoryReader`; the pins are added there as module constants so they are visible in the argument-list test.

| Function | Current argv | Pins to add | Reason |
|---|---|---|---|
| `staged_changes` | `diff --cached -U0` | `--no-color --no-ext-diff --no-textconv --no-relative --no-renames --default-prefix --submodule=short` | `color.diff`/`color.ui` can inject escape codes; `diff.external` and `GIT_EXTERNAL_DIFF` replace the internal diff; textconv rewrites binary content for porcelain diff; `diff.relative` drops paths outside the working directory; `diff.renames` changes section shape; `diff.noPrefix`, `diff.srcPrefix`, `diff.dstPrefix`, and `diff.mnemonicPrefix` (which yields `c/` and `i/` for `--cached`) break the `b/` assumption; `diff.submodule=log` changes submodule output |
| `range_changes` | `diff -U0 <base>...<head>` | same as above | same |
| `commits` | `log --format=%H%x00%ae%x00%ce%x00%B%x1e <base>..<head>` | `--no-color --no-show-signature --encoding=UTF-8 --no-notes` | `log.showSignature` adds GPG output before the record; `i18n.logOutputEncoding` re-encodes `%B`; notes are excluded explicitly |
| `default_runner` | `git <args>` | `-c core.quotePath=true` before `args` | makes the quoting form fixed regardless of user config; the unquoting below handles it |

- Verified from git documentation (git-scm.com `git-diff`): `--default-prefix` "overrides configuration variables such as `diff.noprefix`, `diff.srcPrefix`, `diff.dstPrefix`, and `diff.mnemonicPrefix`"; `--no-relative` countermands `diff.relative`; `--no-renames` turns off rename detection "even when the configuration file gives the default to do so"; `--no-textconv` notes textconv is enabled by default for `git diff` and `git log`; `--submodule` defaults to `diff.submodule`. `--default-prefix` requires a git release from 2023 or later; the repository's toolchain baseline requires Git 2.56 or later, and hosted runners ship current git (not separately verified for `ubuntu-latest` in this session).
- `--no-renames` decision: with renames off, a renamed file appears as a deletion plus an addition whose every line is an added line, so the scanner checks the full content of renamed files (stricter than today, where a pure rename yields no lines). The parser keeps its `rename to` handling for robustness.
- `-c core.quotePath=true` is placed in `default_runner` (before `*args`), so `GitCommandError(args[0], ...)` still reports the subcommand and the reader argument-list test keeps its shape. `ls-files -z` and `cat-file blob` are unaffected by quoting and need no other pin.

### 8.2 Unquoting in `parse_diff`

- Header forms to handle (git C-style quoting applies to the whole prefixed name): `+++ "b/<escaped>"`, `rename to "<escaped>"`, and `Binary files "a/<escaped>" and "b/<escaped>" differ` (either side may be quoted or `/dev/null`).
- Algorithm (`_unquote_c_style(token) -> str`, mirroring git `quote.c` `unquote_c_style`, verified from the git source): the token starts and ends with `"`; scan characters; on `\` read one escape: `a`, `b`, `f`, `n`, `r`, `t`, `v` map to bytes 0x07, 0x08, 0x0C, 0x0A, 0x0D, 0x09, 0x0B; `\\` and `\"` map to the character itself; a digit `0` to `3` followed by two octal digits `0` to `7` maps to that byte value; any other escape, a truncated octal escape, or a missing closing quote raises `ValueError`. Collect bytes and decode as UTF-8 with `surrogateescape` (the same decoding `default_runner` uses), so `\303\257` becomes `ï`.
- Which bytes git quotes (`cq_lookup` in `quote.c`): control bytes 0x00 to 0x1F and 0x7F always (as octal unless a letter escape exists), `"` and `\\` always, and bytes 0x80 and above when `quote_path_fully` (core.quotePath) is set.
- Trailing tab: git appends a tab after the name on `---` and `+++` lines when the name contains a space (`diff.c`, `DIFF_SYMBOL_FILEPAIR_PLUS` writes `strchr(line, ' ') ? "\t" : ""`). The current parser keeps that tab as part of the path for an unquoted name with a space. `_header_path` strips exactly one trailing tab from an unquoted `+++` name. This is a related defect found during this research.
- `_BINARY_HEADER` is replaced by a parser that accepts a quoted or unquoted `b/` side.
- A malformed quoted header raises a `SourceError` subclass (`DiffParseError`), which the CLI maps to exit code 2, instead of reporting a wrong path.

### 8.3 Existing tests that assert current behavior (all in `tests/scripts/privacy/test_privacy_sources.py`)

- `test_reader_passes_exact_git_arguments`: the expected lists for `staged_changes`, `range_changes`, and `commits` change to include the pins (updated).
- `test_default_runner_success`: the expected command gains `-c core.quotePath=true` (updated).
- `test_default_runner_nonzero_exit`: unchanged, because `args[0]` is still the subcommand.
- `test_diff_parsing_added_lines_and_numbers`, `test_diff_parsing_rename_binary_and_deletion`: unchanged (unquoted inputs still parse the same).
- `test_tracked_paths_parse_nul_separated_output`, `test_read_blob_round_trips_bytes`, `test_commits_parse_record_separated_output`, `test_default_runner_git_not_found`: unaffected.
- New tests: quoted `+++`, quoted rename target, quoted binary path, octal UTF-8 decoding, each letter escape, `\\` and `\"`, trailing-tab stripping, and each malformed-quote error (parametrized).
- The `parse_diff` docstring sentence on the limitation is removed; the follow-up entry in the #60 evidence stays as history.

## 9. CI and Tests (Question 8)

- Marker: `integration` is registered in `pyproject.toml`; no test uses it yet. Local gates exclude it by marker and by the `*_integration.py` file suffix (launcher); CI excludes it by marker in `quality-checks`.
- Postgres tests go in `tests/storage/test_storage_postgres_integration.py` with `pytestmark = pytest.mark.integration`, reading the connection URL from `QUICKEN_HELPER_TEST_POSTGRES_URL` and skipping with a reason when it is unset.
- Windows runner (verified from `actions/runner-images`): `windows-latest` maps to Windows Server 2025; its image lists PostgreSQL 17.12 (`postgresql-x64-17`), service status "Stopped", startup type "Disabled". It does not provide Postgres 16. GitHub documentation states service containers require a Linux runner.
- Recommendation: a CI Postgres lane is practical on Linux and is needed to satisfy E2 ("Postgres tests are integration-marked and run in CI only"). Add one job `Postgres integration (Linux)` (`postgres-integration`) on `ubuntu-latest` with a `postgres:16` service container (`POSTGRES_HOST_AUTH_METHOD: trust`, so no password literal is committed; port 5432 mapped on the runner), Python 3.13, `poetry install --with dev`, and `poetry run pytest -m integration tests/storage` with `QUICKEN_HELPER_TEST_POSTGRES_URL` set. Add the job to `needs:` of `full-run-marker` and `ci-required-gate`, and update `CLAUDE.md` `## Trunk and CI` (nine checks and a sub-bullet). The job runs no coverage gate; coverage of Postgres-specific code comes from the Windows unit job (dialect compilation and fakes).
- Windows Postgres 16 in CI is not practical (no preinstalled 16, no service containers, Docker Linux containers on Windows runners not confirmed); it is not a requirement.
- Locally the integration lane is not run (test-execution policy); a plan step that would run it records a non-blocking deviation under `evidence/other/` citing the CI job.

## 10. Dependencies (Question 9)

| Package | Latest (PyPI JSON, read 2026-12-03) | requires-python | Notes |
|---|---|---|---|
| `sqlalchemy` | 2.1.9 | >=3.11 | Requires `typing-extensions>=4.6.0`; `greenlet` only with the `asyncio` extra. Ships inline types. Constraint `^2.1`. |
| `psycopg[binary]` | 3.3.9 | >=3.10 | `binary` extra pins `psycopg-binary==3.3.9`; `tzdata` on win32; `typing-extensions` for Python below 3.13. Windows `win_amd64` wheels exist for CPython 3.10 to 3.15. Ships `py.typed`. Constraint `{version = "^3.3", extras = ["binary"]}`. |
| `keyring` | 25.7.0 | >=3.9 | `pywin32-ctypes>=0.2.0` on win32, `jaraco.classes`, `jaraco.functools`, `jaraco.context`; `importlib_metadata` only below 3.12. Ships `py.typed`. Constraint `^25.7`. |

- Python 3.11 to 3.13 compatible; the project requires 3.12 or later and CI tests 3.13.
- `poetry.lock` impact: `poetry add sqlalchemy@^2.1 "psycopg[binary]@^3.3" keyring@^25.7` adds the three packages and their transitive dependencies to the main group; `pywin32-ctypes` (today packaging only) joins main; the lock hash changes, so both CI virtualenv caches miss once. `poetry check --lock` in the static job verifies the result.
- Packaging: the frozen sidecar (`Desktop packaging smoke`) will bundle the new packages. Imports of `psycopg` happen only through SQLAlchemy's dialect at engine creation, and the sidecar creates engines lazily, so the handshake smoke does not load them. Whether the frozen build loads `psycopg_binary` and the keyring backend at run time is not verified here (recorded risk).
- No `alembic`, `pydantic`, or `platformdirs` runtime dependency.

## 11. File Inventory (Question 10)

Production files (create unless marked edit):

1. `quicken_helper/storage/__init__.py`
2. `quicken_helper/storage/types.py` (`ExactDecimal`)
3. `quicken_helper/storage/engines.py` (engine factories, SQLite pragmas)
4. `quicken_helper/storage/database.py` (`Database`)
5. `quicken_helper/storage/upsert.py`
6. `quicken_helper/storage/migrations.py` (registry, runner, errors)
7. `quicken_helper/storage/catalog.py` (`MIGRATION_PROVIDERS`, core migration v1)
8. `quicken_helper/storage/selection.py` (engine selection, probe, `StorageStatus`, identity check)
9. `quicken_helper/storage/postgres_container.py` (helper and `main`)
10. `quicken_helper/storage/README.md` (repository-class pattern; Markdown)
11. `quicken_helper/settings/__init__.py`
12. `quicken_helper/settings/paths.py`
13. `quicken_helper/settings/model.py`
14. `quicken_helper/settings/validation.py`
15. `quicken_helper/settings/store.py` (store and file-system adapter)
16. `quicken_helper/credentials/__init__.py`
17. `quicken_helper/credentials/store.py` (key, protocol, in-memory fake, policy)
18. `quicken_helper/credentials/keyring_store.py`
19. `quicken_helper/sidecar/handlers_settings.py`
20. `quicken_helper/sidecar/foundation_services.py`
21. `quicken_helper/sidecar/context.py` (edit: three service fields)
22. `quicken_helper/sidecar/dispatcher.py` (edit: merge table; docstring "16 D3 names")
23. `quicken_helper/sidecar/__init__.py` (edit: module list docstring)
24. `contracts/sidecar-protocol/v1/common.schema.json` (edit: `settings`, `settings_changes`)
25. `contracts/sidecar-protocol/v1/methods/settings.get.schema.json`, `settings.update.schema.json`, `storage.status.schema.json`
26. `contracts/sidecar-protocol/v1/examples/` six files: `<method>.request.json` and `<method>.response.json` for the three methods
27. `desktop/shared/protocol/v1-methods.ts` (edit)
28. `deploy/postgres/compose.yaml`
29. `scripts/privacy/sources.py` (edit)
30. `pyproject.toml`, `poetry.lock` (edit)
31. `.gitignore` (edit)
32. `.github/workflows/ci.yml` (edit: `postgres-integration` job and `needs:`)
33. `CLAUDE.md` (edit: architecture list gains `storage`, `settings`, `credentials`; CI check list)
34. `.dev/epics/all-in-one-helper/epic.md` (edit: E2 unreachable behavior)
35. `docs/developer-tooling.md` (edit: Postgres container setup section)

Test files (unique base names; create unless marked edit):

- `tests/storage/test_storage_types.py`, `test_storage_engines.py`, `test_storage_database.py` (with upsert), `test_storage_migrations.py`, `test_storage_catalog.py`, `test_storage_selection.py`, `test_storage_postgres_container.py`, `test_storage_postgres_integration.py` (integration-marked)
- `tests/settings/test_settings_paths.py`, `test_settings_model.py`, `test_settings_validation.py`, `test_settings_store.py`
- `tests/credentials/test_credential_store.py`, `test_keyring_credential_store.py`
- `tests/sidecar/test_sidecar_settings_handlers.py`, `tests/sidecar/test_sidecar_foundation_services.py`; edits: `tests/sidecar/sidecar_harness.py`, `tests/sidecar/test_sidecar_contract.py`
- Edits: `tests/desktop/contracts/protocol-v1.contract.test.ts`, `tests/desktop/shared/protocol/v1-methods.test.ts`, `tests/desktop/shared/ipc/channels.test.ts`, `tests/scripts/privacy/test_privacy_sources.py`

Suggested grouping toward about 20 tasks: dependencies (1); storage types, engines, database, upsert (3); migrations and catalog (2); selection (1); settings (3); credentials (2); container helper and compose (2); sidecar handlers, services, contracts, TypeScript types (4); privacy pins and unquoting (2); CI job, docs, CLAUDE.md, epic E2 (1 to 2).

## 12. Behavior Semantics and Edge Cases

- Decimal: float input rejected; inexact quantization rejected; NaN and infinity rejected; negative values allowed; exponent forms never stored.
- Migrations: duplicate key, gap, unknown dependency, cycle, schema ahead, failure mid-migration (transaction rolled back, version row absent, later migrations not run), second run no-op.
- Engine selection: not configured (SQLite), configured and reachable (ready), unreachable (unavailable, no SQLite opened), identity mismatch, missing database password in the vault (unavailable with `detail` naming the missing credential, not the value), credential store unavailable.
- Settings: missing file, empty file, invalid JSON, wrong types, out-of-range port, invalid date, unknown section key, unknown top-level key preserved, atomic write failure leaves the previous file intact.
- Credentials: absent key returns `None`; delete of absent key succeeds; backend unavailable maps to `CredentialStoreUnavailableError`; retailer not opted in.
- Privacy: every escape form, malformed quoting, trailing tab, quoted binary paths, quoted rename target.

## 13. Testing Implications

- Unit tests only on in-memory SQLite (`StaticPool`) and fakes; no temporary files, real waits, network, or processes. Clock and password generator injected.
- Postgres-specific production branches (dialect impl, URL, upsert compilation) are covered by compiling against `postgresql.dialect()`.
- Property tests with `hypothesis` (already a dev dependency) for the decimal round trip and for unquoting (quote then unquote round trip over arbitrary byte strings, using a test-side quoting function that follows `cq_lookup`).
- Per-file coverage of 85% line and 75% branch applies to every new and modified production file, including `scripts/privacy/sources.py`.
- Contract tests on both sides validate the new schemas and examples; the TypeScript fixture map is compile-enforced.

## Numeric Derivation Evidence

The counts below are proposed for test assertions (section 2.4), not for a `spec.md` acceptance criterion.

### Claim N1: current v1 method count is 16 (becomes 19)

- Complete Family: every method name the sidecar dispatcher serves.
- Exhaustive Search Scope: `quicken_helper/sidecar/dispatcher.py` (`Dispatcher.__init__` table), `handlers_session.py` (`SESSION_HANDLERS`), `handlers_match.py` (`MATCH_HANDLERS`); cross-check scope `contracts/sidecar-protocol/v1/methods/`.
- Inclusion Rules: a key of `Dispatcher._handlers`; a file `*.schema.json` in `methods/`.
- Exclusion Rules: notifications (`task.progress`, `task.finished`).
- Primary Search Strategy or Query Expression: read the four literal keys in `Dispatcher.__init__` plus the keys of `SESSION_HANDLERS` and of `MATCH_HANDLERS` (grep `^    "[a-z_.]+": handle_` in `handlers_match.py`).
- Primary Member Set: system.handshake, system.ping, system.shutdown, task.cancel, session.load_qif, session.load_excel, session.save, convert.run, match.transactions.run, match.transactions.list, match.transactions.pair, match.transactions.unpair, match.categories.run, match.categories.list, match.categories.pair, match.categories.unpair.
- Primary Count: 16.
- Cross-check Search Strategy or Query Expression: glob `contracts/sidecar-protocol/v1/methods/*.schema.json`.
- Cross-check Member Set: convert.run, match.categories.list, match.categories.pair, match.categories.run, match.categories.unpair, match.transactions.list, match.transactions.pair, match.transactions.run, match.transactions.unpair, session.load_excel, session.load_qif, session.save, system.handshake, system.ping, system.shutdown, task.cancel.
- Cross-check Count: 16.
- Member-set Comparison: the normalized sorted sets are identical (16 members each). Adding `settings.get`, `settings.update`, `storage.status` gives 19; the renderer allowlist (non-`system.` names) goes from 13 to 16.

### Claim N2: current schema file count is 21 (becomes 24)

- Complete Family: every `*.schema.json` under `contracts/sidecar-protocol/v1/`.
- Exhaustive Search Scope: the whole `contracts/sidecar-protocol/v1/` tree.
- Inclusion Rules: file name ends in `.schema.json`.
- Exclusion Rules: examples.
- Primary Search Strategy or Query Expression: glob `contracts/sidecar-protocol/**` and count `.schema.json` entries by folder.
- Primary Member Set: common, envelope, errors (3); the 16 method schemas of N1; task.finished, task.progress notification schemas (2).
- Primary Count: 21.
- Cross-check Search Strategy or Query Expression: the committed assertion `len(list(CONTRACT_ROOT.rglob("*.schema.json"))) == 21` in `test_contract_completeness`, which passes on the current tree (CI green on the latest merge recorded in the #60 evidence).
- Cross-check Member Set: the files `rglob` returns, which is the same tree enumerated recursively.
- Cross-check Count: 21.
- Member-set Comparison: both enumerate the same 21 files; three new method schemas give 24, because `settings` definitions go into `common.schema.json`.

## Automation Feasibility

| Step | Human needed | How it is avoided or recorded without blocking |
|---|---|---|
| Docker Desktop installation on the owner's machine | Yes, once | Not required by any code path: SQLite is the default engine. The helper reports "Docker not found" with remediation text and exits non-zero; no prompt. Recorded as an owner follow-up. |
| First container start (`up`) | No, after Docker exists | The helper generates and vaults the password and starts the container non-interactively; the owner runs one command, or a later child exposes it through the sidecar. |
| Windows Credential Manager access | No | `keyring` uses the user's vault without prompts on Windows; an unavailable backend maps to a status, not a prompt. |
| Claude API key entry | Yes (child 5 scope) | Not needed in this child; recorded for child 5 (settings panel input through a credentials method). |
| Retailer password opt-in | Optional | Off by default; no interaction required. |
| CI Postgres lane | No | Service container on `ubuntu-latest`, no secret (trust auth). |
| Ruleset or required-check change | No | `CI Required Gate` remains the single required context; the new job is added to its `needs:`. |
| Postgres integration tests locally | No | Not run locally (policy); recorded as a non-blocking deviation citing the CI job. |
| Engine switch after an outage or identity mismatch | Optional | Status flag and a settings change; processing is never blocked by a prompt. |

## Pre-Mortem

- Review checklists: a reviewer can block on a silent-split path (any code that opens SQLite while `storage.engine` is `postgres`), on a secret in argv, logs, settings, or a fixture (PRV007 `sk-ant-` form), or on an E2 contradiction without the epic narrative edit. Mitigation: the plan carries an explicit selection test for the unreachable case, an argv-versus-environment assertion in the helper tests, synthetic API-key fixtures that do not match PRV007, and the E2 edit task.
- Coverage: per-file 85% line and 75% branch on about 20 new Python files and the edited `sources.py`, `context.py`, `dispatcher.py`, and `v1-methods.ts`; the risk is the thin I/O adapters (keyring adapter, settings file adapter, process runner) and Postgres-only branches. Mitigation: injected seams with fakes, monkeypatched `os.replace`, `subprocess.run`, and `shutil.which`, and dialect compilation tests; the plan reads per-file figures from the coverage JSON of the final gate.
- Mirror parity: not applicable to harness mirrors, because this change edits no `.claude/`, `.agents/`, `.codex/`, or bundle file; the protocol has its own parity (Python schemas and TypeScript `MethodMap`), which the plan covers by editing `D3_METHODS`, the schema count, `METHOD_NAMES` count, and the allowlist count in the same task as the schemas.
- File size: `quicken_helper/sidecar/payloads.py` is 489 lines and must not receive the new readers; new logic goes into `handlers_settings.py` and new storage, settings, and credentials modules each kept under 500 lines; test files split by module as listed.
- Test isolation: a test that constructs a default credential store or settings store could touch the real vault or `%APPDATA%`. Mitigation: the keyring adapter has no default backend, the settings store has no default file system, and only the composition root (`foundation_services.py`, helper `main`) wires real ones; `foundation_services.py` tests inject environment and factories. Test module base names are unique because `tests/` has no `__init__.py`.
- CI-only behavior: the `postgres-integration` job runs only in CI (Linux, service container), so its first failure can appear only on the pull-request run; the new dependencies change `poetry.lock`, so `poetry check --lock` and both virtualenv caches are exercised only in CI; `Desktop packaging smoke` bundles the new packages. Mitigation: skip-with-reason when the URL is unset, lazy engine creation so the frozen handshake does not import the driver, and a green CI run recorded before merge.
- Evidence: the plan must write baselines, task checks, the integration-lane deviation, and CI results under `.dev/active/0063-storage-settings-foundation/evidence/<kind>/` with UTC write-time stamps; evidence must contain no host paths, user names, or real credentials, and the privacy scan must stay green on the branch commits.

## Recommendation Summary

- Storage: SQLAlchemy 2.1 Core, `ExactDecimal` decorator (decimal text on SQLite, `NUMERIC` on PostgreSQL, quantize with inexact trap), SQLite with `autocommit=False` connect argument and `StaticPool` in tests, in-house per-package migration registry keyed by `(package, version)`; Alembic rejected.
- Unreachable Postgres: `unavailable` status, no SQLite fallback, bounded timeout, re-probe on demand, identity row against silent splits; update E2 narrative.
- Container: compose project `quicken-helper-postgres`, own volume, `127.0.0.1:55432`, password only through the helper's child-process environment; helper in Python with an injected process runner.
- Privacy: pins on both `git diff` calls and the `git log` call, `core.quotePath=true` in the runner, C-style unquoting per git `quote.c`, trailing-tab fix.
- CI: Linux `postgres:16` service-container job for the integration lane; Windows runners provide only Postgres 17 (stopped, disabled) and no service containers.
