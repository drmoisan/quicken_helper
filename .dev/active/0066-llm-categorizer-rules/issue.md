# llm-categorizer-rules (Issue #66)

- Date captured: 2026-12-03
- Author: repository owner
- Status: Promoted -> .dev/active/0066-llm-categorizer-rules/ (Issue #66)
- Epic: #62 (all-in-one-helper), integration branch epic/all-in-one-helper-integration

- Issue: #66
- Issue URL: https://github.com/drmoisan/quicken_helper/issues/66
- Last Updated: 2026-12-03
- Work Mode: full-feature

## Problem / Why

Retailer orders matched to Quicken transactions (epic decision E6) carry itemized descriptions, but nothing assigns each item a category from the owner's category definition (E4). Manual categorization of multi-category merchant purchases is slow and inconsistent. Child 5 of epic #62 adds an automated categorizer that applies manual corrections, learned rules, the date rules (E5), and finally the Claude API, while keeping personal data out of every request.

## Proposed Behavior

- A categorization pipeline in `quicken_helper/categorization/` with the precedence manual correction, then learned rule, then date rules (E5), then the LLM (E8).
- The LLM returns, per item, the best existing category from the active category definition, a confidence, the targeted child label or none, an event-hosting-candidate flag, and a short rationale; the date rules then apply to those attributes. It never invents a category and never defaults to "Other"; only low-confidence items (threshold is a setting) and date-rule review items are flagged.
- The LLM request holds only item descriptions, merchant names, the category definition, and per child an anonymous label, age at purchase, and gender. Transfers and income are never sent; a refund takes the category of its returned item through the E6 link and is not sent.
- An LLM client wrapper over the official `anthropic` SDK behind an interface with a fake for tests; model identifier and price table are settings with researched defaults; structured output and prompt caching of the category definition; documented batching, rate-limit, and retry behavior; the API key comes from the credential store (E3), and a missing key yields a clear status.
- A decision cache keyed by normalized description, merchant, and category-definition version; learned rules created automatically from manual corrections, listable and deletable; token usage and cost recorded per run and in total; storage tables through E2 migrations.
- Additive sidecar methods (E12) for categorize run, per-transaction results, record correction, learned-rule list and delete, and cost summary; a renderer learned-rules list and cost display (E14).
- A reusable client wrapper and classification-request builder for child 8 (grocery judgment).

## Acceptance Criteria (early draft)

- [ ] Precedence manual correction, learned rule, date rules, LLM is implemented and tested.
- [ ] A test inspects the serialized LLM request and fails on any field outside the permitted set.
- [ ] Transfers and income are never sent; refunds inherit the returned item's category.
- [ ] Model identifier and price table are settings with researched defaults; a missing API key yields a status, not a crash.
- [ ] Cache invalidates on a category-definition version change; corrections become learned rules that can be listed and deleted.
- [ ] Token usage and cost are recorded per run and in total and exposed through the sidecar.
- [ ] Sidecar methods are additive with schemas, examples, and contract tests on both sides; `protocol_version` stays `1.0`.
- [ ] Renderer shows the learned-rules list and cost display.

## Constraints & Risks

- Owner privacy rule: public repository, synthetic data only; the LLM data boundary is binding.
- Exact decimal arithmetic for cost and amounts.
- No network in unit tests; the SDK is reached only through the client interface.
- New runtime dependency: `anthropic` (E13).

## Test Conditions to Consider

- [ ] Unit coverage of precedence, cache invalidation, learned rules, cost computation, and the request data boundary
- [ ] Contract tests for the new sidecar methods on the Python and TypeScript sides
- [ ] Fake LLM client scenarios: low confidence, missing key, rate limit, retry exhaustion

## Next Step

- [ ] Promote to GitHub issue (feature request template)
- [ ] Create `.dev/active/llm-categorizer-rules/` folder from the template
