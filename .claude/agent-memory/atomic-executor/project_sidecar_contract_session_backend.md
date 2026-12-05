---
name: sidecar-contract-session-backend
description: test_sidecar_contract Session seeds an orders backend with no injected factory; any change that drops SidecarState.orders_backend makes it rebuild from real storage
metadata:
  type: project
---

`tests/sidecar/test_sidecar_contract.py` `Session.__init__` puts an in-memory backend in `SidecarState(orders_backend=...)` but leaves `SidecarServices.orders_backend` at the production default, and `drive_all_methods` sends `settings.update` before the `orders.*` calls.

**Why:** in #64 remediation cycle 1, dropping the backend after `settings.update` made `test_dispatcher_messages_validate` fail and rebuild through `default_foundation()` (the host's real data-directory storage). The plan named that test "unchanged" and excluded the file from its allowed set, so the run stopped at [P1-T4].

**How to apply:** at preflight, when a plan changes when `SidecarState` caches or drops state, search `tests/sidecar/` for `orders_backend=` states that have no matching factory in `SidecarServices`. Return the contract test as a substantive defect when the plan leaves it out of the file set.
