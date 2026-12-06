---
epic: all-in-one-helper
integration_branch: epic/all-in-one-helper-integration
created_at: 2026-12-03T18:00:00Z
fast_mode: true
child_ci: integration_only
intent:
  epic_type: business
  business_outcome_hypothesis: Itemized retailer orders matched to Quicken transactions and categorized against the owner's category definition produce correct category and tag splits with little manual work, so multi-category merchant purchases no longer sit in one category.
  leading_indicators: [Share of retailer transactions from 2025-01-01 onward matched to an order, Share of categorized items approved without correction, Split totals equal transaction amounts exactly]
  nfrs: [No personal data in the repository and all fixtures synthetic, Exact decimal arithmetic for every amount, Line coverage >= 85% and branch coverage >= 75% per new or modified production file, CI green on Windows, Only item descriptions merchant names the category definition and an age and gender per child are sent to the LLM]
features:
  - issue_num: 63
    feature_folder: 0063-storage-settings-foundation
    depends_on: []
  - issue_num: 67
    feature_folder: 0067-category-configuration
    depends_on: [63]
  - issue_num: 64
    feature_folder: 0064-order-model-matcher
    depends_on: [63]
  - issue_num: 65
    feature_folder: 0065-amazon-export-adapter
    depends_on: [63, 64]
  - issue_num: 66
    feature_folder: 0066-llm-categorizer-rules
    depends_on: [67, 64]
  - issue_num: 68
    feature_folder: 0068-split-builder-review-screen
    depends_on: [64, 66]
  - issue_num: 69
    feature_folder: 0069-target-walmart-sync-receipts
    depends_on: [64]
  - issue_num: 70
    feature_folder: 0070-probe-view-grocery-baseline
    depends_on: [66]
---

# Epic: All-in-One Quicken Helper (all-in-one-helper)

Epic issue: #62. Child issues: #63 storage and settings, #67 category configuration, #64 order
model and matcher, #65 Amazon export adapter, #66 LLM categorizer and rules store, #68 split
builder and review screen, #69 Target and Walmart sync with receipts, #70 Probe view and grocery
baseline. Feature folders live under `.dev/active/`.

## Goal

Turn quicken_helper into one desktop application that exports from Quicken to QIF as today, syncs
itemized orders from Amazon, Target, and Walmart from 2025-01-01 onward, matches orders to Quicken
transactions, categorizes each item with the Claude API against a user-editable category
definition, builds category and tag splits, and presents them on a review screen.

## Scope

Children 1 to 8 below. Child 9, the return route to Quicken, is part of the epic design but is
held: it is not prepared or executed until the owner has run a QIF split-import test in Quicken
for Windows. It is recorded as a potential entry and is not a manifest feature.

## Non-Goals

- No return route to Quicken (child 9, held) and no QIF export of splits in this epic.
- No SimpleFIN or other bank-data adapter (owner deferred it); the transaction source stays QIF
  behind a pluggable interface.
- No background service; sync runs on demand and at application start only.
- No bypass of retailer login challenges, CAPTCHA, or multi-factor prompts.
- No photo or OCR receipt input (pasted text and PDF only).
- No change to the spreadsheet Merge flow.

## Owner Rules (binding on every child)

- The repository is public. No personal data is ever committed: no real names, initials, birth
  dates, addresses, account or order numbers, payees, amounts, receipts, credentials, tokens, host
  user names, or absolute host paths. All examples, fixtures, specs, research, and evidence are
  fully synthetic. The privacy scanner (`scripts/privacy/`, CI job `Privacy scan`) stays green.
- The family profile, category overrides, baseline-price overrides, the database, and all tokens
  and passwords live outside the repository (user data directory or Windows credential vault) or
  in git-ignored paths.
- The LLM receives only item descriptions, merchant names, the category definition, and an age
  and gender per child (anonymous labels such as `child-1`, never names or birth dates).
- Every amount uses exact decimal arithmetic (`decimal.Decimal` in Python, string-encoded decimals
  across the sidecar protocol); binary floating point never holds money.
- Minimize required user interaction: no prompt blocks processing; uncertain results are flagged
  for review instead.
- Commits use the GitHub noreply email and carry no session-link trailer; pull request bodies
  carry no session link. All changes reach `main` by branch and pull request.
