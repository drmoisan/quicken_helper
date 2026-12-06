/**
 * @jest-environment jsdom
 */
import "@testing-library/jest-dom";
import { cleanup, fireEvent, screen, within } from "@testing-library/react";

import {
  createFakeMergeApi,
  renderWithApi,
  settle,
  type FakeMergeApi,
  type ScriptedFinish,
} from "../../merge/fakeMergeApi";
import {
  RECEIPT_SOURCE_LABEL,
  ReceiptImportPanel,
} from "../../../../../desktop/renderer/orders/receipts/ReceiptImportPanel";
import { RECEIPT_PDF_MAX_BYTES } from "../../../../../desktop/renderer/orders/receipts/receiptImportParams";

const RECEIPT_TEXT =
  "EXAMPLE MARKET\n2026-01-15\nExample Widget 6 PK 4.00\nTOTAL 4.25";

const lines = [
  { number: 1, text: "EXAMPLE MARKET", kind: "other" },
  { number: 3, text: "Example Widget 6 PK 4.00", kind: "item" },
];

const imported: ScriptedFinish = {
  outcome: "succeeded",
  result: {
    status: "imported",
    stored: true,
    flags: [],
    order_identifier: "receipt-0000000000000000",
    line_count: 6,
    item_count: 1,
    lines,
    not_imported: null,
  },
};

const notImported: ScriptedFinish = {
  outcome: "succeeded",
  result: {
    status: "not_imported",
    stored: false,
    flags: ["total_mismatch", "missing_date"],
    order_identifier: null,
    line_count: 6,
    item_count: 1,
    lines,
    not_imported: {
      order_identifier: "receipt-0000000000000001",
      reason: "order_total",
      flags: ["total_mismatch", "missing_date"],
      stated: {
        subtotal: "4.00",
        tax: "0.25",
        shipping: null,
        fees: null,
        discounts: null,
        total: "4.50",
      },
    },
  },
};

/** Render the panel over `api` and return the import callback. */
function renderPanel(api: FakeMergeApi): jest.Mock {
  const onImported = jest.fn();
  renderWithApi(api, <ReceiptImportPanel onImported={onImported} />);
  return onImported;
}

/** The panel region. */
function panel(): HTMLElement {
  return screen.getByRole("region", { name: RECEIPT_SOURCE_LABEL });
}

/** Type the synthetic receipt text and click Import. */
async function importText(): Promise<void> {
  fireEvent.change(screen.getByLabelText("Receipt text"), {
    target: { value: RECEIPT_TEXT },
  });
  fireEvent.click(screen.getByRole("button", { name: "Import" }));
  await settle();
}

/** Choose a file of `size` bytes with content `content`; returns its read spy. */
function chooseFile(size: number, content = "%PDF-synthetic"): jest.Mock {
  const bytes = Uint8Array.from(content, (char) => char.charCodeAt(0));
  const arrayBuffer = jest.fn(() => Promise.resolve(bytes.slice().buffer));
  const file = { size, arrayBuffer };
  fireEvent.change(screen.getByLabelText("Receipt PDF"), {
    target: { files: { length: 1, item: () => file } },
  });
  return arrayBuffer;
}

/** The text of each item of the list named `name`. */
function listItems(name: string): (string | null)[] {
  return within(screen.getByRole("list", { name }))
    .getAllByRole("listitem")
    .map((item) => item.textContent);
}

