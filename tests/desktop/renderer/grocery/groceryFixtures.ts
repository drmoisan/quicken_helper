import type {
  GroceryAnalysisFinishedResult,
  GroceryCorrectResult,
  GroceryListsResult,
  GroceryOverridesResult,
  GroceryReportResult,
  GroceryReportTransaction,
} from "../../../../desktop/shared/protocol/v1-grocery";

// Synthetic results of the five grocery methods for the grocery report tests. The amounts
// are those of the synthetic example of the research notes, section 3.5.

/** A transaction whose buckets sum to its subtotal, with one item of each classification. */
export const TRANSACTION_OK: GroceryReportTransaction = {
  transaction_key: "synthetic-transaction-1",
  date: "2026-01-05",
  merchant: "Synthetic Grocer",
  subtotal: "21.82",
  necessary: "15.28",
  premium: "2.45",
  discretionary: "4.09",
  status: "ok",
  items: [
    {
      description: "Large Eggs 12 ct",
      classification: "necessary",
      source_tag: "List",
      baseline_source: "bls",
      flags: [],
    },
    {
      description: "Seasonal Snack Mix",
      classification: "discretionary",
      source_tag: "Judgment",
      baseline_source: null,
      flags: ["review", "low_confidence"],
    },
  ],
};

/** A transaction whose stored buckets do not sum to its subtotal. */
export const TRANSACTION_MISMATCH: GroceryReportTransaction = {
  transaction_key: "synthetic-transaction-2",
  date: "2026-01-12",
  merchant: "Example Market",
  subtotal: "10.00",
  necessary: "6.00",
  premium: "1.00",
  discretionary: "2.99",
  status: "mismatch",
  items: [
    {
      description: "Whole Milk 1 gal",
      classification: "necessary",
      source_tag: "List",
      baseline_source: "override",
      flags: [],
    },
  ],
};

/** A report with one consistent transaction; the totals equal that transaction. */
export const REPORT: GroceryReportResult = {
  totals: {
    subtotal: "21.82",
    necessary: "15.28",
    premium: "2.45",
    discretionary: "4.09",
  },
  transactions: [TRANSACTION_OK],
};

/** A report with no stored transaction. */
export const EMPTY_REPORT: GroceryReportResult = {
  totals: {
    subtotal: "0.00",
    necessary: "0.00",
    premium: "0.00",
    discretionary: "0.00",
  },
  transactions: [],
};

/** The finished result of a completed analysis. */
export const SUMMARY: GroceryAnalysisFinishedResult = {
  status: "completed",
  items_analyzed: 2,
  transactions_analyzed: 1,
  flagged_count: 1,
  mismatch_count: 0,
};

/** The finished result of an analysis that is turned off. */
export const DISABLED_SUMMARY: GroceryAnalysisFinishedResult = {
  status: "disabled",
  items_analyzed: 0,
  transactions_analyzed: 0,
  flagged_count: 0,
  mismatch_count: 0,
};

/** The two lists with one entry each. */
export const LISTS: GroceryListsResult = {
  version: "3f".repeat(32),
  necessary: [{ canonical: "eggs", aliases: ["large eggs"] }],
  discretionary: [{ canonical: "candy", aliases: [] }],
};

/** The outcome of a correction that changed the lists. */
export const CORRECTION: GroceryCorrectResult = {
  version: "4a".repeat(32),
  applied: true,
};

/** The status of a present and valid override table. */
export const OVERRIDES: GroceryOverridesResult = {
  path: "data/grocery/baseline-overrides.json",
  present: true,
  valid: true,
  entry_count: 2,
  errors: [],
};
