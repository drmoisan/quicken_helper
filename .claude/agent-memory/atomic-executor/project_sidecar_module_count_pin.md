---
name: sidecar-module-count-pin
description: test_sidecar_main.py pins the number of quicken_helper/sidecar/*.py files; any plan adding a sidecar module must update it
metadata:
  type: project
---

`tests/sidecar/test_sidecar_main.py::test_sidecar_modules_import_no_network_or_schema_module` asserts `len(files) == N` over `quicken_helper/sidecar/*.py` (17 on 2026-12-05). A new `handlers_*.py` or `payloads_*.py` breaks it unless the task names it as an updated disposition.

**Why:** found at the #68 preflight; planners search for handler-table and method-count pins but miss this file count.

**How to apply:** at preflight of any plan that adds a sidecar module, check this test is listed with its new count. Related: [[storage-catalog-registration]] (catalog provider tuple pin), and a new function in a 100% file such as `context.py` needs a named test or the final `--compare` fails.
