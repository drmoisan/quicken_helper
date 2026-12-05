import type { MethodMap } from "../../../desktop/shared/protocol/v1-methods";

// Typed fixtures of the five `grocery.*` methods for the protocol contract test. They are
// in their own module to keep the contract test file below the next file-size tier. Every
// value is synthetic. Each amount is a decimal string, so the compiler rejects a fixture if
// a protocol amount is typed as a number.

/** A `grocery.*` method name. */
export type GroceryMethod = Extract<keyof MethodMap, `grocery.${string}`>;

const listVersion = "3f".repeat(32);

/** One typed params and result fixture per `grocery.*` method. */
export const groceryMethodFixtures: {
  readonly [M in GroceryMethod]: {
    readonly params: MethodMap[M]["params"];
    readonly result: MethodMap[M]["result"];
  };
} = {
  "grocery.analysis.run": {
    params: { date_from: "2026-01-01", date_to: "2026-01-31", reanalyze: true },
    result: { task_id: "task-1" },
  },
  "grocery.lists.correct": {
    params: {
      description: "Seasonal Snack Mix",
      classification: "discretionary",
      canonical: "candy",
    },
    result: { version: listVersion, applied: true },
  },
  "grocery.lists.get": {
    params: {},
    result: {
      version: listVersion,
      necessary: [{ canonical: "eggs", aliases: ["large eggs"] }],
      discretionary: [{ canonical: "candy", aliases: [] }],
    },
  },
  "grocery.overrides.status": {
    params: {},
    result: {
      path: "data/grocery/baseline-overrides.json",
      present: true,
      valid: false,
      entry_count: 0,
      errors: ["entries[0].price: not a decimal string"],
    },
  },
  "grocery.report.get": {
    params: { date_from: "2026-01-01" },
    result: {
      totals: {
        subtotal: "21.82",
        necessary: "15.28",
        premium: "2.45",
        discretionary: "4.09",
      },
      transactions: [
        {
          transaction_key: "synthetic-transaction-1",
          date: "2026-01-05",
          merchant: "Synthetic Grocer",
          subtotal: "21.82",
          necessary: "15.28",
          premium: "2.45",
          discretionary: "4.09",
          status: "mismatch",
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
        },
      ],
    },
  },
};
