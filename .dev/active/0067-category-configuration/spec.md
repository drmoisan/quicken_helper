# category-configuration — Spec

- **Issue:** #67
- **Parent (optional):** #62 (all-in-one-helper), child 2; integration branch `epic/all-in-one-helper-integration`
- **Owner:** drmoisan
- **Last Updated:** 2026-12-03
- **Status:** Draft
- **Version:** 0.2
- **Work Mode:** full-feature
- **Design basis:** `.dev/active/0067-category-configuration/research/2026-12-03T17-20-category-configuration-research.md`

## Overview

The categorizer of epic #62 (child 5) needs a loaded, validated, and versioned category definition, a local family profile, and a deterministic date-rule engine for birthday and Christmas purchases. None of these exist. This child adds the Python package `quicken_helper/categories/`, a version-history table registered as a storage migration, six additive sidecar methods, and a settings panel under `desktop/renderer/settings/`. The category definition is user-editable: an invalid edit is rejected with precise issues while the previous valid version stays active.

## Scope and Non-Goals

In scope:

- XML loading, safety checks, and validation of the category definition (rule table below).
- Shipped default as package data; first-run copy to the user data directory; keep-last-valid reload.
- Content hash and version history (SQLAlchemy Core table, migration, repository class).
- Family profile model, JSON file, validation, age at purchase, LLM projection.
- Pure E5 date-rule engine.
- Six synchronous sidecar methods with schemas, examples, and contract tests on both sides.
- Settings panel for definition status, validation, versions, and the family profile.
- PyInstaller `--collect-data quicken_helper.categories` in the `package:sidecar` script.

Non-goals:

- No categorization, LLM call, prompt rendering, or cache (child 5). The rule "gifts for other children's parties are `Celebrations: Birthday`" is prompt guidance for child 5, not an engine rule (D-E8).
- No in-app XML editor; the user edits the working copy file outside the application and reloads.
- No change to `.github/workflows/ci.yml`, `CLAUDE.md`, the preload layer, or the main process (D-S2).
- No runtime test of the frozen sidecar reading the data file (D-S2).
- No new runtime dependency; no `defusedxml` (D-X1). No use of `CredentialStore` or the child-1 settings JSON (A8).
- No validation of short-form references without a group prefix (D-V3).
- No multi-child targeting in the date-rule engine (D-E7).

## Epic Decisions Implemented and Consumed

| Decision | Relation | How this child applies it |
|---|---|---|
| E1 | Implemented | New package `quicken_helper/categories/`; pure modules separate from I/O modules. |
| E4 | Implemented | XML definition, shipped default, working copy in the user data directory, validation, content hash plus stored history, keep-last-valid, local family profile, age at purchase date. |
| E5 | Implemented | Pure date-rule engine; decision table T0/U1/C1-C5/H1-H4; ambiguities fixed by D-E1 to D-E8. |
| E12 | Implemented | Six additive `categories.*` methods; `protocol_version` stays `1.0`; schemas, examples, contract tests in Python and Jest. |
| E14 | Implemented | Settings panel under `desktop/renderer/settings/`, following the renderer, preload, and layer rules. |
| E2 | Consumed | Storage `Engine`, ordered migration registry, per-package repository class, in-memory SQLite unit tests, Postgres tests integration-marked. |
| E3 | Consumed | Per-user data directory `%APPDATA%/quicken_helper/`. The settings JSON and `CredentialStore` are not used (A8). |
| E13 | Consumed | No new runtime dependency; `sqlalchemy` arrives with child 1. |
| E8 | Contract for child 5 | The content hash is the category-definition version that child 5 uses as a cache-key component. |

## Upstream Contract (child 1)

Child 1 (`storage-settings-foundation`) is not merged. This child assumes the following shapes from E2 and E3 and reaches each one only through a constructor seam or a function parameter:

| ID | Assumed upstream shape | Seam in this child |
|---|---|---|
| A1 | `quicken_helper.settings` provides the per-user data directory as a `pathlib.Path` (`%APPDATA%/quicken_helper/`). | `data_dir: Callable[[], Path]` |
| A2 | `quicken_helper.storage` provides a SQLAlchemy 2.x Core `Engine` for the active engine (Postgres or SQLite fallback). | `engine: Callable[[], Engine]` |
| A3 | An ordered, versioned migration registry; each package contributes migrations with a stable identifier and `upgrade(connection)` using Core DDL. | `CATEGORY_MIGRATIONS` plus `upgrade(connection: Connection) -> None` |
| A4 | Per-package repository classes take a `Connection` or `Engine` and own their tables. | `CategoryVersionRepository(engine)` |
| A5 | Unit tests may use `create_engine("sqlite+pysqlite://", poolclass=StaticPool)`; `sqlalchemy` is a runtime dependency added by child 1. | Tests only |
| A6 | Postgres-backed tests are `@pytest.mark.integration` and run in CI only. | Postgres repository test is integration-marked |
| A7 | Child 1 wires a storage handle into the sidecar, or this child adds a `SidecarServices` factory field. | `SidecarServices.open_category_services` (below) |
| A8 | `CredentialStore` and the settings JSON are not used by this child. | none |
| A9 | Table names use the prefix `categories_`. | Table-name constant `VERSIONS_TABLE_NAME` |

Binding rule: the only module that imports from `quicken_helper.settings` or `quicken_helper.storage` is `quicken_helper/categories/binding.py`. It holds `open_category_services()` and the migration registration. When child 1's merged spec differs from A1-A7, only `binding.py` changes. Every other module in `quicken_helper/categories/` receives the data directory, the engine, the file store, and the clock as parameters.

## Package Layout (E1)

| Module | Kind | Content |
|---|---|---|
| `__init__.py` | pure | Re-exports of the public interfaces below. |
| `model.py` | pure | `Category`, `CategoryGroup`, `CategoryDefinition`, `BIRTHDAY_CATEGORY`, `CHRISTMAS_CATEGORY`. |
| `parser.py` | pure | Size, encoding, and DTD checks; ElementTree parse; structural rules; canonical XML serializer. |
| `references.py` | pure | Anchored reference extraction and resolution (D-V3). |
| `validator.py` | pure | `ValidationIssue`, `ValidationResult`, `DefinitionLoadResult`, `load_definition`. |
| `content_hash.py` | pure | Canonical JSON and SHA-256. |
| `profile.py` | pure | Profile model, validation, age, LLM projection. |
| `date_rules.py` | pure | E5 engine. |
| `file_store.py` | seam | `TextFileStore` Protocol, `LocalFileStore`. |
| `versions.py` | seam | `VersionRecord`, `CategoryVersionStore` Protocol. |
| `version_repository.py` | I/O | Table, `CategoryVersionRepository`, `CATEGORY_MIGRATIONS`, `upgrade`. |
| `working_copy.py` | state | `CategoryConfiguration` (keep-last-valid state machine). |
| `profile_store.py` | I/O via seam | `FamilyProfileStore`, JSON (de)serialization. |
| `binding.py` | wiring | `CategoryServices`, `open_category_services`, migration registration (child-1 binding). |
| `data/categories-definition.xml` | data | Byte copy of `.dev/epics/all-in-one-helper/inputs/categories-definition.xml`. |