- Windows is the target platform. Coverage thresholds from `CLAUDE.md` apply per new or modified
  production file in Python and TypeScript; tests use no temporary files, real waits, or network.
- Template tools that stamp the git user name (for example a potential-entry `Author` line) are
  edited to `repository owner` before commit.

## Shared Design Decisions

Each decision is fixed for the epic; a child may refine fields in its spec but does not contradict
a decision without updating this narrative in the same change.

- **E1 Python package layout.** New packages under `quicken_helper/`: `storage/` and `settings/`
  and `credentials/` (child 1), `categories/` (child 2), `orders/` and `orders/matching/`
  (child 3), `orders/adapters/amazon/` (child 4), `categorization/` (child 5), `splits/` (child 6),
  `orders/adapters/target/`, `orders/adapters/walmart/`, `orders/adapters/receipts/` (child 7), and
  `grocery/` (child 8). Pure logic is separate from I/O in every package.
- **E2 Storage layer (child 1).** One storage interface with two engines: PostgreSQL 16 in a
  dedicated container started from a committed Compose file (`deploy/postgres/compose.yaml`, own
  named volume, bound to localhost only, generated password stored in the Windows credential
  vault), and SQLite when Postgres is not configured. A configured but unreachable Postgres puts
  storage in the `unavailable` state without falling back to SQLite or prompting (child 1,
  decision D1). SQLAlchemy
  2.x Core (no ORM) with the `psycopg` 3 driver; money columns are `NUMERIC` on Postgres and
  decimal text on SQLite, read back as `Decimal`. Schema changes are ordered, versioned
  migrations; each downstream child registers its own tables as new migrations and owns a
  repository class in its own package. Unit tests use in-memory SQLite; Postgres tests are
  integration-marked and run in CI only. Never reuse other containers on the host.
- **E3 Settings and credentials (child 1).** Local settings are a JSON file in the per-user data
  directory (`%APPDATA%/quicken_helper/`), validated on load, with typed accessors; nothing in
  the repository holds user settings. Secrets (database password, Claude API key, optional
  retailer passwords) are read and written only through a `CredentialStore` interface backed by
  the Windows credential vault (`keyring`), with an in-memory fake for tests. Stored retailer
  passwords are off by default and enabled per retailer. Child 1 also closes two privacy-scanner
  follow-ups: diff parsing unquotes git-quoted paths, and every `git diff` the scanner runs pins
  its output options so user configuration cannot change the parsed format.
- **E4 Category definition (child 2).** The category definition is an XML file (root
  `MECECategories`, groups of categories with `name`, `description`, `rule`). A default copy ships
  in the repository; the working copy lives in the user data directory and is user-editable. It
  is loaded, validated (well-formed, unique names, rule cross-references resolve), and versioned
  (content hash plus a stored version history), and an invalid edit is rejected with the previous
  valid version kept active. The family profile (per child: anonymous label, gender, birth date;
  plus extra celebration dates) is local only, and age is computed at the purchase date.
- **E5 Date rules (child 2).** A pure date-rule engine takes the purchase date, the family
  profile, and the categorizer's item attributes (targeted child label or none, event-hosting
  candidate) and returns a category, a review flag, or no decision. Rules: an item targeted at a
  child within 14 days before through the child's birthday is `Celebrations: Birthday`; an item
  targeted at a child from 14 days before Christmas through Christmas Eve is
  `Celebrations: Christmas`, except that a child whose birthday falls in December has the item
  flagged for review in the three weeks before Christmas, and an item for a child whose birthday
  falls between December 25 and December 31 bought from Christmas through the birthday is
  `Celebrations: Birthday`; an event-hosting candidate in the three weeks before Christmas is
  flagged for review, and one bought in the 14 days through any child's birthday or a configured
  celebration date, or after Christmas through a late-December birthday, is
  `Celebrations: Birthday`. The child-targeted rule wins over the event-hosting rule; the review
  flag wins in the three weeks before Christmas. Gifts for other children's parties are
  `Celebrations: Birthday`. Concrete dates exist only in the local profile; tests use synthetic
  profiles.
