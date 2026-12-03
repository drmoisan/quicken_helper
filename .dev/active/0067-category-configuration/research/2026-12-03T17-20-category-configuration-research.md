# category-configuration — Research

- Issue: #67 (epic #62, child 2, integration branch `epic/all-in-one-helper-integration`)
- Mode: preparation; no code was written.
- Filename stamp: the orchestrator renamed the file to the clock-read UTC stamp `2026-12-03T17-20`.
- Orchestrator confirmation: `git ls-files --eol` reports the input XML as `i/lf w/crlf` (LF in the index, CRLF in a Windows working tree), and its first bytes are `<?x` (no UTF-8 BOM).
- Scratch locations are written as `SCRATCH`. No real names, birth dates, host user names, or absolute host paths appear in this file.

## Summary of Findings

1. The shipped definition has 18 groups and 82 categories. Two rules of the draft issue do **not** hold literally for the shipped file, so the plan must adopt the recorded decisions D-V2 and D-V3 (below):
   - Group `name` values are identifiers without spaces or `&` (`MedicalAndFitness`, `JobHunt`, `PersonalCare`, `OtherUnclassified`, `TaxEqualization`, `TithesAndOfferings`). They do not appear verbatim as category-name prefixes (`Medical & Fitness: Dentist`, `Job Hunt`). A normalized comparison is needed.
   - Of 36 colon-form cross-references in `rule` text, 34 resolve by exact name. Two do not: `Home: Home Services` (line 37; the category is `Home: Home Services (Recurring)`) and `Shopping: Electronics` (line 118; this is an ancestor of two categories). An exact-match validator rejects the shipped default, which conflicts with the AC "The loader accepts the shipped default".
2. `defusedxml` is not a dependency. The recommended approach uses the standard-library `xml.etree.ElementTree`, the pre-authorized `# noqa: S314` pattern, strict UTF-8 decoding, rejection of any DTD, and a size cap. No new runtime dependency is needed.
3. The PyInstaller build is configured inline in `package.json` script `package:sidecar`, and the spec is generated under `artifacts/`. The script needs `--collect-data quicken_helper.categories`.
4. Adding six methods changes literal counts in five existing test locations (two Python, three TypeScript) and two docstrings in `dispatcher.py`. Child 3 adds methods in the same wave, so these counts conflict at merge time.
5. The settings panel follows the `ConvertViewHost` pattern: a host component in `app.tsx` and a narrow port over `window.quickenHelper.invoke`. No router exists. React Testing Library is already a dev dependency.

## Automation Feasibility

Every step is automatable, and no step needs a human:

- Parsing, validation, hashing, version history, the profile store, and the date-rule engine are pure Python or seam-injected I/O, tested with pytest and hypothesis.
- Contract schemas, examples, and contract tests on both sides run under the existing pytest and Jest gates.
- The renderer panel is tested with React Testing Library under jsdom.
- The PyInstaller change is verified by the existing `Desktop packaging smoke` CI job; an optional presence check for the data file can be added there.
- Owner confirmation is requested for the recorded decisions D-E1 to D-E8 and D-V2/D-V3. These are confirmations of defaults the plan can implement now. They do not block execution, because each default is consistent with E4 and E5 and can be changed in one place.

## Current State Analysis

### Category definition input (`.dev/epics/all-in-one-helper/inputs/categories-definition.xml`)

Structure, verified by reading the whole file (122 lines):

- Line 1: `<?xml version="1.0" encoding="UTF-8"?>`.
- Line 2: processing instruction `<?xml-stylesheet type="text/xsl" href="Categories.xsl"?>`. `Categories.xsl` does not exist in the repository.
- Root element `MECECategories`, with no attributes.
- Child elements `Group`, each with one attribute `name`. There is no other group attribute and no group text.
- Grandchild elements `Category`, each self-closing with exactly three attributes: `name`, `description`, `rule`. Categories have no child elements. The issue's wording ("`Category` elements with `name`, `description`, `rule`") is correct only if read as attributes.
- No `<!DOCTYPE`, no `<!ENTITY`, and no character or entity reference other than `&amp;`. A search for `&(lt|gt|quot|apos|#…);|<!` found 0 matches, and `&amp;` appears on 29 lines.
- Non-ASCII characters: U+2019 on lines 12 and 38, and U+2192 on line 107. The file must be decoded as UTF-8.
- Whitespace: many lines carry trailing tabs or spaces. ElementTree attribute-value normalization does not alter the parsed attribute values, because the whitespace is outside the attributes.
- BOM and line endings: **not verified.** ripgrep strips a UTF-8 BOM before matching, and the Read tool does not show line terminators. `.gitattributes` has no rule for `*.xml` (its rules cover `desktop/**`, `tests/desktop/**`, TS/JS/JSON files only), so checkout line endings depend on `core.autocrlf`. The orchestrator should confirm with `git ls-files --eol .dev/epics/all-in-one-helper/inputs/categories-definition.xml` and a first-bytes check.

Counts (see `## Numeric Derivation Evidence`): 18 groups; 82 categories. Per group: Celebrations 4, Education 4, Entertainment 3, Financial 5, Food 5, Home 11, JobHunt 1, Kids 3, MedicalAndFitness 6, OtherUnclassified 1, PersonalCare 4, Shopping 7, Tax 6, TaxEqualization 4, TithesAndOfferings 1, Transportation 8, Travel 4, Utilities 5.

Category names:

- The separator is `": "` (colon and one space). 79 names contain it.
- Three single-category groups have names without a separator: `Job Hunt`, `Other Unclassified`, `Tithes & Offerings`.
- Six names have two separators (a hierarchy): `Home: Mortgage: Interest|Mortgage Fees|PMI|Property Tax` and `Shopping: Electronics: Devices & Accessories|Warranties/Protection`.
- Names contain `&`, `/`, `,`, `(`, `)`, and `-`, for example `Entertainment: Media Purchases (One-Off)` and `Transportation: Registration, Fees, Taxes`.
- `Celebrations: Birthday` (line 5) and `Celebrations: Christmas` (line 6) exist.

Group prefix relation: the first name segment (the text before the first `": "`, or the whole name) equals the group `name` only after normalization. Normalization replaces `&` with `And` and removes all whitespace. Under that rule all 82 categories match their group, which was checked for all 18 groups. Under a literal rule 6 groups (16 categories) fail: MedicalAndFitness, JobHunt, OtherUnclassified, PersonalCare, TaxEqualization, TithesAndOfferings.

Cross-references in `description` and `rule`:

- No `description` contains a colon-form reference. All 36 colon-form references are in `rule` attributes of 26 categories.
- Line 65 (`Other Unclassified`) begins `Other: For transactions…`. This is not a reference: `Other` is not the first segment of any category name.
- Exact-name resolution (34 of 36): every reference except two equals a category name. One case resolves only by longest-name matching: line 12, `(Kids: Extracurriculars or Medical &amp; Fitness: Fitness per policy)`, where the reference `Medical & Fitness: Fitness` is followed by the prose ` per policy`.
- Not resolving by exact name (2): `Home: Home Services` (line 37) and `Shopping: Electronics` (line 118).
- Nested parentheses occur inside a reference: `(see Entertainment: Media Purchases (One-Off))` on lines 19 and 78.
- Short-form references without a group prefix also exist and are out of validation scope (decision D-V3): `Christmas, Birthday` (line 7), `(see Celebrations)` (lines 18, 19), `Groceries/Restaurants` (line 29), `Digital Infrastructure` (lines 75, 119), `(see Warranties/Protection)` (line 76), `(see Devices &amp; Accessories)` (line 77), `(Internet/Phone)` (line 120).