Sidecar additions: `quicken_helper/sidecar/handlers_categories.py` (`CATEGORY_HANDLERS`) and `quicken_helper/sidecar/payloads_categories.py` (readers and serializers). Modified: `dispatcher.py` (merge `**CATEGORY_HANDLERS`, update the method-count docstrings) and `context.py` (factory field and `SidecarState.categories` slot). `payloads.py` does not grow.

## Public Interfaces (for child 5)

All dataclasses are `@dataclass(frozen=True, slots=True)` with invariants checked in `__post_init__`. Signatures are binding; child 5 imports from `quicken_helper.categories`.

| Module | Symbol | Signature or shape |
|---|---|---|
| `model` | `BIRTHDAY_CATEGORY` | `Final[str] = "Celebrations: Birthday"` |
| `model` | `CHRISTMAS_CATEGORY` | `Final[str] = "Celebrations: Christmas"` |
| `model` | `Category` | `name: str`, `description: str`, `rule: str` |
| `model` | `CategoryGroup` | `name: str`, `categories: tuple[Category, ...]` |
| `model` | `CategoryDefinition` | `groups: tuple[CategoryGroup, ...]`; `categories -> tuple[Category, ...]` (document order); `category_names() -> frozenset[str]`; `category_count -> int`; `group_count -> int` |
| `validator` | `ValidationIssue` | `code: str`, `element_path: str`, `reason: str` |
| `validator` | `ValidationResult` | `issues: tuple[ValidationIssue, ...]`; `valid -> bool` (true when `issues` is empty) |
| `validator` | `DefinitionLoadResult` | `definition: CategoryDefinition \| None`, `validation: ValidationResult`; `definition` is `None` exactly when `validation.valid` is false |
| `validator` | `load_definition` | `(data: bytes) -> DefinitionLoadResult`; never raises for content errors |
| `parser` | `serialize_definition` | `(definition: CategoryDefinition) -> str` canonical XML; `load_definition(serialize_definition(d).encode("utf-8")).definition == d` |
| `content_hash` | `compute_content_hash` | `(definition: CategoryDefinition) -> str`; 64 lowercase hex characters |
| `working_copy` | `DefinitionSource` | `StrEnum`: `working_copy`, `history`, `shipped_default` |
| `working_copy` | `ActiveDefinition` | `definition: CategoryDefinition`, `content_hash: str`, `source: DefinitionSource`, `recorded_at: datetime` (UTC) |
| `working_copy` | `ReloadOutcome` | `accepted: bool`, `active: ActiveDefinition`, `validation: ValidationResult` |
| `working_copy` | `CategoryConfiguration` | `__init__(*, data_dir: Callable[[], Path], file_store: TextFileStore, shipped_default: Callable[[], bytes], versions: CategoryVersionStore, clock: Callable[[], datetime])`; `active -> ActiveDefinition`; `last_validation -> ValidationResult`; `working_copy_path -> Path`; `reload() -> ReloadOutcome`; `list_versions() -> tuple[VersionRecord, ...]` |
| `working_copy` | `DefinitionIOError` | `Exception` subclass raised for read or write failures of the working copy |
| `profile` | `Gender` | `StrEnum`: `female`, `male`, `unspecified` (D-P3) |
| `profile` | `MonthDay` | `month: int`, `day: int` (Feb 29 valid) |
| `profile` | `ChildProfile` | `label: str`, `gender: Gender`, `birth_date: date` |
| `profile` | `FamilyProfile` | `schema_version: int` (`1`), `children: tuple[ChildProfile, ...]`, `celebration_dates: tuple[MonthDay, ...]`; `FamilyProfile.empty() -> FamilyProfile` |
| `profile` | `validate_profile` | `(raw: object, *, today: date) -> ProfileParseResult` with `profile: FamilyProfile \| None`, `validation: ValidationResult` |
| `profile` | `age_at` | `(birth_date: date, on: date) -> int` |
| `profile` | `LlmChild` | `label: str`, `age: int`, `gender: Gender`; `as_json() -> dict[str, str \| int]` with keys `label`, `age`, `gender` |
| `profile` | `project_for_llm` | `(profile: FamilyProfile, purchase_date: date) -> tuple[LlmChild, ...]`, sorted by label |
| `profile_store` | `FamilyProfileStore` | `__init__(*, data_dir: Callable[[], Path], file_store: TextFileStore, clock: Callable[[], datetime])`; `load() -> ProfileParseResult`; `save(profile: FamilyProfile) -> None`; `profile_path -> Path` |
| `date_rules` | `ItemAttributes` | `target_child: str \| None`, `event_hosting: bool` |
| `date_rules` | `ReviewReason` | `StrEnum`: `unknown_child_label`, `december_birthday_pre_christmas`, `birthday_christmas_overlap`, `event_hosting_pre_christmas` |
| `date_rules` | `CategoryDecision` | `category: str` (one of the two target constants) |
| `date_rules` | `ReviewFlag` | `reason: ReviewReason` |
| `date_rules` | `NoDecision` | no fields |
| `date_rules` | `DateRuleOutcome` | `CategoryDecision \| ReviewFlag \| NoDecision` |
| `date_rules` | `evaluate_date_rules` | `(purchase_date: date, profile: FamilyProfile, attributes: ItemAttributes) -> DateRuleOutcome`; pure, never raises for a valid profile |
| `file_store` | `TextFileStore` | Protocol: `read_bytes(path: Path) -> bytes \| None` (`None` when absent), `write_bytes(path: Path, data: bytes) -> None` |
| `versions` | `VersionRecord` | `content_hash: str`, `recorded_at: datetime`, `category_count: int`, `group_count: int`, `source: DefinitionSource`, `canonical_xml: str` |
| `versions` | `CategoryVersionStore` | Protocol: `record(record: VersionRecord) -> bool` (true when inserted), `list_versions() -> tuple[VersionRecord, ...]` (newest first), `latest() -> VersionRecord \| None` |
| `version_repository` | `CategoryVersionRepository` | `__init__(engine: Engine)`; implements `CategoryVersionStore` |
| `version_repository` | `CATEGORY_MIGRATIONS`, `upgrade` | `tuple[CategoryMigration, ...]` with one entry `categories_0001_definition_versions`; `upgrade(connection: Connection) -> None` |
| `binding` | `CategoryServices` | `configuration: CategoryConfiguration` (property, built on first access, raises `StorageUnavailableError` while storage is not ready), `profile_store: FamilyProfileStore` |
| `binding` | `open_category_services` | `() -> CategoryServices`; production wiring from A1 and A2 |

Child 5 obtains the version identifier as `configuration.active.content_hash` and the LLM projection as `[c.as_json() for c in project_for_llm(profile, purchase_date)]`.

## Behavior

### 1. Definition loading and validation

