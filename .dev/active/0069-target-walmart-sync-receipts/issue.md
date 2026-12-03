# target-walmart-sync-receipts (Issue #69)

- Date captured: 2026-12-03
- Author: repository owner
- Status: Promoted -> .dev/active/0069-target-walmart-sync-receipts/ (Issue #69)

- Issue: #69
- Issue URL: https://github.com/drmoisan/quicken_helper/issues/69
- Last Updated: 2026-12-03
- Work Mode: full-feature
- Epic: #62 (all-in-one-helper), integration branch epic/all-in-one-helper-integration

## Problem / Why

Target and Walmart purchases appear in Quicken as single transactions with no item detail, so
multi-category purchases cannot be split or categorized. Neither retailer offers an order-history
export comparable to the Amazon archive, and paper or PDF receipts from other merchants carry item
detail that is currently typed by hand. Child 7 of epic #62 (all-in-one-helper) closes this gap
under decisions E10, E6, E12, E13, and E14 of the epic manifest.

## Proposed Behavior

- Session sync for Target and Walmart, on demand and at application start (no background
  service). The Electron main process owns one persistent session partition per retailer and a
  separate retailer window, shown when the user must log in or when the retailer presents a
  challenge (CAPTCHA, multi-factor, verification). A challenge pauses that retailer and shows the
  page to the user; it is never bypassed or automated.
- Order-history data is captured inside the user's own logged-in session, either from the page's
  own order-history network responses or from in-session requests to the same endpoints the page
  uses (decided by research). Raw payloads go to the sidecar, where Python adapters under
  `quicken_helper/orders/adapters/target/` and `quicken_helper/orders/adapters/walmart/` parse them
  into the E6 order model and import them through the child 3 import service from the sync start
  date (default 2025-01-01).
- Stored retailer passwords are off by default; when the user opts in per retailer, the credential
  store fills the login form only. Retailer windows receive no preload bridge, and the application
  renderer never receives retailer content.
- Receipt input under `quicken_helper/orders/adapters/receipts/`: pasted text or a PDF (text
  extraction through a maintained PDF library). Lossless numbered line parse; quantity detection
  from unambiguous pack and count markers, accepted only when it reconciles the stated item
  subtotal exactly; tax and fee reconciliation against the stated totals; bottle deposits stay
  separate lines; an unreconciled receipt or several reconciling interpretations are flagged for
  review. Merchant and date come from the receipt or a user-entered field.
- Additive sidecar methods (protocol_version stays 1.0) for captured-payload submission,
  per-retailer sync status, and receipt import (text or PDF bytes), with schemas, examples, and
  contract tests on both sides.
- Renderer panels for Target, Walmart, and receipts registered in
  `desktop/renderer/orders/sources.ts`, each in its own component files, showing per-retailer
  status (idle, syncing, login required, challenge shown, error).

## Acceptance Criteria (early draft)

- [ ] Target and Walmart sync runs on demand and at application start in one persistent session
  partition per retailer, with no background service.
- [ ] A login requirement or retailer challenge pauses that retailer, shows the retailer window to
  the user, and is never bypassed or automated.
- [ ] Captured order-history payloads are parsed by Python adapters into the E6 model and imported
  idempotently through the child 3 import service from the sync start date.
- [ ] Stored retailer passwords are off by default and, when enabled per retailer, only fill the
  login form; retailer windows have no preload bridge and the application renderer receives no
  retailer content.
- [ ] Receipt import accepts pasted text or PDF bytes, parses every line losslessly, accepts
  quantities only when they reconcile the stated subtotal exactly, reconciles tax and fees, keeps
  bottle deposits separate, and flags unreconciled or ambiguous receipts for review.
- [ ] Additive sidecar methods for payload submission, sync status, and receipt import carry
  schemas, examples, and contract tests on both sides; protocol_version stays 1.0.
- [ ] Target, Walmart, and receipt panels are registered in the Orders source registry and show
  per-retailer status.
- [ ] All fixtures are synthetic; no capture from a real account is committed.

## Constraints & Risks

- Retailer order-history endpoints are undocumented and may change; adapters must fail closed with
  a clear error rather than import partial data.
- Electron security rules of the existing shell (context isolation, sandbox, CSP, IPC allowlist)
  stay in force.
- The repository is public; fixtures, research, and evidence are fully synthetic.

## Test Conditions to Consider

- [ ] Unit coverage of payload parsers, receipt parser and reconciliation, and the sync state
  machine with fakes
- [ ] Contract tests for the new sidecar methods on both sides
- [ ] Renderer panel tests for each status

## Next Step

- [ ] Promote to GitHub issue (feature request template)
- [ ] Create `.dev/active/target-walmart-sync-receipts/` folder from the template
