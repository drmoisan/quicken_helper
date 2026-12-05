import { useState, type JSX } from "react";

import type {
  GroceryClassification,
  GroceryReportItem,
  GroceryReportTransaction,
} from "../../shared/protocol/v1-grocery";

/** User-facing text of a transaction whose buckets do not sum to its subtotal. */
export const MISMATCH_TEXT =
  "Error: necessary, premium, and discretionary do not sum to the subtotal.";

/** Properties of the transaction rows. */
export interface GroceryTransactionRowsProps {
  readonly transactions: readonly GroceryReportTransaction[];
  /** True while a correction cannot be submitted. */
  readonly correctionDisabled: boolean;
  /** Submit the corrected classification of an item description. */
  readonly onCorrect: (
    description: string,
    classification: GroceryClassification,
  ) => void;
}

/** Return the classification an item does not have. */
function otherClassification(
  classification: GroceryClassification,
): GroceryClassification {
  return classification === "necessary" ? "discretionary" : "necessary";
}

/**
 * One analyzed item: its classification, source tag, baseline source, flags, and the
 * control that corrects its classification.
 *
 * @param props The item, the disabled flag, and the correction handler.
 * @returns The rendered list entry.
 */
function ItemRow({
  item,
  correctionDisabled,
  onCorrect,
}: {
  readonly item: GroceryReportItem;
} & Pick<
  GroceryTransactionRowsProps,
  "correctionDisabled" | "onCorrect"
>): JSX.Element {
  const corrected = otherClassification(item.classification);
  return (
    <li>
      <span>{item.description}</span>
      <span>{` Classification: ${item.classification}`}</span>
      <span>{` Source: ${item.source_tag}`}</span>
      <span>{` Baseline: ${item.baseline_source ?? "none"}`}</span>
      <span>
        {` Flags: ${item.flags.length === 0 ? "none" : item.flags.join(", ")}`}
      </span>
      <button
        type="button"
        disabled={correctionDisabled}
        onClick={() => {
          onCorrect(item.description, corrected);
        }}
      >
        {`Mark ${item.description} as ${corrected}`}
      </button>
    </li>
  );
}

/**
 * The per-transaction rows of the grocery report. Each row shows its four amounts as the
 * strings received and expands to its items. A mismatch row is shown as an error.
 *
 * @param props The component properties.
 * @returns The rendered rows.
 */
export function GroceryTransactionRows({
  transactions,
  correctionDisabled,
  onCorrect,
}: GroceryTransactionRowsProps): JSX.Element {
  const [expanded, setExpanded] = useState<readonly string[]>([]);
  const toggle = (key: string): void => {
    setExpanded((current) =>
      current.includes(key)
        ? current.filter((candidate) => candidate !== key)
        : [...current, key],
    );
  };
  if (transactions.length === 0) {
    return <p>No analyzed grocery transactions are stored.</p>;
  }
  return (
    <ul aria-label="Grocery transactions">
      {/* One entry per transaction, in the order of the report. */}
      {transactions.map((row) => {
        const open = expanded.includes(row.transaction_key);
        return (
          <li key={row.transaction_key}>
            <button
              type="button"
              aria-expanded={open}
              onClick={() => {
                toggle(row.transaction_key);
              }}
            >
              {`${row.date} ${row.merchant}`}
            </button>
            <span>{` Subtotal: ${row.subtotal}`}</span>
            <span>{` Necessary: ${row.necessary}`}</span>
            <span>{` Premium: ${row.premium}`}</span>
            <span>{` Discretionary: ${row.discretionary}`}</span>
            {row.status === "mismatch" ? (
              <p role="alert">{MISMATCH_TEXT}</p>
            ) : null}
            {open ? (
              <ul aria-label={`Items of ${row.date} ${row.merchant}`}>
                {/* One entry per analyzed item of the transaction. */}
                {row.items.map((item, index) => (
                  <ItemRow
                    key={`${String(index)}:${item.description}`}
                    item={item}
                    correctionDisabled={correctionDisabled}
                    onCorrect={onCorrect}
                  />
                ))}
              </ul>
            ) : null}
          </li>
        );
      })}
    </ul>
  );
}
