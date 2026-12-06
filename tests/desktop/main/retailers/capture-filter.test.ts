import {
  buildCapture,
  CaptureBuffer,
  CaptureLimitExceededError,
  MAX_BODY_CHARACTERS,
  MAX_CAPTURES,
  matchCaptureRule,
  type ResponseInfo,
} from "../../../../desktop/main/retailers/capture-filter";
import {
  SYNTHETIC_API_HOST,
  SYNTHETIC_HOST,
  syntheticProfile,
} from "../../support/synthetic-retailer-profile";

const historyUrl = `https://${SYNTHETIC_API_HOST}/v1/order_history`;

describe("capture-filter", () => {
  it("accepts only a response matching host, path, status, and MIME type", () => {
    // Arrange
    const profile = syntheticProfile();
    const accepted: ResponseInfo[] = [
      { url: historyUrl, status: 200, mimeType: "application/json" },
      {
        url: `${historyUrl}?page=2`,
        status: 200,
        mimeType: "application/json; charset=utf-8",
      },
      {
        url: `https://${SYNTHETIC_HOST}/orders/SYN-ORDER-0001`,
        status: 200,
        mimeType: "text/html",
      },
    ];
    const rejected: ResponseInfo[] = [
      { url: historyUrl, status: 404, mimeType: "application/json" },
      { url: historyUrl, status: 200, mimeType: "text/html" },
      {
        url: `https://other.invalid/v1/order_history`,
        status: 200,
        mimeType: "application/json",
      },
      {
        url: `https://${SYNTHETIC_API_HOST}/v1/profile`,
        status: 200,
        mimeType: "application/json",
      },
      {
        url: `http://${SYNTHETIC_API_HOST}/v1/order_history`,
        status: 200,
        mimeType: "application/json",
      },
      { url: "not a url", status: 200, mimeType: "application/json" },
    ];

    // Act
    const acceptedRules = accepted.map(
      (response) => matchCaptureRule(response, profile)?.id,
    );
    const rejectedRules = rejected.map((response) =>
      matchCaptureRule(response, profile),
    );

    // Assert
    expect(acceptedRules).toEqual([
      "order_history",
      "order_history",
      "order_document",
    ]);
    expect(rejectedRules.every((rule) => rule === null)).toBe(true);
  });

  it("envelope holds kind, rule, and body only", () => {
    // Arrange
    const rule = syntheticProfile().captureRules[0];
    if (rule === undefined) {
      throw new Error("The synthetic profile has no capture rule.");
    }

    // Act
    const envelope = buildCapture(rule, '{"orders": []}');

    // Assert
    expect(Object.keys(envelope).sort()).toEqual(["body", "kind", "rule"]);
    expect(envelope).toEqual({
      kind: "json",
      rule: "order_history",
      body: '{"orders": []}',
    });
  });

  it("buffer raises capture_limit_exceeded for an oversize body and for too many captures", () => {
    // Arrange
    const oversize = new CaptureBuffer();
    const full = new CaptureBuffer();
    const capture = {
      kind: "json" as const,
      rule: "order_history",
      body: "{}",
    };
    for (let index = 0; index < MAX_CAPTURES; index += 1) {
      full.add(capture);
    }

    // Act
    const addOversize = (): void => {
      oversize.add({ ...capture, body: "x".repeat(MAX_BODY_CHARACTERS + 1) });
    };
    const addOneMore = (): void => {
      full.add(capture);
    };
    oversize.add({ ...capture, body: "x".repeat(MAX_BODY_CHARACTERS) });

    // Assert
    expect(addOversize).toThrow(CaptureLimitExceededError);
    expect(addOneMore).toThrow(CaptureLimitExceededError);
    expect(full.size).toBe(MAX_CAPTURES);
    expect(oversize.size).toBe(1);
    expect(new CaptureLimitExceededError("detail").reason).toBe(
      "capture_limit_exceeded",
    );
    full.clear();
    expect(full.captures).toEqual([]);
  });
});
