---
name: app-request-order-tests
description: App-level Jest tests of cross-view request order need a bridge that delivers answers one per act step; same-step answers hide the defect
metadata:
  type: project
---

An `App`-level Jest test of the request order between views (for example the sidecar busy rule, -32007) does not reproduce the order of the running application when `FakeQuickenHelperApi.invoke` resolves in the step that sent the request. A view whose chain is pure promises (Orders: `orders.list` then `orders.match.list`) then finishes before a view that needs a render between requests (Grocery Report), so a test of the defect passes on the defective code.

**Why:** In issue #70 remediation cycle 1 (P2-T2) the first version of `tests/desktop/renderer/app.startup-busy.test.tsx` passed on the reverted reducer. Queuing each answer and delivering one per `act` step, in arrival order, reproduced the reviewer's order and made the fail-before check fail as required.

**How to apply:** Decide the answer when `invoke` is called (arrival order), queue the resolver, and deliver one answer per `act` round until several rounds deliver nothing. Run the fail-before check against the earlier production file before recording the task check. `let` flags assigned inside an `act` callback trip `no-unnecessary-condition`; hold the flag in an object property.
