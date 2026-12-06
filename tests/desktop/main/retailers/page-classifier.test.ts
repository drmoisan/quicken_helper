import {
  classifyPage,
  type PageSignals,
} from "../../../../desktop/main/retailers/page-classifier";
import type { PageKind } from "../../../../desktop/shared/retailer-sync/sync-state";
import {
  SYNTHETIC_HOST,
  syntheticProfile,
} from "../../support/synthetic-retailer-profile";

const base = `https://${SYNTHETIC_HOST}`;

/** Build page signals with defaults for the statuses. */
function signals(
  url: string,
  documentStatus: number | null = 200,
  captureStatuses: readonly number[] = [],
): PageSignals {
  return { url, documentStatus, captureStatuses };
}

describe("classifyPage", () => {
  it.each<[string, PageSignals, PageKind]>([
    ["challenge path", signals(`${base}/challenge`), "challenge"],
    ["document status 403", signals(`${base}/account`, 403), "challenge"],
    ["document status 429", signals(`${base}/account`, 429), "challenge"],
    ["capture status 429", signals(`${base}/orders`, 200, [429]), "challenge"],
    ["login path", signals(`${base}/login`), "login"],
    ["capture status 401", signals(`${base}/orders`, 200, [401]), "login"],
    ["order history path", signals(`${base}/orders?page=2`), "order_history"],
    ["allowlisted host with no pattern", signals(`${base}/help`), "unknown"],
    ["foreign host", signals("https://other.invalid/orders"), "unknown"],
    ["unparseable URL", signals("not a url", null), "unknown"],
  ])("classifies each signal (%s)", (_name, input, expected) => {
    // Arrange
    const profile = syntheticProfile();

    // Act
    const kind = classifyPage(input, profile);

    // Assert
    expect(kind).toBe(expected);
  });

  it("challenge wins over login", () => {
    // Arrange: a login path with a challenge status, and a challenge path with a 401.
    const profile = syntheticProfile();
    const inputs = [
      signals(`${base}/login`, 403),
      signals(`${base}/challenge`, 200, [401]),
    ];

    // Act
    const kinds = inputs.map((input) => classifyPage(input, profile));

    // Assert
    expect(kinds).toEqual(["challenge", "challenge"]);
  });

  it("login wins over order history", () => {
    // Arrange: an order-history path with a 401 capture.
    const profile = syntheticProfile({
      loginPathPatterns: [/^\/orders\/signin$/],
    });
    const inputs = [
      signals(`${base}/orders`, 200, [401]),
      signals(`${base}/orders/signin`),
    ];

    // Act
    const kinds = inputs.map((input) => classifyPage(input, profile));

    // Assert
    expect(kinds).toEqual(["login", "login"]);
  });
});
