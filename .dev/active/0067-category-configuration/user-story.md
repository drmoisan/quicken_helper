# `category-configuration` — User Story

- Issue: #67
- Owner: drmoisan
- Status: Draft
- Last Updated: 2026-12-03
- Spec: `.dev/active/0067-category-configuration/spec.md`

## Story Statement

- US-1: As the owner using Quicken, I want the application to ship and load my category definition and keep a working copy I can edit, so that categorization starts from my categories without setup.
- US-2: As the owner using Quicken, I want an invalid edit of the category definition rejected with precise issues while the last valid version stays active, so that a typing error never stops the application.
- US-3: As the owner using Quicken, I want a family profile with anonymous child labels kept only on my computer, so that birthday and Christmas purchases are categorized without personal data leaving the machine or entering the repository.
- US-4: As the categorizer (child 5), I want a pure date-rule engine that returns a category, a review flag, or no decision, so that birthday and Christmas rules are applied deterministically before any LLM call.
- US-5: As the categorizer (child 5), I want the active definition, its content-hash version, and an LLM projection of the profile through stable Python interfaces, so that prompts and the decision cache are keyed to the exact definition in use.
- US-6: As the owner using Quicken, I want a settings panel that shows the definition status, validation issues, version history, and a profile editor, so that I can check and correct the configuration without editing JSON by hand.

## Problem / Why

Epic #62 (all-in-one-helper) categorizes retailer order items with an LLM against the owner's category definition. The categorizer (child 5) needs a loaded, validated, and versioned category definition, a local family profile, and a deterministic date-rule engine for birthday and Christmas purchases. None of these exist today. The definition must be user-editable without breaking the application: an invalid edit must be rejected with a precise error while the previous valid version stays active.

## Personas & Scenarios

- Persona: the owner as a Quicken user.
  - Maintains a household category definition and will upload a revised version later.
  - Wants little manual interaction; uncertain results are flagged rather than prompted.
  - Requires that no personal data enters the public repository or reaches the LLM beyond label, age, and gender per child.
- Persona: the categorizer (child 5) as a consumer.
  - Imports `quicken_helper.categories` and needs fixed signatures, a version identifier for its cache, and a deterministic date-rule outcome.
- Scenario: the owner edits the working copy at `C:/Users/user/AppData/Roaming/quicken_helper/categories-definition.xml`, removes a category that a rule still references, and selects Reload in the settings panel. The panel shows the rejection, the `unresolved_reference` issue with its element path, and the unchanged active version. The owner corrects the file, reloads, and the new version appears at the top of the version list.
- Scenario: the owner adds `child-1` (gender `female`, invented birth date 2016-03-14) in the profile editor and saves. On a purchase dated 2025-03-05 targeted at `child-1`, the categorizer receives `Celebrations: Birthday` from the date-rule engine and sends the LLM only `{"label":"child-1","age":8,"gender":"female"}`.

## Acceptance Criteria

US-1: shipped and working definition

- [x] The shipped default loads with 82 categories, 18 groups, and zero issues, and matches the epic input by content hash (spec AC-1, AC-2).
- [x] On first run the shipped default is copied to the working copy in the user data directory and becomes active with source `working_copy` (spec AC-19).
- [x] The application builds the frozen sidecar with `--collect-data quicken_helper.categories` (spec AC-46).

US-2: keep-last-valid editing

- [x] Every validation code has a positive and a negative test with a precise element path and reason (spec AC-3 to AC-11).
- [x] An invalid reload is rejected and the previous valid version stays active; a fresh start with an invalid working copy falls back to history, then to the shipped default (spec AC-21 to AC-23).
- [x] Each distinct valid definition is recorded once in the version history by content hash, and the hash ignores line endings, BOM, and formatting (spec AC-14 to AC-17, AC-20).

US-3: local family profile

- [x] The profile is stored only at `<data_dir>/family-profile.json` and every profile field is validated with a precise path (spec AC-25 to AC-28).
- [ ] Tests use only `child-N` labels and invented dates, create no temporary files, and the privacy scanner stays green (spec AC-47, AC-48).

US-4: date-rule engine

- [x] Every E5 boundary in the spec boundary matrix produces its stated output, and every decision-table row is exercised (spec AC-31, AC-32).
- [x] Hypothesis properties P1 to P9 pass with derandomized settings and no example database (spec AC-33).
- [x] The engine is pure, and its only category names are the two date-rule target constants (spec AC-13, AC-34).

US-5: interfaces for the categorizer

- [x] `configuration.active.content_hash` identifies the definition version, and `project_for_llm` returns only label, age, and gender, omitting unborn children (spec AC-29, AC-30).
- [x] Child-1 dependencies are reached only through `quicken_helper/categories/binding.py`, and category services are built lazily on first use (spec AC-39, AC-40).

US-6: settings panel

- [x] The six `categories.*` sidecar methods are additive with `protocol_version` `1.0`, schemas, examples, and contract tests in Python and Jest (spec AC-35 to AC-38).
- [ ] The panel shows status, validation issues, and versions; reload rejections are shown with the unchanged active version; the profile editor validates before Save and reports server errors and busy state (spec AC-41 to AC-45).
- [ ] Every new or modified production file meets 85% line and 75% branch coverage, and the toolchains and CI pass (spec AC-49 to AC-51).

## Non-Goals

- No categorization, LLM call, or cache (child 5).
- No in-app XML editor.
- No change to `ci.yml`, `CLAUDE.md`, the preload layer, or the main process.
- No multi-child targeting in the date-rule engine.
