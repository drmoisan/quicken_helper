# `llm-categorizer-rules` — User Story

- Issue: #66
- Owner: repository owner
- Status: Draft
- Last Updated: 2026-12-03T18-30
- Epic: #62 (all-in-one-helper), integration branch epic/all-in-one-helper-integration

## Story Statement

- As the household owner who keeps the family finances in Quicken, I want each item of a matched retailer order assigned the best category from my own category definition, so that multi-category purchases no longer sit in one category and I review only the items the categorizer is unsure about.
- As the household owner, I want my corrections to become rules that apply to the same item from the same merchant in later runs, and I want to see and delete those rules, so that I correct a decision once and keep control over what the categorizer learned.
- As the household owner, I want to see what each categorization run cost and the total cost so far, so that I can judge the expense of using the Claude API.
- As the household owner, I want no name, birth date, amount, account, order number, or purchase date sent to the Claude API, so that the family's personal data stays on my computer.

## Problem / Why

Retailer orders matched to Quicken transactions (epic decision E6) carry itemized descriptions, but nothing assigns each item a category from the owner's category definition (E4). Manual categorization of multi-category merchant purchases is slow and inconsistent. Child 5 of epic #62 adds an automated categorizer that applies manual corrections, learned rules, the date rules (E5), and finally the Claude API, while keeping personal data out of every request. The behavior and decisions are stated in `spec.md` of this folder.

## Personas & Scenarios

- Persona: Household owner
  - Maintains the household's Quicken file on a Windows computer and owns the category definition and the local family profile.
  - Cares about correct categories, exact amounts, and keeping personal data private.
  - Constraints: limited time for item-by-item categorization; uses the application on demand; pays for Claude API usage with a personal API key.
  - Frustrations: purchases from general merchants that mix groceries, household goods, and gifts land in one category; gift purchases near birthdays and holidays need date-dependent handling.
  - Motivation: categorize once, correct rarely, and see clearly what was decided and why.

- Scenario: First categorization run after an order sync
  - Trigger: the owner has synced orders and the matcher has paired them with Quicken transactions.
  - Steps: the owner starts categorization from the application. The categorizer skips transfers and income, gives each refund the category of its returned item, applies any earlier corrections and learned rules, and sends the remaining item descriptions with the merchant name, the category definition, and each child's anonymous label, age at purchase, and gender to the Claude API. Gift items near a child's birthday or Christmas are placed by the date rules.
  - Decisions: items with low confidence or a date-rule review outcome are flagged rather than guessed.
  - Outcome: every item has a category or a flag; the run's token usage and cost are recorded and shown.

- Scenario: Correcting an item
  - Trigger: the owner reviews a flagged item (synthetic example: "Building blocks set" from "Example Retailer") and disagrees with its category.
  - Steps: the owner records the correct category; the application stores the correction and creates a learned rule for that description and merchant.
  - Outcome: the next run applies the rule to the same item from the same merchant without a model request. The rule appears in the learned-rules list, where the owner can delete it.

- Scenario: No API key configured
  - Trigger: the owner has not yet stored a Claude API key.
  - Steps: the owner starts categorization.
  - Outcome: the run finishes with the status "API key missing". Corrections, learned rules, and cached decisions are still applied; remaining items are flagged. No dialog interrupts the owner.

## Acceptance Criteria

- [ ] When I run categorization, each eligible item of my matched orders receives a category from my active category definition or a review flag, and the categorizer never invents a category or falls back to a default category (spec D2, D5, D11).
- [ ] An item I corrected keeps my category in every later run, and the same description from the same merchant receives my category through a learned rule without a request to the Claude API (spec D5, D10).
- [ ] I can list my learned rules and delete any of them in the application, and a deleted rule no longer applies in later runs (spec D10, D14).
- [ ] Transfers and income are never sent to the Claude API, and a refund receives the category of the item it returns, or is flagged when that item has no category yet (spec D6).
- [ ] Gift items targeted at a child near that child's birthday or near Christmas are categorized or flagged by the date rules, which take precedence over the model's category (spec D5, E5).
- [ ] Only items with confidence below my configured threshold, date-rule review items, and items the model could not decide are flagged, and I can change the threshold in my settings (spec D11, `categorization.confidence_threshold`).
- [ ] Requests to the Claude API contain only item descriptions, merchant names, my category definition, and per child an anonymous label, age at purchase, and gender, and a test fails when any other field would be sent (spec D7).
- [ ] Without a stored API key, a rejected key, a reached spend limit, or an unavailable service, the run ends with a clear status, keeps the results already obtained, flags the remaining items, and never shows a prompt or crashes (spec D4, D8).
- [ ] The application shows the cost of each run and the total cost as exact decimal values, and shows a run as unpriced when its model has no price in my price table (spec D1, D14).
- [ ] The model identifier and its prices are settings I can change without a code change, with the researched defaults in place (spec D1).
- [ ] After I edit my category definition, earlier cached model decisions are not reused for the new version (spec D9).
- [ ] The categorization methods are available to the desktop application through the sidecar without changing any existing method, and the protocol version remains `1.0` (spec D12).

## Non-Goals

- Auto-approval of categorized items (a later E8 setting).
- The review screen, the run action in the desktop view, per-item edit controls, and split building (child 6, E9).
- Grocery necessary or discretionary analysis (child 8, E11); this child provides the reusable client and request builder only.
- The Message Batches API and any categorizer-level retry loop.
- Export of categories or splits to Quicken (held child 9).
- Sending any personal field beyond the permitted set, including purchase dates and amounts.
