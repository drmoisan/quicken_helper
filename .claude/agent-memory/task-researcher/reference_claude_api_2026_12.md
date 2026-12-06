---
name: claude-api-facts-2026-12
description: Claude API facts verified 2026-12-03 for the epic #62 categorizer; forced tool_choice is rejected on current top models, use output_config.format
metadata:
  type: reference
---

Verified 2026-12-03 on platform.claude.com docs (models overview, pricing, define-tools, structured-outputs, api/errors):

- Most capable generally available model: `claude-fable-5-2` ($8 in / $40 out per MTok); Mythos 5.2 is limited availability.
- `tool_choice` `any`/`tool` returns 400 on Fable 5.2, Opus 5.5, Sonnet 5.5; use `output_config.format` (json_schema) instead.
- Fable 5.2 / Opus 5.5 thinking is always on; omit temperature/top_p/top_k; control with `output_config.effort`.
- `anthropic` 2.16.0 (2026-12-01) uses `httpx2`, not `httpx`.

**How to apply:** re-verify prices and model IDs before reuse (child 8 grocery judgment reuses the child 5 client); research file `.dev/active/0066-llm-categorizer-rules/research/` holds the full citations. Related: [[project_researcher_no_clock]].
