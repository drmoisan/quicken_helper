/**
 * Hand-written TypeScript types of the probe and grocery methods of the sidecar protocol v1.
 * This module holds type declarations only and imports no other module; v1-methods.ts
 * refers to these types from its MethodMap. The contract tests under tests/desktop/contracts
 * pin them to contracts/sidecar-protocol/v1.
 */

/** Parameters of `probe.run`. */
export interface ProbeRunParams {
  /** The QDX file to probe. */
  readonly qdx_path: string;
  /** An optional QIF file to compare; a path that does not exist is reported as absent. */
  readonly data_model_path?: string;
  /** An optional report file (`.txt`) or output directory; omitted, nothing is written. */
  readonly out_path?: string;
}

/** The `task.finished` result of `probe.run`. */
export interface ProbeRunFinishedResult {
  /** The probe report, exactly as the probe produced it. */
  readonly report_text: string;
  /** The report file written, or null when no output path was given. */
  readonly report_path: string | null;
  /** The directory that holds the artifacts, or null when no output path was given. */
  readonly artifacts_dir: string | null;
  /** The artifact files written, in the order the probe wrote them. */
  readonly artifacts: readonly string[];
}

/** The BLS price-source settings of the `grocery` settings section. */
export interface GroceryBlsSettingsDocument {
  /** Whether the BLS average-price source is used. */
  readonly enabled?: boolean;
  /** The BLS area code of the price series. */
  readonly area_code?: string;
}

/** The price-source settings of the `grocery` settings section. */
export interface GroceryPriceSourcesDocument {
  /** The BLS price source. */
  readonly bls?: GroceryBlsSettingsDocument;
}

/** The `grocery` section of the settings document. */
export interface GrocerySettingsDocument {
  /** Whether grocery analysis runs. */
  readonly analysis_enabled: boolean;
  /** The working grocery list file, or null for the data-directory default. */
  readonly lists_path?: string | null;
  /** The baseline override table, or null for the data-directory default. */
  readonly overrides_path?: string | null;
  /** The baseline price sources. */
  readonly price_sources?: GroceryPriceSourcesDocument;
  /** The age in days at which a cached price is requested again (1 to 365). */
  readonly price_cache_refresh_days?: number;
}

/** A partial change of the `grocery` settings section: every member is optional. */
export type GrocerySettingsChanges = Partial<GrocerySettingsDocument>;

/** An optional inclusive range of ISO dates (`YYYY-MM-DD`). */
export interface GroceryDateRange {
  /** The first date of the range; omitted, the range has no lower bound. */
  readonly date_from?: string;
  /** The last date of the range; omitted, the range has no upper bound. */
  readonly date_to?: string;
}

/** Parameters of `grocery.analysis.run`. */
export interface GroceryAnalysisRunParams extends GroceryDateRange {
  /** Whether stored lines of the range are recomputed; omitted, it is false. */
  readonly reanalyze?: boolean;
}

/** The `task.finished` result of `grocery.analysis.run`. */
export interface GroceryAnalysisFinishedResult {
  /** `disabled` when the analysis setting is off; nothing was analyzed then. */
  readonly status: "completed" | "disabled";
  readonly items_analyzed: number;
  readonly transactions_analyzed: number;
  /** The number of analyzed lines that need review. */
  readonly flagged_count: number;
  /** The number of transactions whose buckets do not sum to the subtotal. */
  readonly mismatch_count: number;
}

/** The classification of a grocery item. */
export type GroceryClassification = "necessary" | "discretionary";

/** The four bucket amounts of a transaction or a report, as decimal strings. */
export interface GroceryBuckets {
  readonly subtotal: string;
  readonly necessary: string;
  readonly premium: string;
  readonly discretionary: string;
}

/** One analyzed item of a report transaction. */
export interface GroceryReportItem {
  readonly description: string;
  readonly classification: GroceryClassification;
  /** Whether the classification came from the list file or from a judgment. */
  readonly source_tag: "List" | "Judgment";
  /** The origin of the baseline price; null for a discretionary item. */
  readonly baseline_source: "override" | "bls" | "estimated" | null;
  /** The review flag and the reason codes of the item. */
  readonly flags: readonly string[];
}

/** One transaction row of the grocery report. */
export interface GroceryReportTransaction extends GroceryBuckets {
  readonly transaction_key: string;
  /** The purchase date (`YYYY-MM-DD`). */
  readonly date: string;
  readonly merchant: string;
  /** `mismatch` when the buckets do not sum to the subtotal. */
  readonly status: "ok" | "mismatch";
  readonly items: readonly GroceryReportItem[];
}

/** Result of `grocery.report.get`. */
export interface GroceryReportResult {
  /** Sums over `transactions` only. */
  readonly totals: GroceryBuckets;
  readonly transactions: readonly GroceryReportTransaction[];
}

/** One canonical entry of a grocery list with its aliases. */
export interface GroceryListEntry {
  readonly canonical: string;
  readonly aliases: readonly string[];
}

/** Result of `grocery.lists.get`. */
export interface GroceryListsResult {
  /** The version of the active lists; a correction changes it. */
  readonly version: string;
  readonly necessary: readonly GroceryListEntry[];
  readonly discretionary: readonly GroceryListEntry[];
}

/** Parameters of `grocery.lists.correct`. */
export interface GroceryCorrectParams {
  /** The item description being corrected. */
  readonly description: string;
  /** The list the description belongs to. */
  readonly classification: GroceryClassification;
  /** The entry that receives the description as an alias; omitted, an entry is created. */
  readonly canonical?: string;
}

/** Result of `grocery.lists.correct`. */
export interface GroceryCorrectResult {
  /** The list version after the correction. */
  readonly version: string;
  /** Whether the lists changed. */
  readonly applied: boolean;
}

/** Result of `grocery.overrides.status`: the state of the baseline override table. */
export interface GroceryOverridesResult {
  readonly path: string;
  readonly present: boolean;
  /** False when the table exists and failed validation. */
  readonly valid: boolean;
  readonly entry_count: number;
  readonly errors: readonly string[];
}