`load_definition` runs these steps in order, stops at the first failing pre-parse step (codes `too_large` to `xml_malformed`), and otherwise collects all structural and semantic issues. A definition is accepted only with zero issues.

1. Reject input larger than 1 MiB (1,048,576 bytes).
2. Decode strictly as UTF-8; strip one leading U+FEFF.
3. Reject any `<!DOCTYPE` or `<!ENTITY` in the decoded text.
4. Parse with `xml.etree.ElementTree.fromstring` carrying the single-line suppression `# noqa: S314 - parsing trusted local configuration file`. Processing instructions (including the shipped `xml-stylesheet` instruction) and comments are dropped by the default tree builder.
5. Apply the structural and semantic rules. Attribute values are stripped of leading and trailing whitespace before every rule and before they enter the model.

`element_path` is `/` for pre-parse codes; otherwise it combines 1-based position and name, for example `/MECECategories/Group[7][@name='Kids']/Category[2][@name='Kids: Diapers and Baby']/@rule`.

| Code | Rule | Reason content |
|---|---|---|
| `too_large` | Input larger than 1 MiB. | Actual byte size and the limit. |
| `encoding_invalid` | Not valid UTF-8. | Byte offset of the first invalid byte. |
| `dtd_forbidden` | `<!DOCTYPE` or `<!ENTITY` present. | The construct found. |
| `xml_malformed` | `ET.ParseError`. | Line and column from `ParseError.position`. |
| `root_invalid` | Root tag is not `MECECategories`. | The tag found. |
| `unexpected_element` | Child of root other than `Group`, child of `Group` other than `Category`, or any child of `Category`. | The tag found. |
| `unexpected_text` | Non-whitespace text or tail text directly inside root, `Group`, or `Category`. | First 40 characters of the text. |
| `missing_attribute` | `Group@name`, or `Category@name`, `@description`, `@rule` absent. | Attribute name. |
| `empty_attribute` | One of those attributes blank after stripping. | Attribute name. |
| `empty_group` | A group with no categories. | Group name. |
| `duplicate_group_name` | Two groups with the same name. | Name and first position. |
| `duplicate_category_name` | Two categories with the same name (exact comparison after stripping). | Name and first position. |
| `group_prefix_mismatch` | `normalize(first segment of category name) != normalize(group name)` (D-V2). | Both normalized values. |
| `unresolved_reference` | A reference start in `rule` or `description` has no resolving target (D-V3). | Fragment up to the next `)`, `.`, `;`, or `,`, at most 80 characters. |
| `missing_date_rule_target` | `BIRTHDAY_CATEGORY` or `CHRISTMAS_CATEGORY` absent. | The missing name. |

Name segments: the separator is `": "`; the first segment is the text before the first separator, or the whole name when there is none. Unknown attributes are ignored and unknown elements rejected (D-V1).

Reference resolution (D-V3):

- Display prefixes: the first segments of every category name that contains a separator.
- Reference start: an occurrence of `<display prefix>: ` in `rule` or `description` text at the text start or after a character that is not a letter or digit.
- Targets: (a) every category name; (b) every hierarchy ancestor, a prefix of a category name ending just before a separator and having at least two segments (for example `Shopping: Electronics`); (c) every category name with one trailing parenthesized qualifier removed (for example `Home: Home Services`).
- At each start, the longest target that the text begins with and that is followed by end of text or a character that is not a letter or digit resolves the reference. No match yields `unresolved_reference`.

Shipped default: `quicken_helper/categories/data/categories-definition.xml` is read through `importlib.resources.files("quicken_helper.categories").joinpath("data/categories-definition.xml").read_bytes()`. It loads with 82 categories, 18 groups, and zero issues (derivation evidence N1 and N2 in the research record). The `data` directory has no `__init__.py`.

No production file added by this child outside `model.py` and the `data/` XML contains a category name literal; `BIRTHDAY_CATEGORY` and `CHRISTMAS_CATEGORY` are the only hard-coded category names.

### 2. Content hash

- `canonical_json(definition)`: JSON `{"groups":[{"name":…,"categories":[{"name":…,"description":…,"rule":…}]}]}` in document order, keys emitted in exactly that order, `ensure_ascii=False`, `separators=(",", ":")`, encoded UTF-8, from the stripped model values.
- `compute_content_hash`: SHA-256 of those bytes, lowercase hex.
- Independent of LF or CRLF line endings, a BOM, processing instructions, comments, attribute order, indentation, and whitespace outside attribute values.
- Changes when any name, description, or rule changes, or when groups or categories are reordered.
- No test pins the hash of the shipped file.

### 3. Version history and migration

- Table `categories_definition_versions` (name held in `VERSIONS_TABLE_NAME`): `id` integer primary key; `content_hash` text unique not null; `recorded_at` text ISO-8601 UTC not null; `category_count` integer not null; `group_count` integer not null; `source` text not null (`working_copy` or `shipped_default`); `canonical_xml` text not null.
- `upgrade(connection)` creates the table with SQLAlchemy Core DDL and is idempotent (`checkfirst`). `CATEGORY_MIGRATIONS` holds one entry, identifier `categories_0001_definition_versions`.
- `record` inserts only when `content_hash` is unknown and returns whether it inserted. `list_versions` orders by `recorded_at` descending, then `id` descending. `latest` returns the first of that order or `None`.
- `canonical_xml` is `serialize_definition(definition)`; it is used for the history fallback.

### 4. Working copy state machine (keep-last-valid)

Working copy path: `data_dir() / "categories-definition.xml"`. Construction performs the initial load.

| Step | Condition | Result |
|---|---|---|
| W1 First run | Working copy absent (`read_bytes` returns `None`) | Write the shipped default bytes to the working copy, then load it (W2). |
| W2 Valid | Working copy validates | Active becomes the working copy definition, source `working_copy`; version recorded (idempotent by hash); `last_validation` valid. |
| W3 Invalid, active present | Reload of an invalid working copy while a definition is active | Active unchanged; `last_validation` holds the issues; `ReloadOutcome.accepted` false. |
| W4 Invalid, nothing active, history present | Initial load of an invalid working copy | Active is `latest()` from history, parsed from `canonical_xml`, source `history`; `last_validation` holds the issues. |
| W5 Invalid, nothing active, no history | Initial load of an invalid working copy, empty history | Active is the shipped default, source `shipped_default`; version recorded; `last_validation` holds the issues. |
| W6 I/O failure | `read_bytes` or `write_bytes` raises `OSError` | `DefinitionIOError` raised; active unchanged. |

- Reload never raises for invalid content.
- The working copy is never written after W1; an invalid edit stays on disk for the user to correct.
- `recorded_at` of the active definition is the recorded version's timestamp (from the injected clock at first recording).

### 5. Family profile

Model: see Public Interfaces. File: `data_dir() / "family-profile.json"` (D-P1). JSON form:

```json
{"schema_version": 1,
 "children": [{"label": "child-1", "gender": "female", "birth_date": "2016-03-14"}],
 "celebration_dates": [{"month": 9, "day": 10}]}
```

