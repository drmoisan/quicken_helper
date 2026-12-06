/**
 * The Target retailer profile. The URLs, patterns, and rule shapes are implementation-time
 * assumptions that cannot be verified in development or CI (spec D5, risk K1); a wrong
 * value ends a sync in `error(no_expected_payload)` or `error(unknown_shape)`. The rule
 * identifiers equal those of `quicken_helper/orders/adapters/target/keys.py`.
 */
import {
  readIdentifiersFromJsonList,
  type RetailerProfile,
} from "./retailer-profile";

/** The Target sync profile. */
export const TARGET_PROFILE: RetailerProfile = {
  retailer: "target",
  partition: "persist:retailer-target",
  hosts: ["www.target.com", "api.target.com"],
  startUrl: "https://www.target.com/orders",
  detailUrlTemplate: "https://www.target.com/orders/{orderId}",
  identifierRule: "order_history",
  readOrderIdentifiers: (body) =>
    readIdentifiersFromJsonList(body, "orders", "order_number"),
  captureRules: [
    {
      id: "order_history",
      kind: "json",
      host: "api.target.com",
      pathPattern: /^\/guest_order_aggregations\/v1\/order_history$/,
    },
    {
      id: "order_detail",
      kind: "json",
      host: "api.target.com",
      pathPattern: /^\/guest_order_aggregations\/v1\/orders\/[A-Za-z0-9-]+$/,
    },
  ],
  loginPathPatterns: [/^\/login(?:\/|$)/, /^\/account\/signin(?:\/|$)/],
  challengePathPatterns: [/^\/challenge(?:\/|$)/, /^\/verify(?:\/|$)/],
  orderHistoryPathPatterns: [/^\/orders(?:\/|$)/],
};
