import {
  readIdentifiersFromJsonList,
  type RetailerProfile,
} from "../../../desktop/main/retailers/retailer-profile";

/** The synthetic page host of the test profile (reserved `.example` name). */
export const SYNTHETIC_HOST = "shop.example";

/** The synthetic API host of the test profile. */
export const SYNTHETIC_API_HOST = "api.shop.example";

/**
 * A synthetic retailer profile for tests. Every host uses the reserved `.example` name;
 * no value names a real retailer.
 *
 * @param overrides Fields that replace the defaults.
 * @returns The profile.
 */
export function syntheticProfile(
  overrides: Partial<RetailerProfile> = {},
): RetailerProfile {
  return {
    retailer: "target",
    partition: "persist:retailer-synthetic",
    hosts: [SYNTHETIC_HOST, SYNTHETIC_API_HOST],
    startUrl: `https://${SYNTHETIC_HOST}/orders`,
    detailUrlTemplate: `https://${SYNTHETIC_HOST}/orders/{orderId}`,
    identifierRule: "order_history",
    readOrderIdentifiers: (body) =>
      readIdentifiersFromJsonList(body, "orders", "order_number"),
    captureRules: [
      {
        id: "order_history",
        kind: "json",
        host: SYNTHETIC_API_HOST,
        pathPattern: /^\/v1\/order_history$/,
      },
      {
        id: "order_document",
        kind: "html",
        host: SYNTHETIC_HOST,
        pathPattern: /^\/orders\/[A-Za-z0-9-]+$/,
      },
    ],
    loginPathPatterns: [/^\/login(?:\/|$)/],
    challengePathPatterns: [/^\/challenge(?:\/|$)/],
    orderHistoryPathPatterns: [/^\/orders(?:\/|$)/],
    ...overrides,
  };
}
