---
name: review-validator-format
description: Exact strings the installed MCP validator requires in policy-audit and feature-audit artifacts in this repository (heading case, per-language coverage line, numeric new-code coverage)
metadata:
  type: project
---

The installed `validate_orchestration_artifacts` validator is strict about two strings that the MCP templates do not spell the same way:

- feature-audit: the heading must be `## Acceptance Criteria Check-off` (lowercase "off"); the template's `## Acceptance Criteria Check-Off` fails.
- policy-audit: section 1.2.1 needs a bullet that starts `- Python (`.py`): Baseline: ...`; a bullet that starts `- Python: Baseline:` fails. The `Coverage Metrics by Language` table row label must also read `Python (`.py`)` (a row labelled `Python` failed with "missing per-language comparison line for Python" in the issue #24 review even with the correct bullet). Use `lines / branches` slash form in the bullet, as in the passing issue #22 audit.

- policy-audit: the same label rule applies to TypeScript: the table row must read `TypeScript (`.ts`)` exactly, matching the bullet `- TypeScript (`.ts`): Baseline: ...`. A row labelled `TypeScript (`.ts`, `.tsx`)` failed with "missing per-language comparison line" in the issue #58 review; mention `.tsx` in the Files Changed cell instead.

- policy-audit: when production files change, the `New Code Coverage` table cell and the 1.2.1 `New/changed-code coverage:` text need a percentage (for example `100% lines (192/192 added production lines covered)`); a count-only phrase such as `192 added lines, 0 uncovered` failed with "missing numeric new/changed-code coverage" in the issue #34 review.

Confirmed again in the issue #26, #30, and #32 reviews (2026-12-02): modelling the three artifacts on the issue #24 audits under `.dev/active/0024-ci-upgrade-and-dependabot/` passed all three validations on the first attempt. The issue #36 review (2026-12-03) modelled on the issue #34 audits (`.dev/active/0034-*/*.2026-12-03T00-34.md`) also passed first time. The issue #38 review (2026-12-03, `.dev/active/0038-*/*.2026-12-03T02-44.md`) modelled on #36 passed first time and is now the most recent good model; it shows the form for a new production file (new-file row in 1.2.1) and two AC sources (spec + user-story). The #40 audits (`.dev/active/0040-*/*.2026-12-03T03-59.md`) and the #42 audits (`.dev/active/0042-*/*.2026-12-03T05-49.md`, new files only, dependency-change section) also passed first time; #42 is now the most recent good model.

The issue #60 audits (`.dev/active/0060-privacy-guard/*.2026-12-03T16-48.md`), modelled on #58, passed first time. Useful in that review: `gh run view <run> --json jobs` gives per-step conclusions (`gh run view --job` has no `steps` field). A Bash call holding `gh pr view` together with other text containing "merge" (for example `merge-base`) was denied by the epic merge-gate hook, so run `gh pr view` as its own call. Since #60, self-check review records with `scripts.privacy.scan.scan_blob(path, bytes, ())` and print counts only.

- policy-audit: once a 1.2.1 bullet starts `- Python (`.py`): Baseline: ...` (even with zero changed Python files), it must also carry `Disposition: PASS.` and `Evidence: ...`; the issue #49 review (2026-12-03T11-37) failed on both until they were added. The #49 audits are a good model for a TS-only desktop child with a concurrent PR.

**Why:** both failures occurred in the issue #22 review on 2026-12-02 and cost a revalidation cycle.
**How to apply:** use these exact forms when writing review artifacts from the scratch template copies (the repository has no `.dev/templates/` and no `scripts/`, so only the MCP validator is available).
