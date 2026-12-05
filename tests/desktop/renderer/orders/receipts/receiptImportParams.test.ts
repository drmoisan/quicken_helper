import {
  encodeBase64,
  fileParams,
  RECEIPT_PDF_MAX_BYTES,
  textParams,
  type ReceiptFile,
} from "../../../../../desktop/renderer/orders/receipts/receiptImportParams";

/** A file of `size` bytes whose read resolves `bytes`, and the read's Jest spy. */
function fakeFile(
  size: number,
  bytes: Uint8Array = new Uint8Array(0),
): { file: ReceiptFile; read: jest.Mock<Promise<ArrayBuffer>, []> } {
  const read = jest.fn(() => Promise.resolve(bytes.slice().buffer));
  return { file: { size, arrayBuffer: read }, read };
}

const noFields = { merchant: "", purchaseDate: "" };

describe("receiptImportParams", () => {
  afterEach(() => {
    jest.resetAllMocks();
  });

  it("builds text params", () => {
    // Arrange
    const text = "EXAMPLE MARKET\nTOTAL 4.25";

    // Act
    const params = textParams(text, {
      merchant: " Example Market ",
      purchaseDate: "2026-01-15",
    });

    // Assert
    expect(params).toEqual({
      source: { kind: "text", text },
      merchant: "Example Market",
      purchase_date: "2026-01-15",
    });
  });

  it("builds pdf_base64 params from a file", async () => {
    // Arrange
    const bytes = new TextEncoder().encode("%PDF-synthetic");
    const { file, read } = fakeFile(bytes.length, bytes);

    // Act
    const outcome = await fileParams(file, noFields);

    // Assert
    expect(outcome).toEqual({
      ok: true,
      params: { source: { kind: "pdf_base64", data: btoa("%PDF-synthetic") } },
    });
    expect(read).toHaveBeenCalledTimes(1);
  });

  it("accepts a file of exactly the cap", async () => {
    // Arrange
    const { file, read } = fakeFile(RECEIPT_PDF_MAX_BYTES);

    // Act
    const outcome = await fileParams(file, noFields);

    // Assert
    expect(outcome.ok).toBe(true);
    expect(read).toHaveBeenCalledTimes(1);
  });

  it("rejects an oversize file before reading it", async () => {
    // Arrange
    const { file, read } = fakeFile(RECEIPT_PDF_MAX_BYTES + 1);

    // Act
    const outcome = await fileParams(file, noFields);

    // Assert
    expect(outcome).toEqual({ ok: false, reason: "too_large" });
    expect(read).not.toHaveBeenCalled();
  });

  it("omits empty merchant and date", () => {
    // Act
    const params = textParams("TOTAL 1.00", {
      merchant: "   ",
      purchaseDate: "",
    });

    // Assert
    expect(params).toEqual({ source: { kind: "text", text: "TOTAL 1.00" } });
    expect(Object.keys(params)).toEqual(["source"]);
  });

  it("encodes content longer than one chunk", () => {
    // Arrange
    const bytes = new Uint8Array(70_000).map((_, index) => index % 251);
    const expected = btoa(
      Array.from(bytes, (byte) => String.fromCharCode(byte)).join(""),
    );

    // Act
    const encoded = encodeBase64(bytes);

    // Assert
    expect(encoded).toBe(expected);
  });
});
