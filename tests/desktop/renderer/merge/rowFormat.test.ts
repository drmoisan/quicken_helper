import {
  autoMatchStatusLine,
  bankCells,
  bankDetails,
  categorySummaryLine,
  defaultNormalizedPath,
  defaultOutputPath,
  deriveTransactionRows,
  excelCells,
  excelDetails,
  loadStatusLines,
  pairCells,
  pairDetails,
  saveStatusLine,
  sortPairs,
  sortRows,
} from "../../../../desktop/renderer/merge/rowFormat";
import { bankRow, excelRow } from "./fakeMergeApi";

describe("rowFormat", () => {
  beforeEach(() => {
    jest.useFakeTimers();
  });

  afterEach(() => {
    jest.useRealTimers();
    jest.resetAllMocks();
  });

  it("sorts bank rows in Tk order with index tiebreak", () => {
    // Arrange
    const rows = [
      bankRow(0, { date: "2024-02-01" }),
      bankRow(6, { date: "2024-01-01", amount: "-5.00", payee: "A" }),
      bankRow(2, { date: "2024-01-01", amount: "-5.00", payee: "B" }),
      bankRow(3, { date: "2024-01-01", amount: "-5.00", payee: "A" }),
      bankRow(4, { date: "2024-01-01", amount: "-10.00", payee: "Z" }),
      bankRow(1, { date: null }),
      bankRow(5, { date: "2024-01-01", amount: "-5.00", payee: "A" }),
    ];

    // Act
    const sorted = sortRows(rows);

    // Assert
    expect(sorted.map((row) => row.index)).toEqual([1, 4, 3, 5, 6, 2, 0]);
  });

  it("keeps value-equal rows distinct in index order", () => {
    // Arrange
    const rows = [bankRow(1), bankRow(0)];

    // Act
    const sorted = sortRows(rows);

    // Assert
    expect(sorted.map((row) => row.index)).toEqual([0, 1]);
    expect(new Set(sorted).size).toBe(2);
  });

  it("does not mutate the input", () => {
    // Arrange
    const rows = [bankRow(1), bankRow(0)];
    const pairs = [
      { bank: bankRow(1), excel: excelRow(0) },
      { bank: bankRow(0), excel: excelRow(1) },
    ];

    // Act
    sortRows(rows);
    sortPairs(pairs);

    // Assert
    expect(rows.map((row) => row.index)).toEqual([1, 0]);
    expect(pairs.map((pair) => pair.bank.index)).toEqual([1, 0]);
  });

  it("sorts pairs by bank date, excel date, bank amount, then index", () => {
    // Arrange
    const pair = (
      bankIndex: number,
      bankDate: string | null,
      excelDate: string | null,
      amount: string,
    ): {
      bank: ReturnType<typeof bankRow>;
      excel: ReturnType<typeof excelRow>;
    } => ({
      bank: bankRow(bankIndex, { date: bankDate, amount }),
      excel: excelRow(bankIndex, { date: excelDate }),
    });
    const pairs = [
      pair(0, "2024-03-01", "2024-01-01", "-1.00"),
      pair(5, "2024-02-01", "2024-02-02", "-1.00"),
      pair(4, "2024-02-01", "2024-02-02", "-1.00"),
      pair(3, "2024-02-01", "2024-02-02", "-0.50"),
      pair(2, "2024-02-01", null, "-9.00"),
      pair(1, null, "2024-01-01", "-1.00"),
    ];

    // Act
    const sorted = sortPairs(pairs);

    // Assert
    expect(sorted.map((entry) => entry.bank.index)).toEqual([1, 2, 3, 4, 5, 0]);
  });

  it("derives unmatched rows from pairs", () => {
    // Arrange
    const list = {
      bank: [bankRow(0), bankRow(1), bankRow(2)],
      excel: [excelRow(0), excelRow(1)],
      pairs: [
        { bank_index: 0, excel_index: 1 },
        { bank_index: 5, excel_index: 0 },
        { bank_index: 2, excel_index: 9 },
      ],
    };

    // Act
    const rows = deriveTransactionRows(list);

    // Assert
    expect(rows.unmatchedBank.map((row) => row.index)).toEqual([1]);
    expect(rows.unmatchedExcel).toEqual([]);
    expect(rows.pairs).toEqual([{ bank: list.bank[0], excel: list.excel[1] }]);
  });

  it("builds table cell text for each row kind", () => {
    // Arrange
    const bank = bankRow(0, {
      date: "2024-01-10",
      amount: "-30.00",
      payee: "Grocer Mart",
    });
    const excel = excelRow(0, {
      txn_id: "G-0001",
      date: "2024-01-11",
      amount: "-30.00",
      split_count: 2,
    });

    // Act
    const bankText = bankCells(bank);
    const excelText = excelCells(excel);
    const pairText = pairCells({ bank, excel });
    const undatedText = bankCells(bankRow(1, { date: null }));
    const undatedExcelText = excelCells(excelRow(1, { date: null }));

    // Assert
    expect(bankText).toEqual(["2024-01-10", "-30.00", "Grocer Mart"]);
    expect(excelText).toEqual(["G-0001", "2024-01-11", "-30.00", "2"]);
    expect(pairText).toEqual([
      "2024-01-10",
      "-30.00",
      "Grocer Mart",
      "G-0001",
      "2024-01-11",
      "-30.00",
      "2",
    ]);
    expect(undatedText[0]).toBe("");
    expect(undatedExcelText[1]).toBe("");
  });

  it("builds details lines for each row kind", () => {
    // Arrange
    const bank = bankRow(0, { memo: "weekly", date: null });
    const excel = excelRow(0, { date: null });
    const bare = excelRow(1, { splits: [], split_count: 0 });

    // Act
    const bankLines = bankDetails(bank);
    const excelLines = excelDetails(excel);
    const bareLines = excelDetails(bare);
    const pairLines = pairDetails({ bank, excel });

    // Assert
    expect(bankLines).toEqual([
      "Date: ",
      "Amount: -30.00",
      "Payee: Grocer Mart",
      "Category: Food",
      "Memo: weekly",
    ]);
    expect(excelLines).toEqual([
      "TxnID: G-0",
      "Date: ",
      "Total Amount: -30.00",
      "Split Count: 1",
      "First Item: groceries",
      "First Category: Food",
      "Rationale: weekly groceries",
    ]);
    expect(bareLines[4]).toBe("First Item: ");
    expect(bareLines[5]).toBe("First Category: ");
    expect(pairLines).toEqual([
      "[Excel]",
      ...excelLines,
      "[QIF]",
      ...bankLines,
    ]);
  });

  it.each([
    ["data/bank.qif", "data/bank_updated.qif", "data/bank_normalized.xlsx"],
    ["data\\bank.qif", "data\\bank_updated.qif", "data\\bank_normalized.xlsx"],
    ["data/bank", "data/bank_updated.qif", "data/bank_normalized.xlsx"],
    ["data/BANK.QIF", "data/BANK_updated.qif", "data/BANK_normalized.xlsx"],
    ["dir.v2/bank", "dir.v2/bank_updated.qif", "dir.v2/bank_normalized.xlsx"],
    [
      "dir.v2\\bank",
      "dir.v2\\bank_updated.qif",
      "dir.v2\\bank_normalized.xlsx",
    ],
  ])("builds default output paths for %s", (input, output, normalized) => {
    // Arrange
    const path = input;

    // Act
    const outputPath = defaultOutputPath(path);
    const normalizedPath = defaultNormalizedPath(path);

    // Assert
    expect(outputPath).toBe(output);
    expect(normalizedPath).toBe(normalized);
  });

  it("builds load status lines with statistics and warnings", () => {
    // Arrange
    const qif = {
      transaction_count: 12,
      stats: {
        transactions_parsed: 13,
        lines_read: 240,
        transactions_skipped: 14,
        errors: ["bad date on line 9"],
      },
    };
    const excel = { transaction_count: 15, row_count: 27 };

    // Act
    const lines = loadStatusLines(qif, excel);

    // Assert
    expect(lines).toEqual([
      "Loaded 12 QIF transactions and 15 Excel groups (27 split rows).",
      "Parsed 13 transactions from 240 lines; skipped 14.",
      "bad date on line 9",
    ]);
  });

  it("builds load status lines without statistics or warnings", () => {
    // Arrange
    const noStats = { transaction_count: 2, stats: null };
    const noWarnings = {
      transaction_count: 2,
      stats: { transactions_parsed: 2, lines_read: 5, transactions_skipped: 0 },
    };
    const excel = { transaction_count: "x" };

    // Act
    const withoutStats = loadStatusLines(noStats, excel);
    const withoutWarnings = loadStatusLines(noWarnings, excel);

    // Assert
    expect(withoutStats).toEqual([
      "Loaded 2 QIF transactions and 0 Excel groups (0 split rows).",
    ]);
    expect(withoutWarnings).toEqual([
      "Loaded 2 QIF transactions and 0 Excel groups (0 split rows).",
      "Parsed 2 transactions from 5 lines; skipped 0.",
    ]);
  });

  it("builds the auto-match, save, and category summary lines", () => {
    // Arrange
    const run = {
      pair_count: 3,
      unmatched_bank_count: 1,
      unmatched_excel_count: 2,
    };
    const saved = { output_path: "out/a.qif", transactions_written: 7 };
    const savedWorkbook = {
      output_path: "out/b.xlsx",
      transactions_written: null,
    };
    const categories = {
      pair_count: 2,
      unmatched_qif_count: 1,
      unmatched_excel_count: 4,
    };

    // Act
    const runLine = autoMatchStatusLine(run);
    const saveLine = saveStatusLine(saved);
    const workbookLine = saveStatusLine(savedWorkbook);
    const missingPathLine = saveStatusLine({});
    const summary = categorySummaryLine(categories);

    // Assert
    expect(runLine).toBe(
      "Matched pairs: 3 | Unmatched QIF: 1 | Unmatched Excel: 2",
    );
    expect(saveLine).toBe("Wrote out/a.qif (7 transactions).");
    expect(workbookLine).toBe("Wrote out/b.xlsx.");
    expect(missingPathLine).toBe("Wrote .");
    expect(summary).toBe("Found categories: QIF 3, Excel 6; pairs 2.");
  });

  it.each([
    [
      "2",
      2,
      "Wrote out/a.qif (7 transactions). Skipped 2 transfer transactions (left unchanged).",
    ],
    [
      "1",
      1,
      "Wrote out/a.qif (7 transactions). Skipped 1 transfer transactions (left unchanged).",
    ],
    ["0", 0, "Wrote out/a.qif (7 transactions)."],
    ["absent", undefined, "Wrote out/a.qif (7 transactions)."],
    ["null", null, "Wrote out/a.qif (7 transactions)."],
    ["the text 2", "2", "Wrote out/a.qif (7 transactions)."],
  ])(
    "save status line with transfers_skipped %s",
    (_label: string, skipped: unknown, expected: string) => {
      // Arrange
      const saved =
        skipped === undefined
          ? { output_path: "out/a.qif", transactions_written: 7 }
          : {
              output_path: "out/a.qif",
              transactions_written: 7,
              transfers_skipped: skipped,
            };

      // Act
      const line = saveStatusLine(saved);

      // Assert
      expect(line).toBe(expected);
    },
  );
});