Validation collects every issue; `element_path` is a JSON path such as `children[1].birth_date` (0-based index).

| Code | Rule |
|---|---|
| `profile_malformed` | File is not valid UTF-8 JSON, or the top level or a member has the wrong JSON type. |
| `schema_version_unsupported` | `schema_version` is not `1`. |
| `too_many_children` | More than 20 children. |
| `label_invalid` | Label does not match `^child-[1-9][0-9]{0,2}$`. |
| `label_duplicate` | Two children with the same label. |
| `gender_invalid` | Gender not in `female`, `male`, `unspecified`. |
| `birth_date_invalid` | Not a valid `YYYY-MM-DD` calendar date. |
| `birth_date_in_future` | Birth date after the injected clock's current date. |
| `too_many_celebration_dates` | More than 50 celebration dates. |
| `month_day_invalid` | Month not 1-12, or day not valid for that month in a leap year (Feb 29 valid). |
| `celebration_duplicate` | Two equal month-days. |

- Absent file: empty profile, valid. Invalid file: `load` returns the empty profile with the issues; the engine and projection callers use the empty profile.
- `save` serializes with the JSON form above (keys in that order, UTF-8, trailing newline) through `TextFileStore`. `LocalFileStore.write_bytes` writes a sibling file in the same directory and calls `os.replace`.
- Age: `observed(md, year)` is the month-day in that year, with Feb 29 observed on Feb 28 in a non-leap year (D-E4). `age_at(b, P) = P.year - b.year - (1 if P < observed(b, P.year) else 0)`.
- LLM projection: one `LlmChild(label, age_at(birth_date, P), gender)` per child whose `birth_date` is on or before `P`, sorted by label (D-P2). Birth dates and celebration dates never appear. JSON: `[{"label":"child-1","age":9,"gender":"female"}]`.

### 6. Date-rule engine (E5)

Inputs: `purchase_date` P, `profile`, `attributes`. Definitions (Y = P.year; all bounds inclusive):

| Name | Definition |
|---|---|
| `observed(md, y)` | Month-day in year y; Feb 29 observed on Feb 28 in a non-leap year (D-E4). |
| `next_occurrence(md, P)` | `observed(md, Y)` if on or after P, else `observed(md, Y+1)`. |
| `BW(md, P)` | `0 <= (next_occurrence(md, P) - P).days <= 14` (D-E2). |
| `CW` | Dec 11 through Dec 24 of Y. |
| `RW` | Dec 4 through Dec 24 of Y (D-E1). |
| `late_dec(c)` | Child c's birthday month-day is Dec 25 through Dec 31. |
| `LDW(c, P)` | `late_dec(c)` and Dec 25 of Y <= P <= `observed(c.birthday, Y)`. |

Decision table, evaluated top-down, first match wins:

| Row | Condition | Output |
|---|---|---|
| T0 | `target_child is None` and not `event_hosting` | `NoDecision` |
| U1 | `target_child` set and no child has that label | `ReviewFlag(unknown_child_label)` (D-E5) |
| C1 | target c has a December birthday and P in RW | `ReviewFlag(december_birthday_pre_christmas)` |
| C2 | target c and `LDW(c, P)` | `CategoryDecision(BIRTHDAY_CATEGORY)` |
| C3 | target c, P in CW, and `BW(c.birthday, P)` | `ReviewFlag(birthday_christmas_overlap)` (D-E3) |
| C4 | target c and P in CW | `CategoryDecision(CHRISTMAS_CATEGORY)` |
| C5 | target c and `BW(c.birthday, P)` | `CategoryDecision(BIRTHDAY_CATEGORY)` |
| F | target c set, no C row matched | Continue to H1 if `event_hosting`, else `NoDecision` (D-E6) |
| H1 | `event_hosting` and P in RW | `ReviewFlag(event_hosting_pre_christmas)` |
| H2 | `event_hosting` and some child c with `LDW(c, P)` | `CategoryDecision(BIRTHDAY_CATEGORY)` |
| H3 | `event_hosting` and (some child with `BW(birthday, P)` or some celebration date d with `BW(d, P)`) | `CategoryDecision(BIRTHDAY_CATEGORY)` |
| H4 | otherwise | `NoDecision` |

Boundary matrix (synthetic profile; child-1 is the target unless stated; `event_hosting` false unless stated; birth years are invented and irrelevant to the rules):

| ID | Child-1 birthday | P | Expected | Row |
|---|---|---|---|---|
| BM-1 | Jun 15 | 2025-05-31 | `NoDecision` | F |
| BM-2 | Jun 15 | 2025-06-01 | Birthday | C5 |
| BM-3 | Jun 15 | 2025-06-15 | Birthday | C5 |
| BM-4 | Jun 15 | 2025-06-16 | `NoDecision` | F |
| BM-5 | Jun 15 | 2025-12-10 | `NoDecision` | F |
| BM-6 | Jun 15 | 2025-12-11 | Christmas | C4 |
| BM-7 | Jun 15 | 2025-12-24 | Christmas | C4 |
| BM-8 | Jun 15 | 2025-12-25 | `NoDecision` | F |
| BM-9 | Dec 3 | 2025-11-18 | `NoDecision` | F |
| BM-10 | Dec 3 | 2025-11-19 | Birthday | C5 |
| BM-11 | Dec 3 | 2025-12-03 | Birthday | C5 |
| BM-12 | Dec 3 | 2025-12-04 | review `december_birthday_pre_christmas` | C1 |
| BM-13 | Dec 1 | 2025-12-01 | Birthday | C5 |
| BM-14 | Dec 24 | 2025-12-24 | review `december_birthday_pre_christmas` | C1 |
| BM-15 | Dec 24 | 2025-12-25 | `NoDecision` | F |
| BM-16 | Dec 25 | 2025-12-24 | review `december_birthday_pre_christmas` | C1 |
| BM-17 | Dec 25 | 2025-12-25 | Birthday | C2 |
| BM-18 | Dec 25 | 2025-12-26 | `NoDecision` | F |
| BM-19 | Dec 31 | 2025-12-03 | `NoDecision` | F |
| BM-20 | Dec 31 | 2025-12-17 | review `december_birthday_pre_christmas` | C1 |
| BM-21 | Dec 31 | 2025-12-25 | Birthday | C2 |
| BM-22 | Dec 31 | 2025-12-31 | Birthday | C2 |
| BM-23 | Jan 1 | 2025-12-17 | Christmas | C4 |
| BM-24 | Jan 1 | 2025-12-18 | review `birthday_christmas_overlap` | C3 |
| BM-25 | Jan 1 | 2025-12-25 | Birthday | C5 |
| BM-26 | Jan 1 | 2026-01-01 | Birthday | C5 |
| BM-27 | Jan 1 | 2026-01-02 | `NoDecision` | F |
| BM-28 | Jan 7 | 2025-12-23 | Christmas | C4 |
| BM-29 | Jan 7 | 2025-12-24 | review `birthday_christmas_overlap` | C3 |
| BM-30 | Jan 8 | 2025-12-24 | Christmas | C4 |
| BM-31 | Jan 8 | 2025-12-25 | Birthday | C5 |
| BM-32 | Jan 14 | 2025-12-30 | `NoDecision` | F |
| BM-33 | Jan 14 | 2025-12-31 | Birthday | C5 |
| BM-34 | Feb 29 | 2025-02-13 | `NoDecision` | F |
| BM-35 | Feb 29 | 2025-02-14 | Birthday | C5 |
| BM-36 | Feb 29 | 2025-02-28 | Birthday | C5 |
| BM-37 | Feb 29 | 2025-03-01 | `NoDecision` | F |
| BM-38 | Feb 29 | 2028-02-14 | `NoDecision` | F |
| BM-39 | Feb 29 | 2028-02-15 | Birthday | C5 |
| BM-40 | Feb 29 | 2028-02-29 | Birthday | C5 |
| BM-41 | Jun 15; target `child-9` | 2025-07-01 | review `unknown_child_label` | U1 |
| BM-42 | none targeted; no event hosting | 2025-12-15 | `NoDecision` | T0 |
| BM-43 | Jun 15; event hosting; child-2 Aug 20 | 2025-08-10 | Birthday | F then H3 |
| BM-44 | Jun 15; event hosting | 2025-12-11 | Christmas | C4 (child rule wins) |
| BM-45 | Jun 15; event hosting | 2025-12-04 | review `event_hosting_pre_christmas` | F then H1 |
| BM-46 | none targeted; event hosting; child-2 Dec 28 | 2025-12-26 | Birthday | H2 |
| BM-47 | none targeted; event hosting; celebration Sep 10 | 2025-08-27 | Birthday | H3 |
| BM-48 | none targeted; event hosting; celebration Sep 10 | 2025-08-26 | `NoDecision` | H4 |
| BM-49 | none targeted; event hosting; celebration Feb 29 | 2025-02-28 | Birthday | H3 |
| BM-50 | none targeted; event hosting; no dates in range | 2025-12-03 | `NoDecision` | H4 |