Personal data: the file contains category names, descriptions, and rules only. It has no names, dates, amounts, payees, account numbers, addresses, or paths. The privacy rules PRV001 to PRV010 (`scripts/privacy/rules.py`) do not apply to its content. PRV009 flags `.qif .qfx .ofx .qdx .qbo .csv .xls .xlsx .xlsm`, not `.xml`, and PRV008 flags `.sqlite`, `.db`, `.log`, and `.env`. PRV011 applies owner patterns that are supplied outside the repository and could not be evaluated here. The orchestrator confirms with a scanner run.

### Sidecar (`quicken_helper/sidecar/`)

- `dispatcher.py` (276 lines) builds `_handlers` from the four control methods plus `SESSION_HANDLERS` and `MATCH_HANDLERS`. `system.handshake` returns `methods = sorted(self._handlers)`, so the handshake list grows automatically when a handler map is merged in. Every non-control method is busy-gated (-32007) while a task runs. The module docstring (line 10) and the `_handlers` attribute docstring (line 96) say "16 D3 names/methods".
- `context.py` (283 lines): `SidecarServices` is a frozen dataclass of injected callables with production defaults. `SidecarState` holds session objects. `HandlerContext(state, services, tasks)`. The `Handler` type is `Callable[[HandlerContext, JsonObject], JsonObject | DeferredStart]`.
- `payloads.py` is 489 lines, within 11 of the 500-line guidance tier. New readers and serializers belong in a new module.
- `handlers_match.py` (275) and `handlers_session.py` (288) each export one `*_HANDLERS` dict. Their errors use `invalid_param(param, reason)`, which returns -32602 with `data` naming the param.
- `__main__.py` builds `SidecarServices()` with defaults. Nothing is constructed at import time.
- Method naming convention: `<area>.<verb>` (`convert.run`, `session.load_qif`, `session.save`) or `<area>.<object>.<verb>` (`match.categories.list`, `match.transactions.pair`), in lower case with `_` inside a verb.
- `match.categories.*` already exists and is unrelated: it pairs Excel and QIF category names in the merge flow. New method names must not reuse the `match.categories` prefix.

### Contracts (`contracts/sidecar-protocol/v1/`)

- There is one schema per method under `methods/<method>.schema.json` with `$defs` `params`, `result`, `request`, `response`, plus `finished_result` and `finished` for long-running methods. `$id` is `https://quicken-helper.invalid/contracts/sidecar-protocol/v1/methods/<method>.schema.json`.
- Examples are named `examples/<method>.request.json` and `examples/<method>.response.json`. Example names route to schemas by `example_schema_uri` in `tests/sidecar/test_sidecar_contract.py` and `exampleSchemaRef` in `tests/desktop/contracts/protocol-v1.contract.test.ts`.
- The handshake result schema pins `protocol_version` to `const "1.0"`. `methods` is an array of unique strings and is not enumerated, so the schema needs no change for additive methods.
- Shared definitions live in `common.schema.json`, for example `empty_params` and `category_row`.

### TypeScript protocol, bridge, renderer

- `desktop/shared/protocol/v1-methods.ts` holds the hand-written `MethodMap` and `methodNameRecord` (a `Record<MethodName, true>`, which the compiler checks against `MethodMap`) and derives `METHOD_NAMES` from them.
- `desktop/shared/ipc/channels.ts` derives `RENDERER_METHOD_ALLOWLIST` as every method not starting with `system.`. New `categories.*` methods are therefore callable from the renderer with no channel or preload change.
- `desktop/shared/ipc/bridge-api.ts` (type-only) defines `QuickenHelperApi.invoke(method, params) → InvokeOutcome`. `desktop/preload/` needs no change.
- `desktop/renderer/app.tsx` renders the heading, `SidecarStatusBanner`, `ConvertViewHost`, and `MergeView` inside `MergeApiProvider` in sequence. There is no router or navigation component; a view is added by mounting its host component.
- View pattern (`convert/`, `merge/`):
  - a type-only port (`convertApi.ts`);
  - an adapter over the bridge (`convertApiAdapter.ts`) or a factory (`createMergeApi`);
  - pure state and reducer modules (`convertState.ts`, `categoryMatchReducer.ts`);
  - presentational components;
  - a host (`ConvertViewHost.tsx`) that renders nothing outside the desktop shell;
  - a typed `callMethod<M extends RendererMethod>` helper in `mergeApi.ts`.
- `.dependency-cruiser.cjs` rules: `renderer-only-renderer-and-shared`, `renderer-no-node-builtins`, `preload-allowed-imports`, `main-not-renderer`, `shared-no-other-layers`, `shared-no-node-or-electron`, `electron-value-import-outside-entry`, `no-circular`, `not-to-unresolvable`.
- `jest.config.cjs` applies the thresholds from `CLAUDE.md` through the glob key `./desktop/**/*.{ts,tsx}` and lists explicit per-file entries per feature: `shellProductionFiles`, `convertViewProductionFiles`, `mergeProductionFiles`. Type-only files have no entry.
- `package.json` dev dependencies include `@testing-library/react` ^16.3, `@testing-library/dom` ^10, `@testing-library/jest-dom` ^8, `jest-environment-jsdom` ^30.5, and `ajv` ^8.20. Renderer tests opt into jsdom with a `@jest-environment jsdom` docblock.

### Python project configuration (`pyproject.toml`)

- Runtime dependencies are `pandas`, `pyparsing`, and `openpyxl`. `sqlalchemy`, `psycopg`, and `keyring` are absent and arrive with child 1 (E13). `defusedxml` is absent.
- Dev dependencies include `hypothesis` ^6.170.27, `jsonschema` ^4.26, `pytest-xdist`, and `pytest-cov`. The existing property-test convention is `@settings(derandomize=True, database=None, deadline=None)`, used in `tests/controllers/test_pipeline_properties.py` and `test_conversion_pipeline_properties.py`. `database=None` prevents a `.hypothesis` directory from being written.
- Ruff selects `S` (bandit), so `xml.etree.ElementTree.fromstring` triggers S314. `.claude/rules/python-suppressions.md` pre-authorizes `# noqa: S314 - parsing trusted [source type]` for "user's own local files (EPUB, configuration)".
- Pyright runs in strict mode with `pythonPlatform = "Windows"`. Coverage `source = ["quicken_helper", "scripts"]`, `branch = true`.
- There is no `[tool.poetry] packages` or `include` key. Poetry 2 discovers `quicken_helper` and includes non-Python files tracked by VCS inside the package directory. This is likely, not verified: no build is run in CI for this package. Runtime access uses `importlib.resources`, which works from the source tree.

