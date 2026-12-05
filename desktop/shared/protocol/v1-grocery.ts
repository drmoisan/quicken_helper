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