Age boundaries: birth 2016-03-14 gives age 8 on 2025-03-13 and 9 on 2025-03-14; birth 2016-02-29 gives 8 on 2025-02-27, 9 on 2025-02-28, 11 on 2028-02-28, and 12 on 2028-02-29.

## Sidecar Methods (E12)

All six are synchronous (not in `LONG_RUNNING`), busy-gated (-32007 while a task runs), and use only existing error codes. `protocol_version` stays `1.0`; the handshake `methods` list grows through `sorted(self._handlers)`.

| Method | Params | Result | Errors |
|---|---|---|---|
| `categories.definition.status` | `empty_params` | `{active: definition_version_active, working_copy_path: string, last_validation: validation_result}` | -32003 on `DefinitionIOError`; -32002 `invalid_state` with `data.required` `storage` while storage is not ready |
| `categories.definition.reload` | `empty_params` | `{accepted: bool, active: definition_version_active, validation: validation_result}`; invalid content is a normal result with `accepted: false` | -32003; -32002 `invalid_state` with `data.required` `storage` while storage is not ready |
| `categories.definition.validation` | `empty_params` | `validation_result` of the last load attempt | -32003; -32002 `invalid_state` with `data.required` `storage` while storage is not ready |
| `categories.versions.list` | `empty_params` | `{versions: [definition_version]}` newest first; no XML text | -32003; -32002 `invalid_state` with `data.required` `storage` while storage is not ready |
| `categories.profile.get` | `empty_params` | `{profile: family_profile, validation: validation_result}` | -32003; independent of the storage state |
| `categories.profile.set` | `{profile: family_profile}` | `{profile: family_profile}` as stored | -32602 with `data.param` naming the first failing path; -32003; independent of the storage state |

Shared definitions added to `common.schema.json`:

- `validation_issue`: `{code: string, element_path: string, reason: string}`.
- `validation_result`: `{valid: boolean, issues: [validation_issue]}`.
- `definition_version`: `{content_hash: string (64 lowercase hex), recorded_at: string (date-time), category_count: integer, group_count: integer, source: "working_copy"|"shipped_default"}`.
- `definition_version_active`: `definition_version` with `source` also allowing `history`.
- `family_profile`: `{schema_version: 1, children: [{label, gender: "female"|"male"|"unspecified", birth_date: "YYYY-MM-DD"}], celebration_dates: [{month, day}]}`.

`working_copy_path` is `Path.as_posix()`. Examples use `C:/Users/user/AppData/Roaming/quicken_helper/categories-definition.xml`, labels `child-1` and `child-2`, and invented dates.

Wiring (D-S1): `SidecarServices` gains `open_category_services: Callable[[], CategoryServices]` with production default `binding.open_category_services`. `SidecarState.categories: CategoryServices | None` starts `None`; the first `categories.*` call constructs and caches it. Nothing is constructed at sidecar start or by the handshake. `CategoryServices` builds the profile store without storage and the configuration on first use, resolving the engine per version-store operation; a configuration build that fails caches nothing and is retried on the next call.

Files per method: `contracts/sidecar-protocol/v1/methods/<method>.schema.json` (`$defs` `params`, `result`, `request`, `response`), `examples/<method>.request.json`, `examples/<method>.response.json`. TypeScript: `desktop/shared/protocol/v1-methods.ts` gains param and result types, `MethodMap` entries, and `methodNameRecord` entries.

