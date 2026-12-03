---
name: review-validator-format
description: Exact strings the installed MCP validator requires in policy-audit and feature-audit artifacts in this repository (heading case, per-language coverage line, numeric new-code coverage)
metadata:
  type: project
---

The installed `validate_orchestration_artifacts` validator is strict about two strings that the MCP templates do not spell the same way:

- feature-audit: the heading must be `## Acceptance Criteria Check-off` (lowercase "off"); the template's `## Acceptance Criteria Check-Off` fails.
- policy-audit: section 1.2.1 needs a bullet that starts `- Python (`.py`): Baseline: ...`; a bullet that starts `- Python: Baseline:` fails. The `Coverage Metrics by Language` table row label must also read `Python (`.py`)` (a row labelled `Python` failed with "missing per-language comparison line for Python" in the issue #24 review even with the correct bullet). Use `lines / branches` slash form in the bullet, as in the passing issue #22 audit.

- policy-audit: when production files change, the `New Code Coverage` table cell and the 1.2.1 `New/changed-code coverage:` text need a percentage (for example `100% lines (192/192 added production lines covered)`); a count-only phrase such as `192 added lines, 0 uncovered` failed with "missing numeric new/changed-code coverage" in the issue #34 review.

Confirmed again in the issue #26, #30, and #32 reviews (2026-12-02): modelling the three artifacts on the issue #24 audits under `.dev/active/0024-ci-upgrade-and-dependabot/` passed all three validations on the first attempt. The issue #36 review (2026-12-03) modelled on the issue #34 audits (`.dev/active/0034-*/*.2026-12-03T00-34.md`) also passed first time. The issue #38 review (2026-12-03, `.dev/active/0038-*/*.2026-12-03T02-44.md`) modelled on #36 passed first time and is now the most recent good model; it shows the form for a new production file (new-file row in 1.2.1) and two AC sources (spec + user-story).

**Why:** both failures occurred in the issue #22 review on 2026-12-02 and cost a revalidation cycle.
**How to apply:** use these exact forms when writing review artifacts from the scratch template copies (the repository has no `.dev/templates/` and no `scripts/`, so only the MCP validator is available).
