import type { JSX } from "react";

import type {
  ReviewItem,
  ReviewRow as ReviewRowData,
  ReviewSplit,
} from "../../shared/protocol/v1-review";
import { CategoryEditor } from "./CategoryEditor";
import {
  amountText,
  dateText,
  flagReasonsText,
  reviewStateLabel,
  splitCategoryText,
} from "./reviewFormat";
import { TagEditor } from "./TagEditor";

/** The text shown for an item without a category. */
export const NO_CATEGORY_TEXT = "No category";

/** Properties of ReviewRow. */
export interface ReviewRowProps {
  /** The built transaction. */
  readonly row: ReviewRowData;
  /** Whether the row shows its splits and items. */
  readonly expanded: boolean;
  /** Whether every control is disabled (a task or another action is running). */
  readonly disabled: boolean;
  /** Called with the transaction key when the user expands or collapses the row. */
  readonly onToggle: (transactionKey: string) => void;
  /** Called with the transaction key when the user approves the row. */
  readonly onApprove: (transactionKey: string) => void;
  /** Called when the user saves the category of one item. */
  readonly onSetCategory: (
    transactionKey: string,
    itemKey: string,
    category: string,
  ) => void;
  /** Called when the user sets the tag of one split. */
  readonly onSetTag: (
    transactionKey: string,
    position: number,
    tag: string,
  ) => void;
}

/**
 * Return the summary line of a row: date (when present), payee, amount, and state. The
 * amount is the received decimal string.
 *
 * @param row The built transaction.
 * @returns The summary text.
 */
export function rowSummaryText(row: ReviewRowData): string {
  const tail = `${row.payee} ${row.amount}, ${reviewStateLabel(row.review_state)}`;
  // An undated row starts with the payee instead of an empty date field.
  return row.date === null ? tail : `${dateText(row.date)} ${tail}`;
}

/**
 * Return the flag line of a row or item, or null when it has no flag.
 *
 * @param reasons The flag reason codes.
 * @returns The flag text, or null.
 */
function flagLine(reasons: ReviewRowData["flag_reasons"]): string | null {
  return reasons.length === 0 ? null : `Flags: ${flagReasonsText(reasons)}`;
}

/** Properties of SplitEntry. */
interface SplitEntryProps {
  readonly split: ReviewSplit;
  readonly disabled: boolean;
  readonly onSetTag: (position: number, tag: string) => void;
}

/**
 * One split: category and tag, memo, amount, and the tag editor.
 *
 * @param props The split and its callbacks.
 * @returns The list entry.
 */
function SplitEntry({
  split,
  disabled,
  onSetTag,
}: SplitEntryProps): JSX.Element {
  return (
    <li>
      <p>{`${splitCategoryText(split)}: ${split.memo} ${split.amount}`}</p>
      {/* The key resets the editor when the stored tag changes after a rebuild. */}
      <TagEditor
        key={split.tag}
        position={split.position}
        tag={split.tag}
        disabled={disabled}
        onSave={(tag) => {
          onSetTag(split.position, tag);
        }}
      />
    </li>
  );
}

/** Properties of ItemEntry. */
interface ItemEntryProps {
  readonly item: ReviewItem;
  readonly disabled: boolean;
  readonly onSetCategory: (itemKey: string, category: string) => void;
}

/**
 * One order item: description, category, amount, flags, and the category editor.
 *
 * @param props The item and its callbacks.
 * @returns The list entry.
 */
function ItemEntry({
  item,
  disabled,
  onSetCategory,
}: ItemEntryProps): JSX.Element {
  const flags = flagLine(item.flags);
  return (
    <li>
      <p>{`${item.description}: ${item.category ?? NO_CATEGORY_TEXT} ${amountText(item.amount)}`}</p>
      {flags === null ? null : <p>{flags}</p>}
      {/* The key resets the editor when the stored category changes after a rebuild. */}
      <CategoryEditor
        key={item.category ?? ""}
        description={item.description}
        category={item.category}
        disabled={disabled}
        onSave={(category) => {
          onSetCategory(item.item_key, category);
        }}
      />
    </li>
  );
}

/**
 * One built transaction of the review list: its summary, flags, Expand and Approve
 * buttons, and, when expanded, its splits and items keyed by position and `item_key`.
 *
 * @param props The row properties.
 * @returns The list entry.
 */
export function ReviewRow({
  row,
  expanded,
  disabled,
  onToggle,
  onApprove,
  onSetCategory,
  onSetTag,
}: ReviewRowProps): JSX.Element {
  const key = row.transaction_key;
  const flags = flagLine(row.flag_reasons);
  return (
    <li aria-label={`Transaction ${key}`}>
      <p>{rowSummaryText(row)}</p>
      {flags === null ? null : <p>{flags}</p>}
      <button
        type="button"
        aria-expanded={expanded}
        onClick={() => {
          onToggle(key);
        }}
      >
        {expanded ? "Collapse" : "Expand"}
      </button>
      <button
        type="button"
        disabled={disabled}
        onClick={() => {
          onApprove(key);
        }}
      >
        Approve
      </button>
      {expanded ? (
        <div>
          <ul aria-label="Splits">
            {row.splits.map((split) => (
              <SplitEntry
                key={split.position}
                split={split}
                disabled={disabled}
                onSetTag={(position, tag) => {
                  onSetTag(key, position, tag);
                }}
              />
            ))}
          </ul>
          <ul aria-label="Items">
            {row.items.map((item) => (
              <ItemEntry
                key={item.item_key}
                item={item}
                disabled={disabled}
                onSetCategory={(itemKey, category) => {
                  onSetCategory(key, itemKey, category);
                }}
              />
            ))}
          </ul>
        </div>
      ) : null}
    </li>
  );
}