Existing tests whose literal counts or fixtures change (counts assume no other child's methods merge first; the epic orchestrator re-derives them at merge):

| Test | Disposition |
|---|---|
| `tests/sidecar/sidecar_harness.py` `D3_METHODS` | Add the six names in sorted position; docstring count 16 becomes 22. |
| `tests/sidecar/test_sidecar_dispatcher.py::test_handshake_lists_sorted_d3_methods` | Logic unchanged; docstring count updated. Lazy construction means no category fake is needed for the handshake. |
| `tests/sidecar/test_sidecar_contract.py::test_contract_completeness` | `== 21` becomes `== 27`. |
| `tests/sidecar/test_sidecar_contract.py::drive_all_methods` and `test_dispatcher_messages_validate` | Send the six methods against an injected in-memory `CategoryServices`; docstring counts updated. |
| `tests/sidecar/test_sidecar_contract.py::test_every_example_validates` | Unchanged; new examples picked up automatically. |
| `tests/desktop/shared/protocol/v1-methods.test.ts` "METHOD_NAMES lists the sixteen v1 methods" | `expectedCount` 16 becomes 22; test name updated. |
| `tests/desktop/shared/ipc/channels.test.ts` "isAllowedMethod accepts every allowlisted method" | `toHaveLength(13)` becomes 19. |
| `tests/desktop/contracts/protocol-v1.contract.test.ts` `methodFixtures` | Add six typed fixtures. |
| `tests/desktop/main/*`, `tests/desktop/support/lifecycle-harness.ts` | Unchanged. |
| `tests/desktop/renderer/app.test.tsx`, `app.status-banner.test.tsx` | Unchanged expectations: the settings host does not subscribe to sidecar status and renders nothing outside the shell; any changed expectation gets a disposition record. |

Category fakes for sidecar tests live in a new `tests/sidecar/categories_fakes.py`; `sidecar_harness.py` stays under 500 lines.

## Renderer Settings Panel (E14)

Folder `desktop/renderer/settings/`:

| File | Role |
|---|---|
| `settingsApi.ts` | Type-only port with six typed calls. |
| `settingsApiAdapter.ts` | Adapter over `QuickenHelperApi.invoke`; a rejected invocation maps to -32603. |
| `settingsState.ts` | Pure reducer: loading, loaded, reload result, error, busy. |
| `familyProfileForm.ts` | Pure form model: rows, client checks (label pattern, `YYYY-MM-DD`, month 1-12, day valid), conversion to `categories.profile.set` params. |
| `DefinitionStatusPanel.tsx` | Active source, content hash, category and group counts, working copy path, validation issues (code, path, reason), version list. |
| `FamilyProfileEditor.tsx` | Child rows (label, gender select, birth date), celebration date rows, add and remove, Save. |
| `SettingsView.tsx` | Composes both panels and the Reload action. |
| `SettingsViewHost.tsx` | Renders `null` outside the desktop shell; otherwise builds the adapter and renders `SettingsView`. |

Behavior:

- On mount: calls `categories.definition.status`, `categories.versions.list`, and `categories.profile.get`, and renders the results.
- Reload: calls `categories.definition.reload`; on `accepted: false` shows a rejection message, the issues, and the unchanged active version; then refreshes the version list.
- Save: disabled while client checks fail; on success shows the stored profile; on -32602 shows the failing path; on -32003 shows an I/O error message.
- Any -32007 shows the busy message; no automatic retry.
- On -32002 with `data.required` `storage` from the status or versions call, the view shows the storage message and still renders the family profile editor.
- Does not subscribe to sidecar status events.
- `app.tsx` mounts `<SettingsViewHost />` after the Merge view.
- Imports only renderer and `shared` modules; no preload or main change.
- `jest.config.cjs` gains `settingsProductionFiles` listing every executable settings file (not the type-only `settingsApi.ts`).

## Packaging

- `package.json` script `package:sidecar` gains `--collect-data quicken_helper.categories`.
- Verification (D-S2): a unit-level contract test reads `package.json` and asserts that the `package:sidecar` script contains `--collect-data quicken_helper.categories`. `.github/workflows/ci.yml` and `CLAUDE.md` are not changed.
- The `Desktop packaging smoke` job sends only handshake and shutdown; lazy construction (D-S1) means it writes nothing to the runner's data directory.

## Privacy

- The shipped XML holds category content only; the package copy is a byte copy.
- The family profile and working copy exist only under the user data directory; no repository path receives them, and no test reads the real data directory.
- Profiles in tests, schemas, examples, and evidence use labels `child-1`, `child-2`, … and invented dates; hypothesis generates the rest.
- No absolute host path appears; paths use `C:/Users/user/...` or relative fakes such as `Path("data")`; evidence uses the token `SCRATCH`.
- No committed `.sqlite` or `.db` file; SQLite is in memory only.
- `.dev/` `Author` lines stay `repository owner`.
- The privacy scanner (`Privacy scan`) stays green.

## Testing Strategy

- Pure modules: in-memory `bytes` and `str` inputs.
- Validator: one positive and one negative test per code; parser tests for BOM, CRLF, stylesheet instruction, DOCTYPE, ENTITY, oversize, invalid UTF-8, and malformed XML with position.
- References: parametrized matrix of exact name, longest match followed by prose (`Medical & Fitness: Fitness per policy`), nested parentheses (`Entertainment: Media Purchases (One-Off))`), ancestor, qualifier-stripped name, and the `Other:` non-reference.
- Working copy: in-memory `TextFileStore`, fake `CategoryVersionStore`, fixed clock; rows W1-W6.
- Repository: in-memory SQLite (`sqlite+pysqlite://`, `StaticPool`) through `upgrade`; Postgres variant `@pytest.mark.integration` (CI only).
- Date rules: parametrized boundary matrix BM-1 to BM-50 and hypothesis properties, each with `@settings(derandomize=True, database=None, deadline=None)`:

| ID | Property |
|---|---|
| P1 | Determinism: equal inputs give equal outputs. |
| P2 | Totality: every valid input returns a `CategoryDecision`, `ReviewFlag`, or `NoDecision` and never raises. |
| P3 | `target_child is None` and not `event_hosting` gives `NoDecision`. |
| P4 | Every `CategoryDecision` names `BIRTHDAY_CATEGORY` or `CHRISTMAS_CATEGORY`. |
| P5 | `CHRISTMAS_CATEGORY` only when P is Dec 11 through Dec 24. |
| P6 | Shifting P and every birth date by 4·k years, with all dates in 1901-2095, does not change the outcome. |
| P7 | Permuting children and celebration dates does not change the outcome. |
| P8 | Adding a non-targeted child never changes an outcome produced by a C row for the targeted child. |
| P9 | A targeted child with a December birthday and P in Dec 4 through Dec 24 always gives a `ReviewFlag`. |

- Profile: one positive and one negative test per profile code; age boundaries; projection omission and key set; JSON round trip through the in-memory store.
- Sidecar: handler tests through `make_handler_context` with injected `CategoryServices`; contract tests in pytest and Jest as listed above.
- Jest: adapter, reducer, form model, components, host, and `app.tsx` mount, under `tests/desktop/renderer/settings/` with the `@jest-environment jsdom` docblock, React Testing Library, and a fake port; Jest fake timers only.
- No temporary files, real waits, network, `.hypothesis` database, or on-disk SQLite in any test. Reading committed files (package data, `package.json`, the epic input XML) is permitted.

## Coverage and File Size

- Every new or modified production file (Python and TypeScript, including `dispatcher.py`, `context.py`, `v1-methods.ts`, and `app.tsx`) reaches at least 85% line and 75% branch coverage; changed lines lose no coverage. Phase 0 records per-file figures for the modified files.
- No production file is excluded from coverage measurement.
- Every new file stays under 500 lines; `payloads.py` does not grow; no file reaches 801 lines; no `config/file-size-baseline.json` entry is added.

## Recorded Decisions

Each decision is binding for this child.

| ID | Decision | Rationale | Consistent with |
|---|---|---|---|
| D-V1 | Unknown attributes are ignored; unknown elements are rejected. | Forward compatibility for added metadata without accepting structural drift. | E4 |
| D-V2 | Group prefix comparison uses `normalize(s) = s.replace("&", "And")` with all whitespace removed, compared case-sensitively. | Shipped group names are identifiers (`MedicalAndFitness`); all 18 shipped groups pass under this rule and 6 fail under a literal rule. | E4 |
| D-V3 | References are resolved by anchored longest match against names, hierarchy ancestors, and qualifier-stripped names; short forms without a group prefix are not validated. | All shipped references resolve; exact matching would reject the shipped default. | E4 ("rule cross-references resolve") |
| D-E1 | "Three weeks before Christmas" is Dec 4 through Dec 24. | Ending on Dec 25 would contradict the Dec 25 birthday rule of E5. | E5 |
| D-E2 | "Within 14 days before through the birthday" is birthday−14 through birthday inclusive; the same window applies to event hosting and celebration dates. | Matches the Christmas window starting Dec 11. | E5 |
| D-E3 | A targeted child whose birthday window overlaps the Christmas window (birthdays Jan 1 through Jan 7) is flagged for review. | E5 does not cover the case; uncertain results are flagged (owner rule). | E5, Owner Rules |
| D-E4 | Feb 29 is observed on Feb 28 in non-leap years for windows and age. | Defines a total function for every year. | E4, E5 |
| D-E5 | An unknown target label is flagged for review. | Avoids silent fall-through on a categorizer error. | E5, Owner Rules |
| D-E6 | When no child row matches and `event_hosting` is set, the event-hosting rows apply. | "Child-targeted wins" applies only when a child row matched. | E5 |
| D-E7 | `target_child` is a single optional label; multi-target input is out of scope. | E5 states a single targeted child or none. | E5 |
| D-E8 | Celebration dates are recurring month-days and apply only to event hosting (H3); the party-gift guidance is a child-5 prompt rule. | E5 names celebration dates only in the event-hosting rule. | E5, E8 |
| D-P1 | The family profile is a separate file `family-profile.json` in the data directory. | Isolates personal data; separate validation and deletion. | E3, E4 |
| D-P2 | A child whose birth date is after the purchase date is omitted from the LLM projection. | Age is undefined before birth. | E4, Owner Rules |
| D-P3 | `Gender` values are `female`, `male`, `unspecified`. | Covers the E4 field with a non-identifying neutral value. | E4, Owner Rules |
| D-X1 | Standard-library ElementTree with DTD rejection, strict UTF-8, and a 1 MiB cap; no `defusedxml`. | DTD rejection removes entity attacks; no new dependency. | E13 |
| D-H1 | Content hash is SHA-256 of canonical JSON of the stripped model. | Independent of line endings, BOM, and formatting; whitespace edits do not invalidate the child-5 cache. | E4, E8 |
| D-S1 | Category services are constructed lazily on the first `categories.*` call. | The packaging smoke and handshake write nothing to the data directory. | E12 |
| D-S2 | `ci.yml` is not changed; `--collect-data` is verified by a unit-level contract test of `package.json`. | Avoids changing CI shape and `CLAUDE.md` in this child; the runtime test of the packaged sidecar is out of scope. | E12 |
| D-S3 | All six methods are synchronous. | Inputs are small; no `finished` schema is needed. | E12 |
| D-B1 | `quicken_helper/categories/binding.py` is the only module importing child-1 packages. | A difference in child 1's merged spec changes one module. | E2, E3 |

## Acceptance Criteria

Definition loading and validation

- [x] AC-1: Loading the shipped package data through `importlib.resources` reports 82 categories, 18 groups, zero issues, and both `BIRTHDAY_CATEGORY` and `CHRISTMAS_CATEGORY` present.
- [x] AC-2: The package data file and the epic input `.dev/epics/all-in-one-helper/inputs/categories-definition.xml` produce equal content hashes.
- [x] AC-3: For each pre-parse code (`too_large`, `encoding_invalid`, `dtd_forbidden`, `xml_malformed`), a positive test yields no issue with that code and a negative test yields exactly one issue with that code, `element_path` `/`, and the reason content stated in Behavior §1 (`xml_malformed` includes line and column).
- [x] AC-4: Input of exactly 1,048,576 bytes passes the size check and input of 1,048,577 bytes yields `too_large`.
- [x] AC-5: A leading UTF-8 BOM, CRLF line endings, and the `xml-stylesheet` processing instruction each load without issues; an `<!ENTITY` declaration and a `<!DOCTYPE` declaration each yield `dtd_forbidden`.
- [x] AC-6: For each structural code (`root_invalid`, `unexpected_element`, `unexpected_text`, `missing_attribute`, `empty_attribute`, `empty_group`, `duplicate_group_name`, `duplicate_category_name`), a positive test and a negative test exist; the negative test asserts the code, the full `element_path` with position and name, and the reason.
- [x] AC-7: An unknown attribute on `Group` or `Category` is ignored and an unknown child element yields `unexpected_element` (D-V1).
- [x] AC-8: `group_prefix_mismatch` has a positive test with group `MedicalAndFitness` and category `Medical & Fitness: Dentist`, and a negative test with a category whose normalized first segment differs from its group (D-V2).
- [x] AC-9: `unresolved_reference` has positive tests for an exact name, a longest match followed by prose, a reference with nested parentheses, a hierarchy ancestor, and a qualifier-stripped name, a test showing `Other: ` text is not a reference, and a negative test whose reason quotes the fragment truncated at the first `)`, `.`, `;`, or `,` and at 80 characters (D-V3).
- [x] AC-10: `missing_date_rule_target` has a positive test and a negative test for each of `Celebrations: Birthday` and `Celebrations: Christmas`.
- [x] AC-11: `load_definition` collects every structural and semantic issue in one result, returns `definition` `None` whenever any issue exists, and never raises for content errors.
- [x] AC-12: `serialize_definition` round-trips: loading the serialized shipped definition yields an equal `CategoryDefinition` and an equal content hash.
- [x] AC-13: A test scanning the production sources of this child (`quicken_helper/categories/`, `quicken_helper/sidecar/handlers_categories.py`, `quicken_helper/sidecar/payloads_categories.py`, and `desktop/renderer/settings/`) finds no shipped category name literal other than `Celebrations: Birthday` and `Celebrations: Christmas`, and finds each of them only in `quicken_helper/categories/model.py`; the `data/` XML and tests are outside the scan.

Content hash and version history

- [x] AC-14: `compute_content_hash` returns 64 lowercase hex characters and is equal for LF, CRLF, and BOM variants, for changed indentation and attribute order, and for added comments or processing instructions.
- [x] AC-15: `compute_content_hash` differs when one rule text changes, when one category name changes, and when two categories are reordered.
- [x] AC-16: `upgrade(connection)` creates `categories_definition_versions` with the stated columns on in-memory SQLite, and a second call succeeds without change; `CATEGORY_MIGRATIONS` holds the single identifier `categories_0001_definition_versions`.
- [x] AC-17: `CategoryVersionRepository.record` returns true on the first insert of a content hash and false on a repeat, leaving one row per hash; `list_versions` returns newest first and `latest` returns the newest record or `None`.
- [x] AC-18: A repository round trip returns every `VersionRecord` field unchanged; an equivalent Postgres test exists and is marked `@pytest.mark.integration`.

Working copy state machine

- [x] AC-19: First run (W1): with no working copy, construction writes the shipped default bytes to `<data_dir>/categories-definition.xml` and activates it with source `working_copy`.
- [x] AC-20: Valid reload (W2): an edited valid working copy becomes active, `accepted` is true, and its version is recorded once; reloading the same content again records nothing new.
- [x] AC-21: Invalid reload (W3): an invalid edit returns `accepted` false with its issues, the previously active definition and content hash stay active, and the working copy bytes are not rewritten.
- [x] AC-22: History fallback (W4): a fresh configuration whose working copy is invalid and whose history holds a version activates that version with source `history` and reports the issues.
- [x] AC-23: Shipped-default fallback (W5): a fresh configuration whose working copy is invalid and whose history is empty activates the shipped default with source `shipped_default` and records it.
- [x] AC-24: I/O failure (W6): an `OSError` from the file store raises `DefinitionIOError` and leaves the active definition unchanged.

Family profile

- [x] AC-25: The profile file path is `<data_dir>/family-profile.json`; `FamilyProfileStore` reads and writes only through the injected `TextFileStore`, and a JSON round trip through the in-memory store returns an equal profile.
- [x] AC-26: An absent profile file loads as the empty profile with a valid result; an invalid file loads as the empty profile with its issues.
- [x] AC-27: Each profile code (`profile_malformed`, `schema_version_unsupported`, `too_many_children`, `label_invalid`, `label_duplicate`, `gender_invalid`, `birth_date_invalid`, `birth_date_in_future`, `too_many_celebration_dates`, `month_day_invalid`, `celebration_duplicate`) has a positive and a negative test asserting the code and its JSON path; limits are tested at 20 and 21 children and at 50 and 51 celebration dates.
- [x] AC-28: `label_invalid` accepts `child-1` and `child-999` and rejects `child-0`, `child-1000`, `Child-1`, and a non-label string; `month_day_invalid` accepts Feb 29 and rejects Feb 30 and month 13.
- [x] AC-29: `age_at` returns the age boundaries stated in Behavior §6 (birth 2016-03-14 and birth 2016-02-29 cases).
- [x] AC-30: `project_for_llm` returns children sorted by label, omits a child whose birth date is after the purchase date, and each `as_json()` has the key set exactly `{label, age, gender}` with no birth date or celebration date anywhere in the output.

Date-rule engine

- [x] AC-31: `evaluate_date_rules` returns the expected output for every row BM-1 to BM-50 of the boundary matrix, in one parametrized test with a case ID per row.
- [x] AC-32: Each decision-table row (T0, U1, C1, C2, C3, C4, C5, F, H1, H2, H3, H4) is the matched row of at least one boundary-matrix case.
- [x] AC-33: Hypothesis properties P1 to P9 pass, each decorated with `@settings(derandomize=True, database=None, deadline=None)`.
- [x] AC-34: `date_rules.py` performs no I/O and reads no clock; its only category names are the imported `BIRTHDAY_CATEGORY` and `CHRISTMAS_CATEGORY` constants.

Sidecar methods

- [x] AC-35: The handshake `methods` list contains `categories.definition.status`, `categories.definition.reload`, `categories.definition.validation`, `categories.versions.list`, `categories.profile.get`, and `categories.profile.set`; `protocol_version` remains `1.0`; no existing method's schema, params, or result changes.
- [x] AC-36: Each new method has a schema file, a request example, and a response example that validate in `tests/sidecar/test_sidecar_contract.py` and `tests/desktop/contracts/protocol-v1.contract.test.ts`; `common.schema.json` gains `validation_issue`, `validation_result`, `definition_version`, `definition_version_active`, and `family_profile`.
- [x] AC-37: Every count-bearing test in the Sidecar Methods dispositions table is updated as listed, and the Python method list, the TypeScript `methodNameRecord`, and the method schema directory hold the same names.
- [x] AC-38: Handler tests show `categories.definition.reload` returns `accepted: false` with issues for invalid content without an RPC error, `categories.profile.set` returns -32602 with `data` naming the first failing path for an invalid profile, a `DefinitionIOError` maps to -32003, and every `categories.*` call returns -32007 while a task runs.
- [x] AC-39: A handshake and shutdown sequence constructs no `CategoryServices` (the injected factory is not called); the first `categories.*` call calls it once and later calls reuse the cached instance.
- [x] AC-40: `quicken_helper/categories/binding.py` is the only module under `quicken_helper/categories/` and `quicken_helper/sidecar/` that imports `quicken_helper.settings` or `quicken_helper.storage`, and `open_category_services` is covered by a test that injects fakes for the child-1 providers.

Renderer settings panel

- [x] AC-41: `SettingsViewHost` renders nothing outside the desktop shell; inside it, the view calls `categories.definition.status`, `categories.versions.list`, and `categories.profile.get` once on mount and shows the active source, content hash, category and group counts, working copy path, validation issues, and version list.
- [x] AC-42: Reload shows a rejection message, the issues, and the unchanged active version when `accepted` is false, and refreshes the version list after every reload.
- [x] AC-43: The family profile editor adds and removes child rows and celebration-date rows, disables Save while the label pattern or date format check fails, sends `categories.profile.set` with the converted params on Save, and shows the failing path on -32602 and an I/O message on -32003.
- [x] AC-44: A -32007 response on any settings call shows the busy message and triggers no retry; the settings view registers no sidecar status listener, and the existing `app.test.tsx` and `app.status-banner.test.tsx` expectations pass unchanged.
- [x] AC-45: `npm run lint:arch` passes with `desktop/renderer/settings/` importing only renderer and `shared` modules, and `jest.config.cjs` lists every executable settings file in `settingsProductionFiles`.

Packaging, privacy, coverage

- [x] AC-46: A unit-level contract test asserts that the `package:sidecar` script in `package.json` contains `--collect-data quicken_helper.categories`; `.github/workflows/ci.yml` and `CLAUDE.md` are unchanged by this child.
- [x] AC-47: No test creates a temporary file, writes a `.hypothesis` database, uses on-disk SQLite, reads the real user data directory, or uses a real wait; every profile fixture uses `child-N` labels and invented dates.
- [ ] AC-48: The privacy scanner (`Privacy scan`) passes (pending integration CI: `Privacy scan` on the integration pull request into main), and no schema, example, test, or evidence file contains an absolute host path other than the `C:/Users/user/...` placeholder.
- [x] AC-49: Every new or modified production file in Python and TypeScript reports at least 85% line and 75% branch coverage, changed lines lose no coverage, and no production file is excluded from measurement.
- [x] AC-50: Every new file is under 500 lines, `quicken_helper/sidecar/payloads.py` does not grow, and no `config/file-size-baseline.json` entry is added.
- [ ] AC-51: The Python toolchain (Black, Ruff, Pyright strict with 0 errors, pytest) and the TypeScript toolchain (format, lint, typecheck, lint:arch, Jest with coverage, build:renderer) pass, and `CI Required Gate` succeeds (pending integration CI: `CI Required Gate` on the integration pull request into main).
