import type { ReactElement } from "react";

import { AmazonImportPanel } from "./amazon/AmazonImportPanel";
import {
  RECEIPT_SOURCE_ID,
  RECEIPT_SOURCE_LABEL,
  ReceiptImportPanel,
} from "./receipts/ReceiptImportPanel";
import {
  TARGET_SOURCE_ID,
  TARGET_SOURCE_LABEL,
  TargetSyncPanel,
} from "./target/TargetSyncPanel";
import {
  WALMART_SOURCE_ID,
  WALMART_SOURCE_LABEL,
  WalmartSyncPanel,
} from "./walmart/WalmartSyncPanel";

/** Properties every order source panel receives. */
export interface OrderSourcePanelProps {
  /** Called after the panel has imported orders, so the Orders view refreshes its list. */
  readonly onImported: () => void;
}

/** One registered order source: a unique id, a label, and its panel component. */
export interface OrderSourceEntry {
  /** Unique, lowercase kebab-case identifier, for example "example-export". */
  readonly id: string;
  /** Non-empty display label. */
  readonly label: string;
  /** The panel the Orders view renders for this source. */
  readonly Panel: (props: OrderSourcePanelProps) => ReactElement;
}

const kebabSegment = /^[a-z0-9]+$/;

/**
 * Return whether `id` is lowercase kebab-case: non-empty segments of lowercase letters
 * and digits joined by single hyphens.
 *
 * @param id The candidate identifier.
 * @returns Whether the identifier is lowercase kebab-case.
 */
function isKebabCase(id: string): boolean {
  return id.split("-").every((segment) => kebabSegment.test(segment));
}

/**
 * Validate the order source registry and return it unchanged.
 *
 * @param entries The registry entries.
 * @returns The same entries when every entry is valid.
 * @throws Error naming the offending id for an empty or non-kebab-case id, an empty
 *   label, or a duplicate id.
 */
export function validateOrderSources(
  entries: readonly OrderSourceEntry[],
): readonly OrderSourceEntry[] {
  const seen = new Set<string>();
  // Check each entry in registry order; the first invalid entry stops validation.
  for (const entry of entries) {
    if (entry.id === "") {
      throw new Error(`Order source id "${entry.id}" is empty.`);
    }
    if (!isKebabCase(entry.id)) {
      throw new Error(
        `Order source id "${entry.id}" is not lowercase kebab-case.`,
      );
    }
    if (entry.label.trim() === "") {
      throw new Error(`Order source "${entry.id}" has an empty label.`);
    }
    if (seen.has(entry.id)) {
      throw new Error(`Order source id "${entry.id}" is registered twice.`);
    }
    seen.add(entry.id);
  }
  return entries;
}

/**
 * The registered order sources: the Amazon export import (E14), then Target, Walmart,
 * and receipts. Each entry's panel is defined in its own component file (spec
 * `### Renderer panels`).
 */
export const ORDER_SOURCES: readonly OrderSourceEntry[] = validateOrderSources([
  { id: "amazon", label: "Amazon export", Panel: AmazonImportPanel },
  { id: TARGET_SOURCE_ID, label: TARGET_SOURCE_LABEL, Panel: TargetSyncPanel },
  {
    id: WALMART_SOURCE_ID,
    label: WALMART_SOURCE_LABEL,
    Panel: WalmartSyncPanel,
  },
  {
    id: RECEIPT_SOURCE_ID,
    label: RECEIPT_SOURCE_LABEL,
    Panel: ReceiptImportPanel,
  },
]);
