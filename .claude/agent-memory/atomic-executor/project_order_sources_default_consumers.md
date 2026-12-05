---
name: order-sources-default-consumers
description: Adding entries to ORDER_SOURCES changes OrdersView default render; OrdersView, pairing, and App tests assert the empty registry or no API calls
metadata:
  type: project
---

`OrdersView` defaults `sources` to `ORDER_SOURCES`, and `renderOrders(api)` in `tests/desktop/renderer/orders/ordersViewFixtures.ts` passes no sources, so every OrdersView test (and `OrdersView.pairing.test.tsx`, and `app.test.tsx` `renders the Orders view inside the Merge provider`) renders the shipped panels. `renders the empty-registry text for the shipped list` fails once any entry ships; `does not list orders before the sidecar is ready` asserts `api.calls` is empty.

**Why:** #69 preflight (2026-12-05) returned this as a substantive defect: plan tasks adding sources named only `sources.test.ts`.

**How to apply:** at preflight of any child that registers an order source panel, require the task to name these tests and a disposition (for example `renderOrders` defaulting to `sources: []`).
