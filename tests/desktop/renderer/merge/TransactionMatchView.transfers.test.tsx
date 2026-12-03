/**
 * @jest-environment jsdom
 */
import "@testing-library/jest-dom";
import { cleanup } from "@testing-library/react";

import {
  clickButton,
  createFakeMergeApi,
  loadSession,
  regionLines,
  renderView,
} from "./fakeMergeApi";

const statusLines = (): string[] => regionLines("Transaction status");

/**
 * Render the view, load a session, queue the save dialog path, and queue a succeeded
 * `session.save` whose result carries `transfersSkipped` as `transfers_skipped`.
 *
 * @param transfersSkipped The skipped-transfer count of the save result.
 * @returns The fake Merge API after the session is loaded.
 */
async function prepareSave(
  transfersSkipped: number,
): Promise<ReturnType<typeof createFakeMergeApi>> {
  const api = createFakeMergeApi();
  renderView(api);
  await loadSession(api);
  api.queueSave("out/merged.qif");
  api.task("session.save", {
    finish: {
      outcome: "succeeded",
      result: {
        target: "merged_qif",
        output_path: "out/merged.qif",
        transactions_written: 3,
        transfers_skipped: transfersSkipped,
      },
    },
  });
  return api;
}

describe("TransactionMatchView skipped transfers", () => {
  beforeEach(() => {
    jest.useFakeTimers();
  });

  afterEach(() => {
    cleanup();
    jest.useRealTimers();
    jest.resetAllMocks();
  });

  it("save reports skipped transfers in the status", async () => {
    // Arrange
    await prepareSave(1);

    // Act
    await clickButton("Save");

    // Assert
    expect(statusLines()).toEqual([
      "Wrote out/merged.qif (3 transactions). Skipped 1 transfer transactions (left unchanged).",
    ]);
  });

  it("save without skipped transfers shows the plain line", async () => {
    // Arrange
    await prepareSave(0);

    // Act
    await clickButton("Save");

    // Assert
    expect(statusLines()).toEqual(["Wrote out/merged.qif (3 transactions)."]);
  });
});
