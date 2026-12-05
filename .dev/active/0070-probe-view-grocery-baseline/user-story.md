# `probe-view-grocery-baseline` — User Story

- Issue: #70
- Epic: #62 (all-in-one-helper), child 8; decisions E11, E12, E14
- Owner: repository owner
- Status: Ready for planning
- Last Updated: 2026-12-03
- Spec: `.dev/active/0070-probe-view-grocery-baseline/spec.md`

## Story Statement

- As the household finance owner, I want to run the QDX probe from the desktop application with the same inputs and the same report as the command line, so that I no longer need a terminal for any existing function.
- As the household finance owner, I want grocery spend categorized `Food: Groceries` split into necessary spend at a baseline price, premium paid above that baseline, and discretionary spend, so that I can see what part of grocery spend was a choice.
- As the household finance owner, I want the analysis to run automatically, without prompts, and to mark uncertain results for review, so that it adds no manual work.
- As the household finance owner, I want to correct an item's classification once and have later analyses use the correction, so that the lists improve over time.
- As the household finance owner, I want my price overrides, lists, and keys kept on my machine, so that no personal data reaches the public repository and only item descriptions and merchant names reach the LLM.

## Problem / Why

The QDX probe is the only remaining command-line function (`python -m quicken_helper.legacy.qdx_probe`, inputs `--qdx`, `--data_model`, `--out`) and has no desktop view, so the desktop application does not cover every existing function. Grocery purchases categorized `Food: Groceries` are a single amount: the owner cannot see how much of grocery spend was necessary at a baseline price, how much was premium paid above that baseline, and how much was discretionary.

## Personas & Scenarios

- Persona: household finance owner
  - Maintains household records in Quicken for Windows and uses quicken_helper to export, match, and categorize transactions.
  - Cares about exact amounts, privacy of financial data, and low manual effort.
  - Constraints: Windows only; does not want blocking prompts; may not register for third-party API keys.
  - Goal: understand grocery spend without changing what Quicken records; frustration: one undivided grocery category.
- Scenario: probing a QDX file
  - The owner opens the Probe view, browses to a synthetic `sample.qdx`, optionally selects a QIF to compare, and types an output directory.
  - The owner starts the probe; a progress indicator appears; when it finishes, the report text is shown, followed by `Wrote report: ...`, `Artifacts dir: ...`, and `Saved <n> artifact(s).` when artifacts were written.
  - If the QDX path does not exist, the view shows an error naming the path and no task starts.
- Scenario: reviewing grocery spend
  - The owner opens the grocery report view. The view starts the grocery analysis, which processes only items not yet analyzed for the current list version.
  - Listed items are tagged `List`; unlisted items are judged by the LLM and tagged `Judgment`; a bottle deposit takes the classification of the item before it.
  - Necessary items are valued at a baseline from the owner's override table, else a BLS average price, else the price paid marked estimated.
  - The view shows the subtotal, necessary, premium, and discretionary totals, and transaction rows that expand to items. A transaction whose buckets do not sum to its subtotal is shown as an error.
  - The owner changes one item from discretionary to necessary; the list file in the user data directory is updated and the next analysis tags that description `List`.
- Scenario: analysis turned off
  - The owner sets `grocery.analysis_enabled` to `false`; opening the report view runs no analysis and the view states that analysis is turned off.

## Acceptance Criteria

- [x] The Probe view accepts a QDX path, an optional data-model path, and an optional output path through text fields with Browse buttons that use the existing `openFile` and `saveFile` bridge members.
- [x] The report text shown by the Probe view equals the report that `run_probe` produces for the same synthetic input, and the CLI tests in `tests/legacy/` pass unchanged.
- [x] When an output path is given, the Probe view also shows the CLI summary lines for the report path, the artifacts directory, and the saved-artifact count.
- [x] A QDX path that does not exist produces an inline error naming the path, and no task starts.
- [x] Opening the grocery report view starts `grocery.analysis.run` without any prompt.
- [x] Each analyzed grocery item shows a classification of necessary or discretionary and a source tag of `List` or `Judgment`.
- [x] A bottle deposit takes the classification of the preceding grocery item in the same order.
- [x] An organic item is classified as its conventional equivalent, and a premium-brand item is classified as its necessary equivalent.
- [x] Correcting an item's classification updates the list file in the user data directory, and the next analysis tags that description `List`.
- [x] Each necessary item shows its baseline source as override, BLS, or estimated, chosen in that order of precedence.
- [x] Pack sizes in descriptions are converted to the baseline unit, and an item whose size cannot be read is shown as estimated with a review flag.
- [x] Necessary spend at baseline is the lesser of actual spend and the baseline value, premium is charged only above the baseline, and discretionary spend is the pre-tax spend of discretionary items.
- [x] For each transaction and for the report, necessary, premium, and discretionary sum exactly to the grocery pre-tax subtotal, and a mismatch is shown as an error.
- [x] Turning off `grocery.analysis_enabled` stops all grocery analysis, and the report view states that analysis is turned off.
- [x] Only the item description and the merchant name are sent to the LLM for grocery judgment.
- [x] Bucket amounts are shown as exact decimal values, and no bucket is exported to Quicken; Quicken keeps `Food: Groceries`.
- [x] Override prices, the working list file, and any BLS key stay in the user data directory or the credential store, and the repository contains only synthetic examples.
- [x] The sidecar methods added for these views keep `protocol_version` at `1.0` and are covered by schemas, examples, and contract tests on the Python and TypeScript sides.

## Non-Goals

- No probe function beyond the CLI (no new report sections, no overwrite prompt, no directory picker, no change to `quicken_helper/legacy/qdx_probe.py`).
- No Kroger price source (recorded scope change); no required BLS API key.
- No export of grocery buckets to Quicken or QIF, and no change to the `Food: Groceries` category.
- No analysis of returned items or refunds, and no allocation of order-level discounts or fees to buckets.
- No automatic analysis trigger other than opening the grocery report view.
- No change to the preload bridge members or to existing sidecar methods.