### Packaging

- `package.json` script `package:sidecar` runs `poetry run pyinstaller --onedir --console --noconfirm --clean --name quicken-helper-sidecar --distpath artifacts/desktop-build/sidecar --workpath artifacts/desktop-build/pyinstaller-work --specpath artifacts/desktop-build/pyinstaller-spec --hidden-import openpyxl quicken_helper/sidecar/__main__.py`. There is no committed `.spec` file; the spec is generated under `artifacts/`.
- `electron-builder.yml` copies the whole frozen folder to `resources/sidecar`, so collected data is carried along.
- CI `Desktop packaging smoke` (`.github/workflows/ci.yml` around lines 265-322) checks the handshake of the frozen exe and the presence of `resources/sidecar/quicken-helper-sidecar.exe`.

### Privacy scanner (`scripts/privacy/`)

- PRV001 flags user-profile paths (`X:\Users\<name>`, `/home/<name>`, `/Users/<name>`, `/c/users/<name>`) unless the name is `user`, `username`, `runner`, `example`, `public`, or `default`.
- PRV002 flags e-mail addresses outside the allow-list.
- PRV003 to PRV005 flag card, routing, and SSN number forms.
- PRV006 flags session links, and PRV007 flags secret forms.
- PRV008 flags generated-file names: `.sqlite`, `.db`, `.log`, `.env`, `.coverage`.
- PRV009 flags financial-data extensions outside `tests/fixtures/synthetic/`.
- PRV010 flags `- Author:` lines under `.dev/` whose value is not `repository owner`.
- PRV011 flags owner patterns, which are supplied outside the repository. PRV012 checks commit identities.
- No rule detects dates or personal names in general. Synthetic-data discipline for profile examples is therefore a plan rule, not a scanner guarantee.

## Child-1 Interface Assumptions (bound at execution time)

Child 1 (`storage-settings-foundation`) is not on this branch: no folder matches `.dev/**/*storage-settings*`. This child depends only on the following assumed shapes, and every one is reached through a seam that this child defines:

- A1. A per-user data directory provider exists in `quicken_helper.settings`. It is a function or method returning a `pathlib.Path` for `%APPDATA%/quicken_helper/`. This child takes `data_dir: Callable[[], Path]`.
- A2. `quicken_helper.storage` provides a SQLAlchemy 2.x Core `Engine` for the active engine (Postgres or the SQLite fallback). This child takes an `Engine`, or a `Callable[[], Engine]`, and never creates one in production code.
- A3. An ordered, versioned migration registry exists. Each package contributes migrations with a stable identifier and an `upgrade(connection)` callable that uses SQLAlchemy Core DDL. This child exposes `CATEGORY_MIGRATIONS` (one migration, `categories_0001_definition_versions`) as plain data plus an `upgrade(connection: Connection) -> None` function. At execution time the binding is one registration line, or one adapter if the registry's record type differs.
- A4. A per-package repository class takes a `Connection` or `Engine` and owns its tables. This child adds `CategoryVersionRepository`.
- A5. Unit tests can create `create_engine("sqlite+pysqlite://", poolclass=StaticPool)`, and `sqlalchemy` is installed as a runtime dependency by child 1. This child adds no storage dependency.
- A6. Postgres-backed tests are `@pytest.mark.integration` and run in CI only. Whether child 1 provisions a Postgres service in CI is **not verified**; the orchestrator confirms from child 1's plan. If it does not, this child's Postgres test is limited to the integration lane, which is excluded locally.
- A7. Child 1 wires a storage handle into the sidecar process, either a `SidecarServices` field or a startup step. If it does not, this child adds a `SidecarServices` field `open_category_configuration: Callable[[], CategoryConfiguration]` whose production default builds the configuration from A1 and A2 on first use.
- A8. This child does not use `CredentialStore` (E3). The settings JSON of E3 is not used either: the family profile is a separate file (decision D-P1).
- A9. Table naming: this child uses the prefix `categories_` (table `categories_definition_versions`). If child 1 fixes another convention, only the table name constant changes.

## Candidate Approaches

### XML parser

- Selected: standard-library `xml.etree.ElementTree` behind one function in `parser.py`, with these steps:
  1. Reject input larger than 1 MiB. The shipped file is about 15 KB, which is an estimate from the line count.
  2. Decode strictly as UTF-8 and strip one leading U+FEFF.
  3. Reject any `<!DOCTYPE` or `<!ENTITY` in the decoded text (code `dtd_forbidden`).
  4. Parse with `ET.fromstring(text)` carrying `# noqa: S314 - parsing trusted local configuration file`.
  5. Map `ET.ParseError.position` (line, column) into the error.

  Rationale: the input is the user's own local configuration file, which matches the pre-authorized S314 pattern exactly. Rejecting the DTD removes entity declarations entirely, so billion-laughs, quadratic blowup, and external-entity resolution cannot occur, whatever the bundled expat version. ElementTree's default `TreeBuilder` drops processing instructions and comments, so the `xml-stylesheet` instruction is ignored without code. No new runtime dependency, stub package, or PyInstaller collection is needed.
- Rejected: `defusedxml.ElementTree.fromstring(..., forbid_dtd=True)`. It gives equivalent protection for this input, but adds a runtime dependency (E13 would need amending), a stub dependency (`types-defusedxml`) for Pyright strict, and a dependency review, for no additional protection once the DTD is rejected.

### Content hash

- Selected: SHA-256 (lowercase hex) of a canonical serialization of the parsed model. The serialization is JSON of `{"groups":[{"name":…, "categories":[{"name":…, "description":…, "rule":…}]}]}` in document order, with `ensure_ascii=False`, `separators=(",", ":")`, and UTF-8 encoding, after attribute values are stripped of leading and trailing whitespace. Rationale:
  - The hash is independent of CRLF or LF checkout (no `.gitattributes` rule covers `*.xml`), a BOM, the stylesheet instruction, comments, attribute order, and indentation. A whitespace-only edit therefore does not create a new version or invalidate the categorizer cache, which E8 keys by definition version.
  - Order changes do count as a new version, because category order can affect prompt rendering.
- Rejected: SHA-256 of raw bytes. The same content checked out with different line endings yields different versions, and a test that pins the shipped file's hash would differ between hosts.

### Cross-reference resolution

- Selected (decision D-V3): anchored resolution against the known name set.
  - Reference starts: every occurrence in `rule` or `description` text of `<P>: `, where `<P>` is the first segment of some category name that contains a separator. The display prefixes of the shipped file are `Celebrations`, `Education`, `Entertainment`, `Financial`, `Food`, `Home`, `Kids`, `Medical & Fitness`, `Personal Care`, `Shopping`, `Tax`, `Tax Equalization`, `Transportation`, `Travel`, and `Utilities`. An occurrence must start at the text start or after a character that is not a letter or digit.
  - Resolution targets: (a) every category name; (b) every hierarchy ancestor, meaning a prefix of a category name that ends just before a `": "` and has at least two segments (for example `Shopping: Electronics`, `Home: Mortgage`); (c) every category name with one trailing parenthesized qualifier removed (for example `Home: Home Services` from `Home: Home Services (Recurring)`).
  - At each start, the longest target that the text begins with and that is followed by the end of text or a character that is not a letter or digit resolves the reference.
  - No match produces an `unresolved_reference` error. The error quotes the fragment up to the next `)`, `.`, `;`, or `,`, at most 80 characters.
  - Under this rule all 36 references in the shipped file resolve, and `Other: For…` (line 65) is not a reference.
