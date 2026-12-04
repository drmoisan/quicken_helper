# probe-view-grocery-baseline (Issue #70)

- Date captured: 2026-12-03
- Author: repository owner
- Status: Promoted -> .dev/active/0070-probe-view-grocery-baseline/ (Issue #70)
- Epic: #62 (all-in-one-helper), integration branch epic/all-in-one-helper-integration

- Issue: #70
- Issue URL: https://github.com/drmoisan/quicken_helper/issues/70
- Last Updated: 2026-12-03
- Work Mode: full-feature

## Problem / Why

The QDX probe is the only remaining command-line function (`python -m quicken_helper.legacy.qdx_probe`, inputs `--qdx`, `--data_model`, `--out`) and has no desktop view, so the desktop application does not cover every existing function. Grocery purchases categorized `Food: Groceries` are a single bucket: the owner cannot see how much of grocery spend was necessary at a baseline price, how much was premium paid above that baseline, and how much was discretionary. This is child 8 of epic #62 (decisions E11, E12, E14).

## Proposed Behavior

1. Probe view: a desktop view with exactly the function of the QDX probe CLI (the same three inputs and the same report), nothing more. The sidecar runs the existing probe functions as a long-running task (refactored into a callable entry point only if needed, CLI behavior unchanged); the view uses the existing preload file-dialog bridge.
2. Grocery analysis (`quicken_helper/grocery/`) runs automatically on items categorized `Food: Groceries`, with a setting to turn it off and no prompt:
   - Necessary or discretionary classification from an editable default list file shipped in the repository and copied to the user data directory; items on neither list are judged through the child 5 LLM client wrapper and tagged `List` or `Judgment`; a user correction updates the lists. Bottle deposits inherit the classification of the preceding grocery item; organic items map to the conventional equivalent; premium brands map to the necessary equivalent.
   - Baseline price per unit: a local override table in the user data directory, then public sources chosen by research, then the price paid marked estimated.
   - Buckets: necessary spend at baseline = min(actual spend, quantity times baseline price); premium paid = (actual price minus baseline price) times quantity only when actual exceeds baseline; discretionary spend = pre-tax spend of discretionary items. The three buckets sum exactly to the grocery pre-tax subtotal; a mismatch is a surfaced error. Results are stored through E2 migrations.
3. The buckets appear only in an in-app grocery report view; Quicken keeps `Food: Groceries`.
4. Additive sidecar methods (protocol_version stays 1.0): probe run (task), grocery analysis run and report, list edit, override-table status.

## Acceptance Criteria (early draft)

- [ ] The Probe view accepts the QDX path, the data-model path, and the output path and produces the same report as the CLI; the CLI behavior is unchanged.
- [ ] Grocery items are classified necessary or discretionary from the editable lists, with LLM judgment for unlisted items, and each classification carries a `List` or `Judgment` source tag.
- [ ] Baseline price resolution follows override table, then public source, then price paid marked estimated.
- [ ] The three buckets sum exactly to the grocery pre-tax subtotal in exact `Decimal`; a mismatch is surfaced as an error; a property-based test covers the invariant.
- [ ] The grocery report view shows the buckets; no bucket is exported to Quicken.
- [ ] The new sidecar methods have schemas, examples, and contract tests on both sides, and `protocol_version` stays `1.0`.

## Constraints & Risks

- Public repository: the override table and all real prices stay in the user data directory; tests use synthetic tables only.
- Depends on child 5 (LLM client wrapper, classification-request builder, cost recording) and transitively on children 1 to 3.
- Public price sources may require keys; any key is stored in the credential store.

## Test Conditions to Consider

- [ ] Unit coverage of classification, baseline resolution, and bucket arithmetic
- [ ] Property-based tests (`hypothesis`) for the bucket-sum invariant
- [ ] Sidecar contract tests on the Python and TypeScript sides

## Next Step

- [ ] Promote to GitHub issue (feature request template)
- [ ] Create `.dev/active/probe-view-grocery-baseline/` folder from the template
