import type { JSX, KeyboardEvent } from "react";

/** One table row: its protocol index and its cell texts in column order. */
export interface IndexedRow {
  readonly index: number;
  readonly cells: readonly string[];
}

/** Properties of IndexedRowTable. */
export interface IndexedRowTableProps {
  /** The caption, which is also the table's accessible name. */
  readonly caption: string;
  /** The column headers in display order. */
  readonly columns: readonly string[];
  /** The rows in display order. */
  readonly rows: readonly IndexedRow[];
  /** The protocol index of the selected row, or null. */
  readonly selectedIndex: number | null;
  /** Called with the protocol index of the row the user selects. */
  readonly onSelect: (index: number) => void;
}

/**
 * An accessible single-selection table whose rows are keyed and addressed by the protocol
 * `index` (MD4, MD13). A row is selected by click, Enter, or Space.
 *
 * @param props The table properties.
 * @returns The table.
 */
export function IndexedRowTable({
  caption,
  columns,
  rows,
  selectedIndex,
  onSelect,
}: IndexedRowTableProps): JSX.Element {
  const onKeyDown = (
    event: KeyboardEvent<HTMLTableRowElement>,
    index: number,
  ): void => {
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      onSelect(index);
    }
  };
  return (
    <table>
      <caption>{caption}</caption>
      <thead>
        <tr>
          {columns.map((column, position) => (
            <th key={String(position)} scope="col">
              {column}
            </th>
          ))}
        </tr>
      </thead>
      <tbody>
        {rows.length === 0 ? (
          <tr>
            <td colSpan={columns.length}>No rows.</td>
          </tr>
        ) : (
          rows.map((row) => (
            <tr
              key={row.index}
              aria-selected={row.index === selectedIndex}
              tabIndex={0}
              onClick={() => {
                onSelect(row.index);
              }}
              onKeyDown={(event) => {
                onKeyDown(event, row.index);
              }}
            >
              {row.cells.map((cell, position) => (
                <td key={String(position)}>{cell}</td>
              ))}
            </tr>
          ))
        )}
      </tbody>
    </table>
  );
}