- **E6 Order model and matcher (child 3).** Retailer-neutral model: `Order` (retailer, order
  identifier, order date, items, shipments or charges, subtotal, tax, shipping, fees, total),
  `OrderItem` (description, quantity, unit price, line total, item tax when known, returned
  flag), `OrderCharge` (amount, charge date when known), and refunds linked to the returned item.
  `OrderSourceAdapter` is the interface every retailer adapter and the receipt input implement.
  The matcher pairs charges to Quicken transactions loaded from QIF: exact amount, transaction
  date from the order date through 5 days after, and one order may match several per-shipment
  charges; ambiguous candidates are flagged, never guessed. Orders and matches are persisted with
  idempotent upserts keyed by retailer and order identifier. Sync covers orders from 2025-01-01
  onward by default (a setting).
- **E7 Amazon (child 4).** The first adapter reads the official Amazon order-history export
  (the account data request archive and its order-history CSV) chosen by the user, maps it to the
  E6 model with per-item prices, tax, and shipment charges, and imports it idempotently.
  Session-based Amazon sync is not in this epic.
- **E8 Categorizer and rules store (child 5).** Precedence: manual correction, then learned rule,
  then date rules (E5), then the LLM. Corrections become learned rules automatically and are
  listed and deletable. LLM decisions are cached by normalized description, merchant, and
  category-definition version. The LLM is the most capable Claude model available through the
  official `anthropic` SDK (the model identifier is a setting with a researched default), the API
  key comes from the credential store, and token usage and cost are recorded and shown. The LLM
  always assigns the best existing category and flags only low-confidence items (threshold is a
  setting). Transfers and income are never sent; a refund takes the category of the returned
  item. Every review decision in the first batches is visible; auto-approval is a later setting.
- **E9 Splits and review (child 6).** One split per category and Quicken tag combination with the
  item names in the memo, and a setting for one split per item. Item tax is applied as listed and
  the residual is allocated pro rata over taxable items; non-tax fees are allocated like tax, and
  tips go to the largest-share category; bottle deposits stay with their item. The split amounts
  sum exactly to the transaction amount with a deterministic residual-cent rule. Splits are stored
  and are not exported in this epic. The review screen shows one row per transaction, expandable
  to splits and items, flagged items first, an approve-all-unflagged action, and per-item category
  edits that record manual corrections (E8).
- **E10 Session sync and receipts (child 7).** Target and Walmart sync runs in a persistent
  Electron session per retailer, on demand and at application start. The Electron main process
  captures the retailer's order-history responses inside the user's own logged-in session and
  hands raw payloads to the sidecar, where Python adapters parse them into the E6 model. A login
  challenge pauses that retailer and shows the retailer page to the user; it is never bypassed.
  Receipt input accepts pasted text or a PDF (text extraction), parsed with a lossless line parse,
  quantity detection that must reconcile the stated subtotal exactly, and tax and fee
  reconciliation; an unreconciled receipt is flagged, not guessed.
- **E11 Probe view and grocery baseline (child 8).** The Probe view exposes exactly the function
  of `python -m quicken_helper.legacy.qdx_probe` (inputs `--qdx`, `--data_model`, `--out`; the
  same report). Grocery analysis runs automatically on `Food: Groceries` items (setting to turn
  it off): necessary or discretionary classification from editable lists, then LLM judgment with
  a source tag; baseline price from a local override table, then public sources chosen by
  research, then the price paid marked estimated; never a prompt. Necessary spend at baseline is
  min(actual, quantity times baseline); premium is charged only above baseline; the three buckets
  sum exactly to the grocery pre-tax subtotal. Buckets appear only in an in-app report; Quicken
  receives `Food: Groceries`.
- **E12 Sidecar protocol.** Each child that exposes behavior to the desktop adds methods under
  `contracts/sidecar-protocol/v1/` with schemas, examples, and contract tests on both sides.
  Additions are additive: no existing method changes, `protocol_version` stays `1.0`, and the
  handshake `methods` list grows. Long-running work uses `TaskRunner` with progress and
  cancellation as today.
- **E14 Desktop views.** Child 3 adds an Orders view under `desktop/renderer/orders/` that lists
  orders and their match status and holds a source registry (`desktop/renderer/orders/sources.ts`)
  of source panels. Child 4 registers the Amazon export import panel and child 7 registers the
  Target, Walmart, and receipt panels, each in its own component files plus one registry entry.
  Child 6 adds the review view under `desktop/renderer/review/`, child 2 a categories and family
  profile settings panel under `desktop/renderer/settings/`, child 5 the learned-rules list and
  cost display, and child 8 the Probe view and the grocery report. Each view follows the existing
  renderer, preload, and layer rules of `CLAUDE.md` (D6 and D7 of the gui-modernization epic).
