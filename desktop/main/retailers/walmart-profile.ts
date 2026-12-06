/**
 * The Walmart retailer profile. The URLs, patterns, and rule shapes are implementation-time
 * assumptions that cannot be verified in development or CI (spec D5, risk K1); a wrong
 * value ends a sync in `error(no_expected_payload)` or `error(unknown_shape)`. The rule
 * identifiers equal those of `quicken_helper/orders/adapters/walmart/keys.py`.
 */
import {
  readIdentifiersFromJsonList,
  type RetailerProfile,
} from "./retailer-profile";

/** The Walmart sync profile. */
export const WALMART_PROFILE: RetailerProfile = {
  retailer: "walmart",
  partition: "persist:retailer-walmart",
  hosts: ["www.walmart.com"],
  startUrl: "https://www.walmart.com/orders",
  detailUrlTemplate: "https://www.walmart.com/orders/{orderId}",
  identifierRule: "order_list",
  readOrderIdentifiers: (body) =>
    readIdentifiersFromJsonList(body, "orders", "orderId"),
  captureRules: [
    {
      id: "order_list",
      kind: "json",
      host: "www.walmart.com",
      pathPattern: /^\/orchestra\/home\/graphql\/getOrderHistory$/,
    },
    {
      id: "order_document",
      kind: "html",
      host: "www.walmart.com",
      pathPattern: /^\/orders\/[A-Za-z0-9-]+$/,
    },
  ],
  loginPathPatterns: [/^\/account\/login(?:\/|$)/],
  challengePathPatterns: [/^\/blocked(?:\/|$)/, /^\/challenge(?:\/|$)/],
  orderHistoryPathPatterns: [/^\/orders(?:\/|$)/],
};