- Rejected:
  - Exact-name extraction up to a delimiter. It rejects the shipped default (2 failures) and mis-parses `Medical & Fitness: Fitness per policy` and `Media Purchases (One-Off))`.
  - Editing the shipped copy to fix the two references. That changes owner content, and the owner's announced revision is likely to use the same styles.
  - Downgrading unresolved references to warnings. That contradicts E4 ("rule cross-references resolve").

## Behavior Semantics

### Validation rules (each with a positive and a negative test)

Issues are collected rather than failing on the first one. A definition is accepted only with zero issues. Each issue is `ValidationIssue(code: str, element_path: str, reason: str)`. The element path combines position and name, for example `/MECECategories/Group[7][@name='Kids']/Category[2][@name='Kids: Diapers and Baby']/@rule`.

| Code | Rule |
|---|---|
| `too_large` | Input larger than 1 MiB. |
| `encoding_invalid` | Not valid UTF-8. |
| `dtd_forbidden` | `<!DOCTYPE` or `<!ENTITY` present. |
| `xml_malformed` | `ET.ParseError`; the reason carries the line and column. |
| `root_invalid` | Root tag is not `MECECategories`. |
| `unexpected_element` | A child of the root that is not `Group`, or a child of `Group` that is not `Category`, or any child of `Category`. |
| `unexpected_text` | Non-whitespace text directly inside root, `Group`, or `Category`. |
| `missing_attribute` / `empty_attribute` | `Group@name`, or `Category@name`, `@description`, or `@rule`, is absent or blank after stripping. Unknown extra attributes are ignored for forward compatibility (decision D-V1). |
| `empty_group` | A group with no categories. |
| `duplicate_group_name` | Two groups with the same `name`. |
| `duplicate_category_name` | Two categories with the same name, exact comparison after stripping. |
| `group_prefix_mismatch` | Normalized first segment ≠ normalized group name (decision D-V2). |
| `unresolved_reference` | Decision D-V3. |
| `missing_date_rule_target` | `Celebrations: Birthday` or `Celebrations: Christmas` is absent. This is an error, because the date-rule engine would otherwise emit a category that does not exist. These two names are the only hard-coded category names. |

Recorded decisions for validation:

- D-V1: unknown attributes are ignored, and unknown elements are rejected.
- D-V2: group prefix comparison uses `normalize(s) = s.replace("&", "And")` followed by removal of all whitespace, compared case-sensitively. This was checked against all 18 shipped groups (all pass).
- D-V3: anchored reference resolution as described above. Short-form references without a group prefix (for example `(see Celebrations)` or `Digital Infrastructure`) are not validated.

### Working copy manager (keep-last-valid)

State machine of `CategoryConfiguration`, with states `unloaded`, `active(version, source)`, and `last_validation`:

1. First run: the working copy `<data_dir>/categories-definition.xml` is absent, so the shipped default bytes are written to it. The definition is then loaded from it.
2. Load or reload: the working-copy bytes are parsed and validated.
   - Valid: the definition becomes active with source `working_copy`, and the version is recorded. The insert is idempotent by `content_hash`, so a known hash is not inserted again (AC "recorded once").
   - Invalid: `last_validation` keeps the issues and the active definition is unchanged. When nothing is active (a fresh process whose working copy is invalid), the latest valid version from history becomes active with source `history`. History stores the canonical XML text for this purpose. With no history, the shipped default becomes active with source `shipped_default`.
3. Reload never raises for invalid content. I/O failures raise a typed `DefinitionIOError`, which the sidecar maps to -32003.
4. The working copy is never overwritten after the first run. The user's invalid edit stays on disk so that the user can correct it.

### Date-rule engine (E5)

Inputs:

- `purchase_date: date`.
- `profile: FamilyProfile`: children with label, gender, and birth date, plus celebration dates as month and day.
- `attributes: ItemAttributes(target_child: str | None, event_hosting: bool)`.

Output is exactly one of three forms:

- `CategoryDecision(category)`, where the category is `Celebrations: Birthday` or `Celebrations: Christmas`.
- `ReviewFlag(reason)`, where the reason is a fixed string code.
- `NoDecision`.

Definitions, with `Y = purchase_date.year` and all bounds inclusive:

- `observed(md, year)`: the month-day in that year. Feb 29 in a non-leap year is Feb 28 (decision D-E4).
- `next_occurrence(md, P)`: `observed(md, Y)` if that date is on or after P, otherwise `observed(md, Y+1)`. This handles the year boundary: a January 1-13 birthday seen from late December of the prior year.
- `BW(md, P)`: `0 <= (next_occurrence(md, P) - P).days <= 14`. This is the 14-days-before-through window (decision D-E2).
- `CW`: Dec 11..Dec 24 of Y (14 days before Christmas through Christmas Eve).
- `RW`: Dec 4..Dec 24 of Y (three weeks before Christmas, decision D-E1).
- `late_dec(c)`: child c's birthday month-day is Dec 25..Dec 31. `LDW(c, P)`: `late_dec(c)` and `Dec 25 of Y <= P <= observed(c.birthday, Y)`.

Decision table, evaluated top-down with the first match winning:

| # | Condition | Output |
|---|---|---|
| T0 | `target_child is None` and not `event_hosting` | NoDecision |
| U1 | `target_child` set and no child has that label | ReviewFlag(`unknown_child_label`) (D-E5) |
| C1 | target c has a December birthday (Dec 1..31) and P ∈ RW | ReviewFlag(`december_birthday_pre_christmas`) |
| C2 | target c and `LDW(c, P)` | Birthday |
| C3 | target c, P ∈ CW, and `BW(c.birthday, P)` (only birthdays Jan 1..Jan 7 reach this) | ReviewFlag(`birthday_christmas_overlap`) (D-E3) |
| C4 | target c and P ∈ CW | Christmas |
| C5 | target c and `BW(c.birthday, P)` | Birthday |
| — | target c set and no C-row matched | fall through to H-rows if `event_hosting`, else NoDecision (D-E6) |
| H1 | `event_hosting` and P ∈ RW | ReviewFlag(`event_hosting_pre_christmas`) |
| H2 | `event_hosting` and some child c with `LDW(c, P)` | Birthday |
| H3 | `event_hosting` and (some child with `BW(birthday, P)` or some celebration date d with `BW(d, P)`) | Birthday |
| H4 | otherwise | NoDecision |

Consequences worth testing:

- Dec 25 for a non-December-birthday target with no January 1-8 birthday is NoDecision. Christmas ends on Christmas Eve.
- A target with a December 1-3 birthday bought Nov 17..Dec 3 within BW is Birthday. The same target bought from Dec 4 on is a review.
- A target with a Dec 31 birthday bought Dec 17..24 is a review, because C1 wins over C5 (E5: "the review flag wins in the three weeks before Christmas").
- "Gifts for other children's parties are `Celebrations: Birthday`" has no date component. It is guidance for the categorizer prompt (child 5), not an engine rule (D-E8).

