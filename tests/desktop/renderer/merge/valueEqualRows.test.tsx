/**
 * @jest-environment jsdom
 *
 * Regression tests for S-1 and U-1: two unmatched bank rows with identical display fields
 * are addressed by protocol index, never by value, so the second row sends index 1.
 */
import "@testing-library/jest-dom";
import { cleanup } from "@testing-library/react";

import {
  autoMatch,
  bankRow,
  clickButton,
  createFakeMergeApi,
  excelRow,
  loadSession,
  regionLines,
  renderView,
  selectRow,
  tableRows,
  type FakeMergeApi,
} from "./fakeMergeApi";

const valueEqualList = {
  bank: [
    bankRow(0, { nonmatch_reason: "reason for index 0" }),
    bankRow(1, { nonmatch_reason: "reason for index 1" }),
  ],
  excel: [excelRow(0)],
  pairs: [],
};

/** Render, load, and auto-match so both value-equal rows are listed. */
async function listedValueEqualRows(): Promise<FakeMergeApi> {
  const api = createFakeMergeApi();
  renderView(api);
  await loadSession(api);
  await autoMatch(api, valueEqualList);
  return api;
}

describe("value-equal unmatched rows", () => {
  beforeEach(() => {
    jest.useFakeTimers();
  });

  afterEach(() => {
    cleanup();
    jest.useRealTimers();
    jest.resetAllMocks();
  });

  it("pair sends bank_index 1 for the second value-equal row", async () => {
    // Arrange
    const api = await listedValueEqualRows();
    const [first, second] = tableRows("Unmatched QIF");
    selectRow("Unmatched QIF", 1);
    selectRow("Unmatched Excel", 0);
    api.respond("match.transactions.pair", { pairs: [] });
    api.respond("match.transactions.list", valueEqualList);

    // Act
    await clickButton("Pair");

    // Assert
    expect(first).toEqual(second);
    expect(api.paramsOf("match.transactions.pair")).toEqual([
      { bank_index: 1, excel_index: 0 },
    ]);
  });

  it("unpair sends bank_index 1 after the pair is reported", async () => {
    // Arrange
    const api = await listedValueEqualRows();
    selectRow("Unmatched QIF", 1);
    selectRow("Unmatched Excel", 0);
    api.respond("match.transactions.pair", { pairs: [] });
    api.respond("match.transactions.list", {
      ...valueEqualList,
      pairs: [{ bank_index: 1, excel_index: 0 }],
    });
    await clickButton("Pair");
    selectRow("Matched pairs", 0);
    api.respond("match.transactions.unpair", { pairs: [] });
    api.respond("match.transactions.list", valueEqualList);

    // Act
    await clickButton("Unpair");

    // Assert
    expect(api.paramsOf("match.transactions.unpair")).toEqual([
      { bank_index: 1 },
    ]);
  });

  it("why not matched sends explain_bank_index 1", async () => {
    // Arrange
    const api = await listedValueEqualRows();
    selectRow("Unmatched QIF", 1);
    api.respond("match.transactions.list", valueEqualList);

    // Act
    await clickButton("Why not matched?");

    // Assert
    expect(api.paramsOf("match.transactions.list").at(-1)).toEqual({
      include_reasons: true,
    });
    expect(regionLines("Transaction status")).toEqual(["reason for index 1"]);
  });
});
