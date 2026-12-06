import { ORDER_SOURCES } from "../../../../desktop/renderer/orders/sources";
import {
  RECEIPT_SOURCE_LABEL,
  ReceiptImportPanel,
} from "../../../../desktop/renderer/orders/receipts/ReceiptImportPanel";

describe("order source registry receipt entry", () => {
  afterEach(() => {
    jest.resetAllMocks();
  });

  it("registry holds the receipt entry from its own component file", () => {
    // Act
    const receipt = ORDER_SOURCES.find((entry) => entry.id === "receipt");

    // Assert
    expect(receipt).toEqual({
      id: "receipt",
      label: RECEIPT_SOURCE_LABEL,
      Panel: ReceiptImportPanel,
    });
  });
});