Recorded decisions for ambiguities (consistent with E5; owner confirmation requested, implementable now):

- D-E1: "three weeks before Christmas" means the 21 days ending Christmas Eve: Dec 4..Dec 24. Ending on Dec 25 would place Christmas Day in the review window, which conflicts with E5's "bought from Christmas through the birthday is Birthday" for a Dec 25 birthday.
- D-E2: "within 14 days before through the birthday" means P from birthday−14 through birthday, inclusive (15 calendar days). The same window applies to event-hosting and celebration dates, and this matches the Christmas window, which starts at Christmas−14 = Dec 11.
- D-E3: when a targeted child's birthday window and the Christmas window overlap (birthdays Jan 1..Jan 7), the result is a review. E5 does not cover this case, and the owner rule says uncertain results are flagged.
- D-E4: a Feb 29 birthday or celebration date is observed on Feb 28 in non-leap years, both for windows and for age.
- D-E5: an unknown target label is a review, not a silent fall-through.
- D-E6: when the child rules give no decision and `event_hosting` is set, the event-hosting rules apply. "Child-targeted wins" applies only when a child rule matched.
- D-E7: `target_child` is a single optional label, as E5 states. Several targeted children are expressed by the categorizer as none plus `event_hosting`, or the item is split upstream. Multi-target input is out of scope.
- D-E8: celebration dates are recurring month-day values without a year, and they apply only to event-hosting (H3), as E5 states.

### Family profile

- Model:
  - `FamilyProfile(schema_version: 1, children: tuple[ChildProfile, ...], celebration_dates: tuple[MonthDay, ...])`.
  - `ChildProfile(label: str, gender: Gender, birth_date: date)`.
  - `Gender` enumeration: `female`, `male`, `unspecified` (owner to confirm the value set).
  - `MonthDay(month: int, day: int)`. Feb 29 is valid, and day validity is checked against a leap year.
  - Frozen dataclasses with invariants enforced in `__post_init__`.
- Label pattern: `^child-[1-9][0-9]{0,2}$`. The pattern prevents a real name from being typed as a label and then sent to the LLM. Labels are unique.
- Validation: at most 20 children and 50 celebration dates; no duplicate month-days; `birth_date` not after the injected clock's current date. All errors are collected with paths such as `children[1].birth_date`.
- File: `<data_dir>/family-profile.json` (D-P1). It is separate from child 1's settings JSON, so personal data is isolated, validated separately, and can be deleted alone. JSON keys are `schema_version`, `children[{label, gender, birth_date: "YYYY-MM-DD"}]`, and `celebration_dates[{month, day}]`. An absent file means an empty profile. An invalid file is reported as a validation result, and the engine and projection use the empty profile rather than guessing.
- Writes go through the injected file store. The production store writes to a sibling file in the same directory and calls `os.replace`; that is production behavior only, because tests inject an in-memory store.
- Age at purchase: `age = P.year - b.year - (1 if P < observed(b.month_day, P.year) else 0)` with D-E4.
- LLM projection: `project_for_llm(profile, purchase_date) -> tuple[LlmChild, ...]`, where `LlmChild(label, age, gender)`, sorted by label. A child whose `birth_date` is after `purchase_date` is omitted (D-P2). Celebration dates and birth dates never appear in the projection. The JSON form is `[{"label":"child-1","age":7,"gender":"female"}]`.

## Requirements Mapping and Proposed Design

### Package layout (`quicken_helper/categories/`, E1)

Pure modules (no I/O):

- `model.py`: `Category`, `CategoryGroup`, `CategoryDefinition` (frozen) and the constants `BIRTHDAY_CATEGORY` and `CHRISTMAS_CATEGORY`.
- `parser.py`: bytes to raw element tree to `CategoryDefinition` or issues. It also performs the safety checks.
- `references.py`: anchored reference extraction and resolution (D-V3).
- `validator.py`: `ValidationIssue`, `ValidationResult`, and the rule functions.
- `content_hash.py`: canonical serialization and SHA-256.
- `profile.py`: profile model, validation, age, and LLM projection.
- `date_rules.py`: the E5 engine.

Seams and I/O:

- `file_store.py`: `TextFileStore` Protocol (`read_bytes(path) -> bytes | None`, `write_bytes(path, data) -> None`) and `LocalFileStore`, the production implementation.
- `versions.py`: `VersionRecord` (content_hash, recorded_at, category_count, group_count, source, canonical_xml) and the `CategoryVersionStore` Protocol (`record(...) -> bool`, `list_versions()`, `latest()`).
- `version_repository.py`: SQLAlchemy Core table `categories_definition_versions`, `CategoryVersionRepository`, `CATEGORY_MIGRATIONS`, and `upgrade(connection)`. Columns: `id` integer primary key; `content_hash` text unique not null; `recorded_at` text ISO-8601 UTC; `category_count` int; `group_count` int; `source` text; `canonical_xml` text.
- `working_copy.py`: `CategoryConfiguration`. Constructor keywords: `data_dir`, `file_store`, `shipped_default: Callable[[], bytes]`, `versions: CategoryVersionStore`, `clock: Callable[[], datetime]`.
- `profile_store.py`: JSON (de)serialization and load/save through `TextFileStore`.
- `data/categories-definition.xml`: a byte copy of the epic input, with the stylesheet instruction kept and ignored by the parser. Read through `importlib.resources.files("quicken_helper.categories").joinpath("data/categories-definition.xml").read_bytes()`. The `data` directory needs no `__init__.py`.

Each module stays well under 500 lines. `date_rules.py` and `validator.py` are the largest, estimated at 200-300 lines each.

### Package data and PyInstaller

- Poetry: no configuration change is expected (see above). The orchestrator can confirm with `env -u VIRTUAL_ENV poetry build` into SCRATCH and a listing of the wheel, which is optional because CI does not build the wheel.
- PyInstaller: change the `package:sidecar` script in `package.json` by adding `--collect-data quicken_helper.categories`. PyInstaller 6 places collected data under `_internal/quicken_helper/categories/data/` in onedir mode, and its frozen importer supports `importlib.resources.files`. Both statements are from PyInstaller behavior knowledge and are **not verified** in this run.
- Optionally add a CI smoke assertion that `artifacts/desktop-build/sidecar/quicken-helper-sidecar/_internal/quicken_helper/categories/data/categories-definition.xml` exists. Doing so changes `ci.yml` and the smoke description in `CLAUDE.md` `## Trunk and CI`; the orchestrator decides.
- The categories configuration must be created lazily on the first `categories.*` call, never at sidecar start. The packaging smoke then still sends only handshake and shutdown and writes nothing into the runner's data directory.

### Sidecar methods (E12; `protocol_version` stays `1.0`)

All six are synchronous (not in `LONG_RUNNING`), busy-gated like every non-control method, and use only the existing D4 codes:

| Method | Params | Result |
|---|---|---|
| `categories.definition.status` | empty | `{active: {content_hash, source: "working_copy"\|"history"\|"shipped_default", category_count, group_count, recorded_at}, working_copy_path, last_validation: {valid, issues[]}}` |
| `categories.definition.reload` | empty | `{accepted: bool, active: {…}, validation: {valid, issues[{code, element_path, reason}]}}`. An invalid edit returns a normal result with `accepted: false`. |
| `categories.definition.validation` | empty | `{valid, issues[]}` of the last load attempt |
| `categories.versions.list` | empty | `{versions: [{content_hash, recorded_at, category_count, group_count, source}]}`, newest first (no XML text) |
| `categories.profile.get` | empty | `{profile: {schema_version, children[{label, gender, birth_date}], celebration_dates[{month, day}]}, validation: {valid, issues[]}}` |
| `categories.profile.set` | `{profile: {…}}` | `{profile: {…}}`. An invalid profile is -32602 with `data` naming the first failing path; an I/O failure is -32003. |

Files per method:

- `contracts/sidecar-protocol/v1/methods/<m>.schema.json`.
- `examples/<m>.request.json` and `examples/<m>.response.json`.
- Shared defs added to `common.schema.json`: `validation_issue`, `definition_version`, `family_profile`.
- Python: `quicken_helper/sidecar/handlers_categories.py` (`CATEGORY_HANDLERS`), `quicken_helper/sidecar/payloads_categories.py` (readers and serializers, keeping `payloads.py` under 500), `dispatcher.py` (merge `**CATEGORY_HANDLERS`, update the two "16" docstrings), and `context.py` (seam per A7, plus a `SidecarState.categories` slot).
- TypeScript: `desktop/shared/protocol/v1-methods.ts` (types, `MethodMap` entries, `methodNameRecord` entries).

Existing tests that change when the six methods are added:

| Test | Disposition |
|---|---|
| `tests/sidecar/sidecar_harness.py` `D3_METHODS` | Update: add the six names in sorted position. They sort before `convert.run`. The docstring comment "The 16 D3 request methods" becomes 22. |
| `tests/sidecar/test_sidecar_dispatcher.py::test_handshake_lists_sorted_d3_methods` | Logic unchanged (compares with `D3_METHODS`). The docstring "16" is updated. The harness context must supply a category fake if construction becomes eager; with lazy construction it does not. |
| `tests/sidecar/test_sidecar_contract.py::test_contract_completeness` | Update `== 21` to `== 27` (six method schemas). |
| `tests/sidecar/test_sidecar_contract.py::drive_all_methods` / `test_dispatcher_messages_validate` | Update: send the six methods against an injected in-memory category configuration in `Session.__init__`, and update the "16" docstrings. `answered == set(D3_METHODS)` then requires them. |
| `tests/sidecar/test_sidecar_contract.py::test_every_example_validates` | Unchanged; the new examples are picked up automatically. |
| `tests/desktop/shared/protocol/v1-methods.test.ts` "METHOD_NAMES lists the sixteen v1 methods" | Update: `expectedCount` 16 to 22, and the test name. |
| `tests/desktop/shared/ipc/channels.test.ts` "isAllowedMethod accepts every allowlisted method" | Update: `toHaveLength(13)` to 19. |
| `tests/desktop/contracts/protocol-v1.contract.test.ts` `methodFixtures` | Update: add six typed fixtures, because the test compares fixture keys with `METHOD_NAMES`. The allowlist test (`METHOD_NAMES.length - 3`), schema-file and example tests, and "method map keys equal the method schema files" are unchanged in logic and pass once the files exist. |
| `tests/desktop/main/*`, `tests/desktop/support/lifecycle-harness.ts` | Unchanged: they use literal `methods: ["system.ping", …]` handshake fixtures, not the full list. |
| `tests/desktop/renderer/app.test.tsx`, `app.status-banner.test.tsx` | Review. Mounting a settings host changes the rendered tree. The #48 review recorded that the status-listener count rose when a view subscribed to status, so the settings host should not subscribe to status. Otherwise these expectations change and need a disposition record. |

### Renderer (E14)

- New folder `desktop/renderer/settings/`:
  - `settingsApi.ts`: type-only port with the six typed calls.
  - `settingsApiAdapter.ts`: over `QuickenHelperApi.invoke`, mapping a rejected call to -32603 as `callMethod` does.
  - `settingsState.ts`: pure reducer for load, reload, and validation display.
  - `familyProfileForm.ts`: pure form model, client-side checks mirroring the label pattern and date format, and conversion to params.
  - `DefinitionStatusPanel.tsx`: status, validation issues, and the version list.
  - `FamilyProfileEditor.tsx`.
  - `SettingsView.tsx`.
  - `SettingsViewHost.tsx`: renders null outside the shell, as `ConvertViewHost` does.
- `app.tsx`: add `<SettingsViewHost />` after the Merge view.
- Child 3 also edits `app.tsx` in the same wave (Orders view), which is a merge-conflict point.
- Layer rules: settings imports only renderer and `shared` modules and no Node built-ins. No preload or main change is needed.
- Busy handling: while a task runs, every `categories.*` call returns -32007. The panel shows the existing busy message (reuse `merge/errorMessages.ts` only if it is generic; otherwise keep a local mapper).
- `jest.config.cjs`: add `settingsProductionFiles` with every executable file. The type-only `settingsApi.ts` gets no entry.
- Tests go in `tests/desktop/renderer/settings/` with the `@jest-environment jsdom` docblock, React Testing Library, and a fake port. They make no bridge call and use no timers except Jest fake timers.

## Testing Implications

- Pure modules are tested with in-memory strings and bytes. The validator gets one positive and one negative test per code. Parser tests cover a BOM, CRLF, the stylesheet instruction, a DOCTYPE, an entity, oversize input, invalid UTF-8, and malformed XML with a position.
- References get a parametrized matrix of the observed forms: exact name, longest match followed by prose, nested parentheses, ancestor, qualifier-stripped name, and the `Other:` non-reference.
- A shipped-default test loads the package data and asserts 82 categories, 18 groups, zero issues, and both date-rule targets present. Reading a committed package file is not a temporary file.
- Content hash: equal for LF, CRLF, and BOM variants and for indentation changes; different for a changed rule or reordered categories. No test pins the hash of the shipped file.
- Working copy: an in-memory `TextFileStore`, a fake `CategoryVersionStore`, and a fixed clock cover first-run copy, valid reload, invalid reload keeping the active definition, restart with an invalid working copy (history fallback), and no history (shipped-default fallback).
- Repository: in-memory SQLite through `upgrade(connection)`. Tests cover idempotent `record`, ordering, and round trip. The Postgres variant is integration-marked (A6).
- Date-rule engine:
  - Parametrized boundary tests: Dec 3, 4, 10, 11, 24, and 25; birthday−15, −14, and 0, and birthday+1; December 1, 24, 25, and 31 birthdays; Jan 1, 7, 8, and 14 birthdays across the year boundary; Feb 29 in leap and non-leap years; unknown label; and fall-through.
  - Hypothesis properties with `@settings(derandomize=True, database=None, deadline=None)`:
    - P1: determinism (equal inputs give equal outputs).
    - P2: totality (every valid input returns exactly one of the three forms and never raises).
    - P3: `target_child is None` and not `event_hosting` gives NoDecision.
    - P4: every `CategoryDecision` names one of the two target constants.
    - P5: Christmas only when P ∈ Dec 11..Dec 24.
    - P6: year-shift invariance under a shift of 4·k years with all dates in 1901-2095. The leap pattern is periodic there, and the invariance does not hold for arbitrary shifts, because windows crossing Feb 29 change length.
    - P7: permutation invariance over the order of children and celebration dates.
    - P8: adding a non-targeted child never changes a C-row outcome for a targeted child.
    - P9: a targeted child with a December birthday and P ∈ Dec 4..Dec 24 always gives a ReviewFlag.
