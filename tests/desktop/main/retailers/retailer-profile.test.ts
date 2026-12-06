import {
  fillTemplate,
  mimeTypeOfKind,
  readIdentifiersFromJsonList,
  validateProfile,
} from "../../../../desktop/main/retailers/retailer-profile";
import { TARGET_PROFILE } from "../../../../desktop/main/retailers/target-profile";
import { WALMART_PROFILE } from "../../../../desktop/main/retailers/walmart-profile";
import {
  SYNTHETIC_HOST,
  syntheticProfile,
} from "../../support/synthetic-retailer-profile";

describe("retailer-profile", () => {
  it("both profiles pass validation", () => {
    // Arrange
    const profiles = [TARGET_PROFILE, WALMART_PROFILE, syntheticProfile()];

    // Act
    const problems = profiles.map(validateProfile);

    // Assert
    expect(problems).toEqual([[], [], []]);
  });

  it("profiles name their partitions", () => {
    // Arrange and Act
    const partitions = [TARGET_PROFILE, WALMART_PROFILE].map((profile) => [
      profile.retailer,
      profile.partition,
    ]);

    // Assert
    expect(partitions).toEqual([
      ["target", "persist:retailer-target"],
      ["walmart", "persist:retailer-walmart"],
    ]);
  });

  it("validation rejects a non-https or foreign-host template", () => {
    // Arrange
    const invalid = [
      syntheticProfile({ startUrl: `http://${SYNTHETIC_HOST}/orders` }),
      syntheticProfile({ startUrl: "https://other.invalid/orders" }),
      syntheticProfile({
        detailUrlTemplate: "https://other.invalid/orders/{orderId}",
      }),
      syntheticProfile({
        detailUrlTemplate: `https://${SYNTHETIC_HOST}/orders/fixed`,
      }),
      syntheticProfile({
        captureRules: [
          {
            id: "order_history",
            kind: "json",
            host: "other.invalid",
            pathPattern: /^\/v1$/,
          },
        ],
      }),
      syntheticProfile({ startUrl: "not a url" }),
    ];

    // Act
    const problemCounts = invalid.map(
      (profile) => validateProfile(profile).length,
    );

    // Assert
    expect(problemCounts).toEqual([1, 1, 1, 1, 1, 1]);
    expect(
      validateProfile(syntheticProfile({ detailUrlTemplate: null })),
    ).toEqual([]);
  });

  it("fillTemplate rejects an invalid identifier", () => {
    // Arrange
    const template = `https://${SYNTHETIC_HOST}/orders/{orderId}`;
    const invalid = [
      "",
      "SYN/ORDER",
      "SYN-ORDER-0001?x=1",
      "A".repeat(65),
      "../admin",
      "SYN ORDER",
    ];

    // Act
    const accepted = fillTemplate(template, "SYN-ORDER-0001");
    const longest = fillTemplate(template, "A".repeat(64));
    const rejected = invalid.map((value) => fillTemplate(template, value));

    // Assert
    expect(accepted).toBe(`https://${SYNTHETIC_HOST}/orders/SYN-ORDER-0001`);
    expect(longest).not.toBeNull();
    expect(rejected.every((value) => value === null)).toBe(true);
  });

  it("reads string identifiers from a JSON order list only", () => {
    // Arrange
    const bodies = [
      JSON.stringify({
        orders: [{ order_number: "SYN-ORDER-0001" }, { order_number: 7 }, "x"],
      }),
      "not json",
      "[1, 2]",
      JSON.stringify({ orders: "none" }),
    ];

    // Act
    const results = bodies.map((body) =>
      readIdentifiersFromJsonList(body, "orders", "order_number"),
    );

    // Assert
    expect(results).toEqual([["SYN-ORDER-0001"], [], [], []]);
    expect(TARGET_PROFILE.readOrderIdentifiers(bodies[0] ?? "")).toEqual([
      "SYN-ORDER-0001",
    ]);
    expect(
      WALMART_PROFILE.readOrderIdentifiers(
        JSON.stringify({ orders: [{ orderId: "SYN-ORDER-0002" }] }),
      ),
    ).toEqual(["SYN-ORDER-0002"]);
    expect([mimeTypeOfKind("json"), mimeTypeOfKind("html")]).toEqual([
      "application/json",
      "text/html",
    ]);
  });
});
