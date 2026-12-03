---
name: unregistered-module-exec-dataclass
description: Executing quicken_helper modules via module_from_spec without sys.modules registration fails for dataclass modules (data_session) on Python 3.13
metadata:
  type: project
---

Fresh execution of a module body with `importlib.util.module_from_spec` + `exec_module`, without putting the object in `sys.modules`, raises `AttributeError: 'NoneType' object has no attribute '__dict__'` in `dataclasses._is_type` for `quicken_helper.controllers.data_session` (string annotations under `from __future__ import annotations`). Registering the fresh object only for the duration of its own execution and restoring the previous entry fixes it for all 78 package modules (verified 2026-12-02, issue #30 preflight).

**Why:** research for issue #30 claimed the dataclasses lookup was guarded; it is not on Python 3.13.
**How to apply:** at preflight, treat any "never inserted into sys.modules" import-execution test design as unworkable for this package; run a scratch probe before accepting it.