- **E13 Dependencies.** New runtime dependencies expected: `sqlalchemy`, `psycopg`, `keyring`
  (child 1), `anthropic` (child 5), and a PDF text extractor (child 7). Each child states its new
  dependencies and reasons in its pull request body.

## Fast Mode

The owner directed on 2026-12-03 that this epic be planned in fast mode ("Please plan this epic
in fast mode"). The manifest records `fast_mode: true` and `child_ci: integration_only`: children
open no pull request, run no per-child CI, merge directly into the integration branch on local
final-QC evidence and a concurrent review, and every child acceptance criterion that depends on
CI is pending integration CI. The integration pull request into `main` still requires a green
`CI` run. Children prepared before the directive arrived were revised for fast mode before fan-in.

## Execution Instructions

- **Review templates.** Each plan's final self-review task walks the templates under
  `.dev/templates/policy_audit/`, which do not exist in this repository. Stage the policy-audit,
  code-review, and feature-audit templates (for example under the issue's `SCRATCH/templates/`)
  before the first child executes, or the self-review task blocks.
- **Test base names.** Plans #64, #66, and #68 name test files with the same base names (for
  example `tests/orders/test_repository.py` and `tests/orders/matching/test_service.py`); the
  later child renames its files at Phase 0 when the earlier child has merged, as the #66 plan
  states, because pytest base names must be unique.
- **Model policy.** `fable_policy` is `available`, the value in `config/orchestration-routing.json`.
  Routing receipts written before the resume of 2026-12-03 in #65 and #66 record `disabled`.
- **Attribution.** Some preparation commits carry a `Co-Authored-By` trailer naming the session
  model in use at the time; no commit carries a session link.

## Decomposition and Rationale

| # | issue | feature_folder | depends_on | wave | complexity | rationale |
|---|---|---|---|---|---|---|
| 1 | #63 | 0063-storage-settings-foundation | none | 0 | C3 | Dual-engine storage contract, migrations, and credential handling consumed by every child. |
| 2 | #67 | 0067-category-configuration | #63 | 1 | C3 | Versioned configuration contract and date-rule engine with ordering invariants. |
| 3 | #64 | 0064-order-model-matcher | #63 | 1 | C3 | Order model and adapter interface consumed by children 4 to 7; matching invariants. |
| 4 | #65 | 0065-amazon-export-adapter | #63, #64 | 2 | C2 | One adapter over the established order model and storage. |
| 5 | #66 | 0066-llm-categorizer-rules | #67, #64 | 2 | C4 | Model-affecting classifier logic, precedence, caching, cost, and API-key handling. |
| 6 | #68 | 0068-split-builder-review-screen | #64, #66 | 3 | C3 | Exact allocation invariants plus a stateful review view across Python and TypeScript. |
| 7 | #69 | 0069-target-walmart-sync-receipts | #64 | 2 | C4 | Session-based sync in Electron with login-challenge handling and receipt reconciliation. |
| 8 | #70 | 0070-probe-view-grocery-baseline | #66 | 3 | C3 | Probe view parity plus a grocery analysis that uses the categorizer and public price data. |

Edges are contract edges. The owner-stated order (2, 3, and 4 after 1; 5 after 2 and 3; 6 after 3
and 5; 7 after 3; 8 after 5) is kept, with one planner-added edge: child 4 also depends on child 3,
because the Amazon adapter implements `OrderSourceAdapter` and produces the E6 model that child 3
defines. The edge does not lengthen the critical path (four waves either way).

## Planned Waves

- Wave 0: #63 0063-storage-settings-foundation
- Wave 1: #64 0064-order-model-matcher, #67 0067-category-configuration
- Wave 2: #65 0065-amazon-export-adapter, #66 0066-llm-categorizer-rules, #69 0069-target-walmart-sync-receipts
- Wave 3: #68 0068-split-builder-review-screen, #70 0070-probe-view-grocery-baseline

## Held Child 9: Return Route to Quicken

Export of the approved splits back to Quicken through QIF (default route: export from Quicken,
enrich, replace the originals), with UI automation of Quicken as the fallback if replace proves
unsafe. Held until the owner's QIF split-import test result is available; tracked in
`.dev/potential/2026-12-03-quicken-return-route.md`.