- Profile: validation per field, age before and on the birthday, Feb 29 handling, unborn-child omission, projection keys exactly `{label, age, gender}`, and a JSON round trip through the in-memory store.
- Sidecar: handler tests through `make_handler_context` with an injected configuration, plus the contract updates listed above.
- Jest: adapter, reducer, form model, components, and `app.tsx` mount behavior.

## Numeric Derivation Evidence

### Claim N1: the shipped definition has 82 categories

- Complete Family: `Category` elements in `.dev/epics/all-in-one-helper/inputs/categories-definition.xml`.
- Exhaustive Search Scope: the whole file (122 lines), every line.
- Inclusion Rules: every element whose tag is `Category`.
- Exclusion Rules: `Group` elements; `name` substrings inside text.
- Primary Search Strategy or Query Expression: Grep count of the literal `<Category ` over the file.
- Primary Member Set: lines 5-8, 11-14, 17-19, 22-26, 29-33, 36-46, 49, 52-54, 57-62, 65, 68-71, 74-80, 83-88, 91-94, 97, 100-107, 110-113, 116-120 (one element per line).
- Primary Count: 82.
- Cross-check Search Strategy or Query Expression: read the full file and sum categories per group (independent of tag matching), corroborated by the Grep count of `name="[^"]*"` (100) minus the 18 `Group` name attributes.
- Cross-check Member Set: Celebrations 4, Education 4, Entertainment 3, Financial 5, Food 5, Home 11, JobHunt 1, Kids 3, MedicalAndFitness 6, OtherUnclassified 1, PersonalCare 4, Shopping 7, Tax 6, TaxEqualization 4, TithesAndOfferings 1, Transportation 8, Travel 4, Utilities 5.
- Cross-check Count: 82 (per-group sum); 100 − 18 = 82.
- Member-set Comparison: the per-group line ranges equal the primary line set; no line appears twice and none is missing. Agreement: yes.

### Claim N2: the shipped definition has 18 groups

- Complete Family: `Group` elements in the same file.
- Exhaustive Search Scope: the whole file.
- Inclusion Rules: elements with tag `Group`.
- Exclusion Rules: none.
- Primary Search Strategy or Query Expression: Grep `-o` of `<Group name="[^"]*"`.
- Primary Member Set: lines 4, 10, 16, 21, 28, 35, 48, 51, 56, 64, 67, 73, 82, 90, 96, 99, 109, 115 (Celebrations … Utilities).
- Primary Count: 18.
- Cross-check Search Strategy or Query Expression: Grep count of all `name="…"` attributes (100) minus the `<Category ` count (82).
- Cross-check Member Set: the non-category `name` attributes, which are the group names listed in the N1 cross-check.
- Cross-check Count: 18.
- Member-set Comparison: the 18 names in the N1 cross-check equal the 18 primary matches. Agreement: yes.

### Claim N3: 36 colon-form cross-references in rule text, of which 34 resolve by exact name and 2 do not

- Complete Family: occurrences of `<display prefix>: ` inside `rule` or `description` attribute values.
- Exhaustive Search Scope: the whole file; all 15 display prefixes (the first segments of the 79 colon-bearing names).
- Inclusion Rules: an occurrence inside `rule` or `description`.
- Exclusion Rules: occurrences inside `name` attributes; `Other: ` (not a display prefix).
- Primary Search Strategy or Query Expression: Grep `-o` of `(rule|description)="[^"]*[A-Za-z]: [^"]*"`, then manual enumeration of each reference in the 27 matched attributes (26 with references, plus line 65 excluded).
- Primary Member Set, by line (count):
  - 7 (1); 12 (2); 13 (1); 18 (2); 19 (2); 30 (1); 31 (2); 32 (1); 37 (2); 39 (2); 45 (1); 46 (1); 54 (1); 59 (2); 78 (2); 79 (1); 97 (1); 100 (1); 104 (1); 106 (1); 107 (1); 110 (1); 111 (1); 113 (2); 116 (1); 118 (2).
  - Unresolved by exact name: line 37 `Home: Home Services`; line 118 `Shopping: Electronics`.
- Primary Count: 36 (34 exact, 2 not exact).
- Cross-check Search Strategy or Query Expression: Grep `-o` over the whole file of `(Celebrations|Education|Entertainment|Financial|Food|Home|Kids|Medical &amp; Fitness|Personal Care|Shopping|Tax|Tax Equalization|Transportation|Travel|Utilities): ` (115 matches), minus the 79 matches that are `name` attributes (one per colon-bearing category name; no second-level segment is a display prefix).
- Cross-check Member Set: per line, the match count minus the number of `name` attributes on that line. For example: line 7 is 2 − 1 = 1; line 18 is 3 − 1 = 2; line 37 is 3 − 1 = 2; line 118 is 3 − 1 = 2; lines with only a name give 0.
- Cross-check Count: 115 − 79 = 36.
- Member-set Comparison: the per-line residuals of the cross-check equal the per-line counts of the primary set for all 26 lines, and every other line has a residual of 0. Agreement: yes.

### Claim N4: method counts after this child (22 methods, 19 renderer-callable, 27 schema files)

- Complete Family: v1 request methods.
- Exhaustive Search Scope: `contracts/sidecar-protocol/v1/methods/`, `tests/sidecar/sidecar_harness.py` `D3_METHODS`, and `desktop/shared/protocol/v1-methods.ts` `methodNameRecord`.
- Inclusion Rules: request methods, including the control methods.
- Exclusion Rules: notifications (`task.progress`, `task.finished`).
- Primary Search Strategy or Query Expression: Glob `contracts/sidecar-protocol/v1/methods/*.schema.json`.
- Primary Member Set: `convert.run`; `match.categories.{list,pair,run,unpair}`; `match.transactions.{list,pair,run,unpair}`; `session.{load_excel,load_qif,save}`; `system.{handshake,ping,shutdown}`; `task.cancel`.
- Primary Count: 16.
- Cross-check Search Strategy or Query Expression: Read of the `D3_METHODS` literal (lines 310-327) and of `methodNameRecord` (lines 213-230).
- Cross-check Member Set: the same 16 names in both lists.
- Cross-check Count: 16.
- Member-set Comparison: the three sets are equal. Results:
  - Adding the 6 proposed `categories.*` names gives 22 methods.
  - Renderer allowlist: 22 − 3 `system.*` = 19 (today 13 = 16 − 3).
  - Schema files: 21 today (16 method + 2 notification + `common`, `envelope`, `errors`) + 6 = 27.

  These figures assume no other child's methods are merged first (see `## Pre-Mortem`, Mirror parity).

