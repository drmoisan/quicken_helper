# `post-epic-cleanup` — User Story

- Issue: #58
- Owner: repository owner
- Status: Draft
- Last Updated: 2026-12-03
- Spec: `.dev/active/0058-post-epic-cleanup/spec.md`

## Story Statement

- As a Quicken user who merges a categorized spreadsheet into a bank QIF download, I want transfers between my accounts left unchanged by the merge and reported to me, so that importing the merged file does not turn a transfer into an expense or orphan its other half.
- As a Quicken user who maps spreadsheet categories to QIF categories, I want automatic matching never to map an ordinary category to a transfer account, so that a later merge does not create transfer lines from expense rows.
- As a Quicken user who exports QIF or CSV files, I want date text and tags written as they appear in my data, so that the imported file matches the source.
- As a maintainer, I want the recorded code and CI follow-ups closed, so that pipeline errors fail fast, the CI workflow text matches its behavior, and dependency changes are reviewed on pull requests.

## Problem / Why

The GUI modernization epic (issue 44) removed the Tk interface and left a set of small, recorded follow-ups from earlier features. One of them can damage data: the merge apply path copies a matched spreadsheet row's split categories onto a QIF transaction and has no protection for transfers, whose category is an account name in square brackets (for example `[Savings]`). Research confirmed by code read that a matched transfer is written as an ordinary split expense when the spreadsheet group has two or more rows, which turns the transfer into an expense and orphans its other half on import into Quicken. Category auto-match can also map a spreadsheet category such as `Savings` to the transfer name `[Savings]`.

## Personas & Scenarios

- Persona: Household finance user
  - Maintains bank accounts in Quicken for Windows or Mac and tracks spending detail in an Excel workbook.
  - Cares that imported data is correct; a damaged transfer requires manual repair in Quicken across two accounts.
  - Uses the desktop application (Merge and Convert views) and does not edit QIF text by hand.
  - Goal: merge spreadsheet detail into bank downloads without reviewing every transaction afterward. Frustration: silent changes that appear only after import.
- Persona: Maintainer
  - Develops and reviews changes to the application and its CI workflow.
  - Cares that review follow-ups are closed or recorded, that CI text describes CI behavior, and that new dependencies are reviewed.
- Scenario: Merge with a transfer in the bank download
  - The user loads a bank QIF file and a workbook in the Merge view and runs matching.
  - One matched bank transaction is a transfer to `[Savings]`, and its spreadsheet group has two rows.
  - The user saves the merged QIF file.
  - The transfer transaction is written unchanged; every other matched transaction receives its spreadsheet splits as before.
  - The status line reports `Skipped 1 transfer transactions (left unchanged).`, so the user knows which kind of transaction was not merged.
- Scenario: Category auto-match with a transfer name present
  - The user opens category matching; the QIF categories include `[Savings]` and the spreadsheet has a `Savings` category.
  - The user runs auto-match; `Savings` is not paired with `[Savings]`.
  - The user may still map it manually if that is the intent.
- Scenario: Export with tags and digit-only date text
  - The user exports transactions that carry tags to a Quicken CSV profile; the Tag (Windows) or Labels (Mac) column holds each tag.
  - A source date value held as digit-only text is written as that text, not converted to a 1900 date or rejected.

## Acceptance Criteria

- [x] A test shows that applying a matched spreadsheet group with splits overwrites a bracketed transfer category before the fix, and after the fix the transfer transaction keeps its category and splits.
- [x] Saving a merged QIF file reports the number of skipped transfer transactions in the `session.save` result, and the desktop Merge view status line shows it when it is greater than 0.
- [x] Non-transfer transactions are merged exactly as before the change.
- [x] Category auto-match does not pair a spreadsheet category with a bracketed transfer name; manual matching to a transfer name remains available.
- [x] Digit-only date text is written unchanged to QIF output, and CSV Tag and Labels columns hold the transaction's tag.
- [x] A pipeline step with an unknown role is rejected when it is created.
- [x] Each QIF follow-up and review follow-up is delivered with a test or recorded in the spec as dropped or deferred with a reason.
- [ ] The `CI` workflow passes `Workflow lint` with every action reference pinned to a commit SHA, and the dependency-review job is present or recorded as deferred according to the recorded dependency-graph check (checked after the pull-request CI run).
- [x] Coverage stays at or above 85% line and 75% branch for every new or modified production file, with no production file excluded from measurement.

## Non-Goals

- The missing `scripts/` validators; they belong to the harness source repository.
- Changing how split transactions are emitted by the model emitter (`L--Split--`); no production writer uses it.
- Consolidating test reporter doubles, and the other deferred follow-ups listed in the spec under Out of Scope.
- Any new product feature, a protocol version change, or per-split-line merging of transfer transactions.
