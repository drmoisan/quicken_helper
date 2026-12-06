---
name: project-destination-harness-gaps
description: quicken_helper is a harness push-down destination missing scripts/ (no Python validator CLI, no PoshQC) and harness CI; review coverage hook reads artifacts/python/lcov.info
metadata:
  type: project
---

quicken_helper receives the orchestration harness by push-down (Claude packs core, powershell, python; no CI pushed down). As of 2026-12-03 its `scripts/` tree holds only `scripts/privacy/` (privacy scanner, CI job `Privacy scan`), so skill references to `scripts/dev_tools/validate_orchestration_artifacts.py` and `scripts/powershell/PoshQC/` do not resolve here.

**Why:** Skills and the execution-environment brief describe the harness source repository; much of it does not apply to this destination.

**How to apply:** Verify every source-repo path or CI name before citing it in research for this repository. The review coverage hook reads Python coverage from `artifacts/python/lcov.info`, not coverage.json. Adding entries to `config/file-size-baseline.json` is a blocking review finding.