## Privacy Rules for the Plan

- The shipped XML holds no personal data (see Current State). The package copy is a byte copy.
- Profile examples, fixtures, and test data use labels `child-1`, `child-2`, … only, and the genders from the enumeration.
- Birth dates in examples and fixtures are invented by the plan author and are never copied from or compared against a local profile. Hypothesis generates the others. No test reads the user data directory.
- Celebration dates are invented month-days.
- No absolute host path appears in schemas, examples, tests, or evidence:
  - `working_copy_path` examples use a placeholder under an allowed PRV001 name (`C:/Users/user/AppData/Roaming/quicken_helper/categories-definition.xml`) or a relative form.
  - Tests use `Path("data")`-style relative fakes.
  - Evidence uses the token `SCRATCH`.
- No committed file ends in `.sqlite` or `.db` (PRV008). In-memory SQLite only.
- `family-profile.json` and the working copy live only in the data directory. The plan should confirm that nothing in the repository's `.gitignore` scope receives them.
- Template `Author` lines in `.dev/` stay `repository owner` (PRV010).
- The LLM projection carries only `label`, `age`, and `gender`. A test asserts the exact key set.

## Constraints Summary

- Coverage: the per-file thresholds of 85% line and 75% branch apply to every new and every modified production file. Modified files are `dispatcher.py`, `context.py`, `v1-methods.ts`, and `app.tsx`; `jest.config.cjs` and `package.json` are configuration. No current coverage report exists in this worktree (`artifacts/python/coverage.json` and `artifacts/typescript/coverage/*.json` are absent), so the Phase 0 baseline must record per-file figures for the modified files.
- File size: every new module is planned under 500 lines. `payloads.py` (489) must not grow. `test_sidecar_contract.py` (394), `sidecar_harness.py` (493), `test_sidecar_dispatcher.py` (441), and `protocol-v1.contract.test.ts` (406) grow only by small additions. `sidecar_harness.py` would cross 500 (guidance tier only); put the category fakes in a new `tests/sidecar/categories_fakes.py` to avoid that.
- Test isolation: no temporary files. All file I/O goes through `TextFileStore` with an in-memory fake, all time through an injected clock, and SQLite runs in memory. Hypothesis uses `database=None`.
- Topology: about 15 new Python production files (13 modules under `categories/`, including `__init__.py`, plus 2 sidecar modules; the `data/` XML is not a Python file) and 2 modified ones, about 8 new TypeScript files, and 2 modified ones (`v1-methods.ts`, `app.tsx`). This exceeds the direct-mode batch budget of 3 files per kind, so a large-path route is required.

## Rejected Alternatives (brief)

- `defusedxml` parser: an extra runtime dependency with no added protection once the DTD is rejected.
- Raw-byte content hash: depends on line endings and BOM.
- Exact-name reference resolution: rejects the shipped default.
- Storing the family profile inside child 1's settings JSON: mixes personal data with settings and couples validation.
- A long-running (`TaskRunner`) form for reload: the input is small, and a synchronous call keeps the contract simpler. `finished` schemas are not needed.

## Pre-Mortem

- Review checklists: a reviewer could block on an unauthorized suppression or a missing docstring or intent comment. Mitigation: the only suppression is `# noqa: S314 - parsing trusted local configuration file` (pre-authorized pattern, single line); every class, function, loop, and branch follows `.claude/rules/self-explanatory-code-commenting.md`; the plan lists the D-V and D-E decisions in the spec so that the reviewer can trace each rule.
- Coverage: a modified file (`dispatcher.py`, `context.py`, `v1-methods.ts`, `app.tsx`) could drop below its Phase 0 per-file figure, or a new file could miss 75% branch coverage. `date_rules.py` and `references.py` are branch-dense. Mitigation: Phase 0 records per-file lcov and JSON for every modified file; boundary matrices are parametrized per decision-table row; the new `settingsProductionFiles` entries are added to `jest.config.cjs`; no file is excluded.
- Mirror parity: the method counts (16, 13, and 21 in five test locations), `D3_METHODS`, `methodNameRecord`, `methodFixtures`, and `app.tsx` are also edited by child 3 in wave 1, so the second merge conflicts or fails its count assertions. Mitigation: the plan names each count-bearing test with its disposition, adds the new names in sorted position, and records that the epic orchestrator re-derives counts at merge; Python and TypeScript method lists must stay equal to the schema directory. The execution-environment brief, its four copies, and `CLAUDE.md` are not changed, unless the optional smoke check is adopted, in which case `CLAUDE.md` `## Trunk and CI` is updated in the same change.
- File size: `payloads.py` (489) and `sidecar_harness.py` (493) are near the 500 guidance tier. Mitigation: new `payloads_categories.py`, `handlers_categories.py`, and `tests/sidecar/categories_fakes.py`; no growth of `payloads.py`.
- Test isolation: a test could touch the real data directory (through a production default `data_dir`), write a `.hypothesis` database, or write SQLite to disk. Mitigation: every constructor takes injected seams with no hidden defaults in the pure modules; the sidecar default is reached only lazily and is replaced in the harness; `database=None`; in-memory SQLite with `StaticPool`; the shipped default is read through `importlib.resources` (a committed file).
- CI-only behavior: the XML checkout may be CRLF on the Windows runner (no `.gitattributes` rule for `*.xml`); the canonical model hash makes tests independent of this, and no test pins a raw-byte hash. The frozen sidecar may lack the data file; `--collect-data quicken_helper.categories` covers this, optionally with the smoke presence check. The Postgres repository test runs only where child 1 provides a CI database (A6). Test paths use forward slashes and no drive letters.
- Evidence: per-file coverage, the shipped-default load result (82 categories, 0 issues), and the hypothesis runs must be recorded under `.dev/active/0067-category-configuration/evidence/<kind>/` with `Timestamp`, `Command`, `EXIT_CODE`, and `Output Summary`, and with the token `SCRATCH` for scratch paths. The research file's own stamp is not a clock reading and is flagged above.

## Facts Not Verified (orchestrator to confirm)

- BOM presence and committed line endings of the input XML (`git ls-files --eol`).
- That Poetry includes `quicken_helper/categories/data/*.xml` in a built wheel (optional; no CI wheel build).
- PyInstaller 6 `--collect-data` placement under `_internal/` and `importlib.resources.files` support in the frozen sidecar (verified by `Desktop packaging smoke` once the data file is read at runtime or checked for presence).
- The bundled expat version (`pyexpat.EXPAT_VERSION`). This is informational only, because the DTD is rejected.
- Child 1's actual data-directory, engine, migration-registry, and sidecar-wiring shapes (A1 to A7), and whether CI provisions Postgres (A6).
- PRV011 owner-pattern results for the new files (requires the scanner run with owner patterns).
- Owner confirmation of D-E1 to D-E8, D-V2, D-V3, D-P1, D-P2, and the `Gender` value set.
