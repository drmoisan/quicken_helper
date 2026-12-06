import {
  failureReason,
  initialReceiptState,
  MALFORMED_RESULT,
  readReceiptResult,
  reduceReceiptImport,
  type ReceiptImportEvent,
  type ReceiptImportState,
} from "../../../../../desktop/renderer/orders/receipts/receiptImportState";

const lines = [
  { number: 1, text: "EXAMPLE MARKET", kind: "other" },
  { number: 3, text: "Example Widget 6 PK 4.00", kind: "item" },
];

/** A synthetic imported task result. */
const importedResult = {
  status: "imported",
  stored: true,
  flags: [],
  order_identifier: "receipt-0000000000000000",
  line_count: 6,
  item_count: 1,
  lines,
  not_imported: null,
};

/** A synthetic not-imported task result. */
const notImportedResult = {
  ...importedResult,
  status: "not_imported",
  stored: false,
  flags: ["total_mismatch"],
  order_identifier: null,
  not_imported: {
    order_identifier: "receipt-0000000000000001",
    reason: "order_total",
    flags: ["total_mismatch"],
    stated: {
      subtotal: "4.00",
      tax: "0.25",
      shipping: null,
      fees: null,
      discounts: null,
      total: "4.50",
    },
  },
};

describe("receiptImportState", () => {
  afterEach(() => {
    jest.resetAllMocks();
  });

  it.each<[string, ReceiptImportState, ReceiptImportEvent, string]>([
    ["idle to running", initialReceiptState, { type: "started" }, "running"],
    [
      "running stays running",
      { state: "running" },
      { type: "started" },
      "running",
    ],
    [
      "running to imported",
      { state: "running" },
      { type: "succeeded", result: importedResult },
      "imported",
    ],
    [
      "running to not_imported",
      { state: "running" },
      { type: "succeeded", result: notImportedResult },
      "not_imported",
    ],
    [
      "running to failed",
      { state: "running" },
      {
        type: "failed",
        error: {
          code: -32004,
          message: "failed",
          data: { reason: "invalid_pdf" },
        },
      },
      "failed",
    ],
    [
      "idle to failed on a rejected file",
      initialReceiptState,
      { type: "rejected", reason: "too_large" },
      "failed",
    ],
  ])(
    "moves through each state from the task result (%s)",
    (_name, state, event, next) => {
      // Act
      const reduced = reduceReceiptImport(state, event);

      // Assert
      expect(reduced.state).toBe(next);
    },
  );

  it("failed carries the reason", () => {
    // Arrange
    const withReason = {
      code: -32602,
      message: "invalid params",
      data: { param: "source.text", reason: "too_large" },
    };
    const withoutReason = { code: -32603, message: "internal error" };

    // Act
    const reasons = [
      reduceReceiptImport(
        { state: "running" },
        { type: "failed", error: withReason },
      ),
      reduceReceiptImport(
        { state: "running" },
        { type: "failed", error: withoutReason },
      ),
      reduceReceiptImport(initialReceiptState, {
        type: "rejected",
        reason: "too_large",
      }),
    ];

    // Assert
    expect(reasons).toEqual([
      { state: "failed", reason: "too_large" },
      { state: "failed", reason: "error -32603" },
      { state: "failed", reason: "too_large" },
    ]);
    expect(
      failureReason({ code: -32004, message: "x", data: { reason: 3 } }),
    ).toBe("error -32004");
  });

  it("keeps the not-imported report with only the stated amounts present", () => {
    // Act
    const reduced = reduceReceiptImport(
      { state: "running" },
      { type: "succeeded", result: notImportedResult },
    );

    // Assert
    expect(reduced).toEqual({
      state: "not_imported",
      result: {
        status: "not_imported",
        orderIdentifier: null,
        flags: ["total_mismatch"],
        lines,
        notImported: {
          reason: "order_total",
          flags: ["total_mismatch"],
          stated: [
            ["subtotal", "4.00"],
            ["tax", "0.25"],
            ["total", "4.50"],
          ],
        },
      },
      report: {
        reason: "order_total",
        flags: ["total_mismatch"],
        stated: [
          ["subtotal", "4.00"],
          ["tax", "0.25"],
          ["total", "4.50"],
        ],
      },
    });
  });

  it.each<[string, Readonly<Record<string, unknown>>]>([
    ["unknown status", { ...importedResult, status: "stored" }],
    ["lines not a list", { ...importedResult, lines: "none" }],
    [
      "malformed line",
      { ...importedResult, lines: [{ number: "1", text: "x", kind: "item" }] },
    ],
    [
      "line without text",
      { ...importedResult, lines: [{ number: 1, kind: "item" }] },
    ],
    [
      "line without kind",
      { ...importedResult, lines: [{ number: 1, text: "x" }] },
    ],
    ["line not an object", { ...importedResult, lines: [3] }],
    ["flags not strings", { ...importedResult, flags: [1] }],
    ["flags not a list", { ...importedResult, flags: "none" }],
    ["identifier not a string", { ...importedResult, order_identifier: 7 }],
    ["report not an object", { ...notImportedResult, not_imported: "x" }],
    [
      "report without reason",
      {
        ...notImportedResult,
        not_imported: { ...notImportedResult.not_imported, reason: 1 },
      },
    ],
    [
      "report flags malformed",
      {
        ...notImportedResult,
        not_imported: { ...notImportedResult.not_imported, flags: [2] },
      },
    ],
    [
      "report stated malformed",
      {
        ...notImportedResult,
        not_imported: { ...notImportedResult.not_imported, stated: [] },
      },
    ],
    [
      "not_imported without a report",
      { ...notImportedResult, not_imported: null },
    ],
  ])("a malformed result fails the import (%s)", (_name, result) => {
    // Act
    const reduced = reduceReceiptImport(
      { state: "running" },
      { type: "succeeded", result },
    );

    // Assert
    expect(reduced).toEqual({ state: "failed", reason: MALFORMED_RESULT });
  });

  it("narrows an imported result", () => {
    // Act
    const result = readReceiptResult(importedResult);

    // Assert
    expect(result).toEqual({
      status: "imported",
      orderIdentifier: "receipt-0000000000000000",
      flags: [],
      lines,
      notImported: null,
    });
  });
});
