---
name: review-validator-format
description: Exact strings the installed MCP validator requires in policy-audit and feature-audit artifacts in this repository (heading case, per-language coverage line)
metadata:
  type: project
---

The installed `validate_orchestration_artifacts` validator is strict about two strings that the MCP templates do not spell the same way:

- feature-audit: the heading must be `## Acceptance Criteria Check-off` (lowercase "off"); the template's `## Acceptance Criteria Check-Off` fails.
- policy-audit: section 1.2.1 needs a bullet that starts `- Python (`.py`): Baseline: ...`; a bullet that starts `- Python: Baseline:` fails.

**Why:** both failures occurred in the issue #22 review on 2026-12-02 and cost a revalidation cycle.
**How to apply:** use these exact forms when writing review artifacts from the scratch template copies (the repository has no `.dev/templates/` and no `scripts/`, so only the MCP validator is available).
