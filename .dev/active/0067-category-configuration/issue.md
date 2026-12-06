# category-configuration (Issue #67)

- Date captured: 2026-12-03
- Author: repository owner
- Status: Promoted -> .dev/active/0067-category-configuration/ (Issue #67)

- Issue: #67
- Issue URL: https://github.com/drmoisan/quicken_helper/issues/67
- Last Updated: 2026-12-03
- Work Mode: full-feature
- Epic: #62 (all-in-one-helper), integration branch epic/all-in-one-helper-integration

## Problem / Why

Epic #62 (all-in-one-helper) categorizes retailer order items with an LLM against the owner's category definition. The categorizer (child 5) needs a loaded, validated, and versioned category definition, a local family profile, and a deterministic date-rule engine for birthday and Christmas purchases. None of these exist today. The definition must be user-editable without breaking the application: an invalid edit must be rejected with a precise error while the previous valid version stays active. Child 2 of the epic implements decisions E4, E5, E12 (additive sidecar methods), and E14 (settings panel), and consumes E2 (storage interface, migrations registry, per-package repository class) and E3 (settings file, credential store) from child 1 (storage-settings-foundation).

## Proposed Behavior

1. A package `quicken_helper/categories/` that loads the category definition XML (root `MECECategories`, groups of `Category` elements with `name`, `description`, `rule`) and validates it: well-formed XML, unique category names, every category name prefixed by its group, and every `Group: Category` reference inside rule or description text resolves to an existing category. Validation errors name the element and the reason.
2. The shipped default is the owner-provided definition committed at `.dev/epics/all-in-one-helper/inputs/categories-definition.xml` (82 categories, no personal data), copied to a package data path. On first run it is copied to the working location in the user data directory. The working copy is user-editable and reloadable; an invalid edit is rejected and the previous valid version stays active.
3. Versioning: a content hash per definition and a stored version history, persisted through a storage migration registered under E2 and a repository class in the categories package.
4. A family profile: per child an anonymous label (for example `child-1`), gender, and birth date, plus a list of extra celebration dates. It is stored only in the user data directory and never committed. Age is computed at the purchase date. The LLM-facing projection exposes only label, age, and gender.
5. A pure date-rule engine implementing E5 exactly: inputs are the purchase date, the family profile, and the categorizer's item attributes (targeted child label or none, event-hosting candidate flag); the output is a category, a review flag, or no decision. Rule targets are `Celebrations: Birthday` and `Celebrations: Christmas`; validation reports when the active definition lacks them.
6. Additive sidecar methods (E12, `protocol_version` stays `1.0`): definition status and reload, validation result, version list, and family profile read and write, with schemas, examples, and contract tests on both sides.
7. A categories and family-profile settings panel under `desktop/renderer/settings/` (E14).

## Acceptance Criteria (early draft)

- [ ] The loader accepts the shipped default and reports 82 categories.
- [ ] Each validation rule (well-formed XML, unique names, group prefix, cross-reference resolution, missing date-rule targets) has a positive and a negative test with a precise error.
- [ ] An invalid working-copy edit is rejected and the previous valid version stays active.
- [ ] Each distinct valid definition is recorded once in the version history by content hash.
- [ ] The family profile is stored only in the user data directory; the LLM projection carries only label, age, and gender.
- [ ] The date-rule engine implements E5, with unit tests at every boundary (14 days, three weeks, Christmas Eve, Christmas Day, December and late-December birthdays, leap days, year rollover) and `hypothesis` property tests.
- [ ] The new sidecar methods are additive, keep `protocol_version` `1.0`, and have schemas, examples, and contract tests in Python and TypeScript.
- [ ] The settings panel under `desktop/renderer/settings/` shows definition status, validation result, versions, and the family profile editor.
- [ ] No category name is hard-coded except the two date-rule targets.
- [ ] Per-file coverage of new production files is at least 85% line and 75% branch; tests use only synthetic profiles and no temporary files.

## Constraints & Risks

- Depends on child 1 (storage-settings-foundation), prepared concurrently and not merged; the storage interface, migrations registry, settings file location, and credential store are consumed as stated in E2 and E3.
- The owner will upload a revised definition later, so no category name may be hard-coded beyond the date-rule targets.
- The shipped XML carries an `xml-stylesheet` processing instruction whose stylesheet does not exist.
- The family profile is personal data: it must never be committed, and tests use invented labels and dates only.

## Test Conditions to Consider

- [ ] Validation rules with in-memory XML strings.
- [ ] Date-rule boundaries and property-based invariants.
- [ ] Version history against in-memory SQLite.
- [ ] Sidecar contract tests in Python and Jest.

## Next Step

- [ ] Promote to GitHub issue (feature request template)
- [ ] Create `.dev/active/category-configuration/` folder from the template