describe("ReceiptImportPanel", () => {
  afterEach(() => {
    cleanup();
    jest.restoreAllMocks();
    jest.resetAllMocks();
  });

  it("renders the text area, file input, fields, and Import", () => {
    // Arrange
    const api = createFakeMergeApi();

    // Act
    renderPanel(api);

    // Assert
    const region = panel();
    expect(within(region).getByLabelText("Receipt text").tagName).toBe(
      "TEXTAREA",
    );
    expect(within(region).getByLabelText("Receipt PDF")).toHaveAttribute(
      "type",
      "file",
    );
    expect(within(region).getByLabelText("Merchant")).toHaveValue("");
    expect(within(region).getByLabelText("Purchase date")).toHaveValue("");
    expect(
      within(region).getByRole("button", { name: "Import" }),
    ).toBeDisabled();
    expect(api.calls).toEqual([]);
  });

  it("imported view shows the numbered lines and kinds", async () => {
    // Arrange
    const api = createFakeMergeApi();
    api.task("orders.receipts.import", { finish: imported });
    const onImported = renderPanel(api);
    fireEvent.change(screen.getByLabelText("Merchant"), {
      target: { value: "Example Market" },
    });
    fireEvent.change(screen.getByLabelText("Purchase date"), {
      target: { value: "2026-01-15" },
    });

    // Act
    await importText();

    // Assert
    expect(api.paramsOf("orders.receipts.import")).toEqual([
      {
        source: { kind: "text", text: RECEIPT_TEXT },
        merchant: "Example Market",
        purchase_date: "2026-01-15",
      },
    ]);
    expect(
      within(panel()).getByText("Receipt imported: receipt-0000000000000000."),
    ).toBeVisible();
    expect(listItems("Receipt lines")).toEqual([
      "1: EXAMPLE MARKET (other)",
      "3: Example Widget 6 PK 4.00 (item)",
    ]);
    expect(onImported).toHaveBeenCalledTimes(1);
  });

  it("imported view without an identifier says so", async () => {
    // Arrange
    const api = createFakeMergeApi();
    api.task("orders.receipts.import", {
      finish: {
        outcome: "succeeded",
        result: { ...imported.result, order_identifier: null },
      },
    });
    renderPanel(api);

    // Act
    await importText();

    // Assert
    expect(
      within(panel()).getByText("Receipt imported: no identifier."),
    ).toBeVisible();
  });

  it("not_imported view shows the reason, flags, stated amounts, and every line", async () => {
    // Arrange
    const api = createFakeMergeApi();
    api.task("orders.receipts.import", { finish: notImported });
    const onImported = renderPanel(api);

    // Act
    await importText();

    // Assert
    expect(
      within(panel()).getByText("Receipt not imported: order_total."),
    ).toBeVisible();
    expect(listItems("Receipt flags")).toEqual([
      "total_mismatch",
      "missing_date",
    ]);
    expect(
      within(panel()).getByText(
        "Stated amounts: subtotal 4.00, tax 0.25, total 4.50.",
      ),
    ).toBeVisible();
    expect(listItems("Receipt lines")).toEqual([
      "1: EXAMPLE MARKET (other)",
      "3: Example Widget 6 PK 4.00 (item)",
    ]);
    expect(onImported).not.toHaveBeenCalled();
  });

  it("not_imported view states when no amount is stated", async () => {
    // Arrange
    const api = createFakeMergeApi();
    const report = {
      reason: "merchant_missing",
      flags: [],
      stated: { subtotal: null, total: null },
    };
    api.task("orders.receipts.import", {
      finish: {
        outcome: "succeeded",
        result: { ...notImported.result, flags: [], not_imported: report },
      },
    });
    renderPanel(api);

    // Act
    await importText();

    // Assert
    expect(within(panel()).getByText("No stated amounts.")).toBeVisible();
  });

  it.each(["encrypted_pdf", "no_text_layer", "invalid_pdf"])(
    "failed view shows the pdf reason (%s)",
    async (reason) => {
      // Arrange
      const api = createFakeMergeApi();
      api.task("orders.receipts.import", {
        finish: {
          outcome: "failed",
          error: { code: -32004, message: "unknown shape", data: { reason } },
        },
      });
      const onImported = renderPanel(api);
      const read = chooseFile(14);

      // Act
      fireEvent.click(screen.getByRole("button", { name: "Import" }));
      await settle();

      // Assert
      expect(read).toHaveBeenCalledTimes(1);
      expect(api.paramsOf("orders.receipts.import")).toEqual([
        { source: { kind: "pdf_base64", data: btoa("%PDF-synthetic") } },
      ]);
      expect(within(panel()).getByRole("alert")).toHaveTextContent(
        `The receipt could not be imported: ${reason}.`,
      );
      expect(onImported).not.toHaveBeenCalled();
    },
  );

  it("too_large text shows the failed state", async () => {
    // Arrange
    const api = createFakeMergeApi();
    api.fail("orders.receipts.import", {
      code: -32602,
      message: "invalid params",
      data: { param: "source.text", reason: "too_large" },
    });
    renderPanel(api);

    // Act
    await importText();

    // Assert
    expect(within(panel()).getByRole("alert")).toHaveTextContent(
      "The receipt could not be imported: too_large.",
    );
    expect(
      within(panel()).getByRole("button", { name: "Import" }),
    ).toBeEnabled();
  });

  it("an oversize file shows too_large and starts no task", async () => {
    // Arrange
    const api = createFakeMergeApi();
    renderPanel(api);
    const read = chooseFile(RECEIPT_PDF_MAX_BYTES + 1);

    // Act
    fireEvent.click(screen.getByRole("button", { name: "Import" }));
    await settle();

    // Assert
    expect(read).not.toHaveBeenCalled();
    expect(api.calls).toEqual([]);
    expect(within(panel()).getByRole("alert")).toHaveTextContent("too_large");
  });

  it("clearing the file input imports the text again", async () => {
    // Arrange
    const api = createFakeMergeApi();
    api.task("orders.receipts.import", { finish: imported });
    renderPanel(api);
    chooseFile(14);
    fireEvent.change(screen.getByLabelText("Receipt PDF"), {
      target: { files: null },
    });

    // Act
    await importText();

    // Assert
    expect(api.paramsOf("orders.receipts.import")).toEqual([
      { source: { kind: "text", text: RECEIPT_TEXT } },
    ]);
  });

  it("shows the running state while the task runs", async () => {
    // Arrange
    const api = createFakeMergeApi();
    api.task("orders.receipts.import");
    renderPanel(api);

    // Act
    await importText();

    // Assert
    expect(within(panel()).getByText("Importing the receipt.")).toBeVisible();
    expect(
      within(panel()).getByRole("button", { name: "Import" }),
    ).toBeDisabled();
  });

  it("no dialog or prompt is opened during an import", async () => {
    // Arrange
    const alert = jest
      .spyOn(window, "alert")
      .mockImplementation(() => undefined);
    const confirm = jest
      .spyOn(window, "confirm")
      .mockImplementation(() => false);
    const prompt = jest.spyOn(window, "prompt").mockImplementation(() => null);
    const api = createFakeMergeApi();
    api.task("orders.receipts.import", { finish: notImported });
    renderPanel(api);

    // Act
    await importText();

    // Assert
    expect(alert).not.toHaveBeenCalled();
    expect(confirm).not.toHaveBeenCalled();
    expect(prompt).not.toHaveBeenCalled();
    expect(api.openCalls).toEqual([]);
    expect(api.saveCalls).toEqual([]);
  });
});
