import type {
  Availability,
  Exports,
  PublicSource,
  RecordedPrice,
  ReferenceSeries,
  SecondHandReference,
} from "./exports";

/** Written by scripts/prepare-data.mjs. Raise the major version in both places when a field changes. */
export const SITE_SCHEMA_MAJOR = "1";
export const EXPORT_SCHEMA_MAJOR = "2";

interface Dated {
  site_schema: string;
  /** Day of the latest observation. */
  data_as_of: string;
  /** Moment of the calculation. */
  generated_at: string;
}

export interface ManifestSource extends PublicSource {
  refresh_interval_days: number;
}

export interface Manifest extends Dated {
  /** Moment of the publication of the site: says nothing about the age of the data. */
  published_at: string;
  /** Folder of this publication: data/releases/<release>/. */
  release: string;
  origin: {
    kind: "daily_run" | "live_site" | "local" | "repository";
    run_id: string | null;
  };
  commit: string | null;
  candidates: number;
  /** Version of the exports behind these pages. */
  export_schema: string;
  /** Medians of pre-owned watches, when a source allows their publication. */
  second_hand: {
    source_id: string;
    references: number;
    brands: string[];
    snapshot_on: string;
  } | null;
  sources: ManifestSource[];
  files: Record<string, { bytes: number; sha256: string }>;
}

export type Price = Omit<RecordedPrice, "price_label">;

/** Median of asking prices, computed by its publisher. It is not the price of one watch. */
export interface SecondHand {
  source_id: string;
  snapshot_on: string;
  currency: string;
  amount: number;
  /** ``null`` when no exchange rate was known on that day. */
  amount_eur: number | null;
  listings: number;
  countries: number;
}

export interface Watch {
  watch_id: string;
  brand: string;
  collection: string;
  model: string;
  reference: string;
  movement_type: string | null;
  case_material: string | null;
  case_diameter_mm: number | null;
  water_resistance_m: number | null;
  release_year: number | null;
  prices: Price[];
  second_hand: SecondHand | null;
}

export interface Catalogue extends Dated {
  watches: Watch[];
}

export interface WatchDetail extends Watch {
  source_url: string;
  source_verified_at: string;
  verification_method: "official_page" | "search_index";
  history: Omit<ReferenceSeries, "watch_id">[];
  second_hand_market: SecondHandReference | null;
  comparison: {
    verdict: "comparable" | "gtin_conflict" | "diameter_conflict";
    gap_eur: number | null;
    gap_ratio: number | null;
    days_apart: number;
  } | null;
}

export interface WatchFile extends Dated {
  watch: WatchDetail;
}

export type ExportName = keyof Exports;
export type { Availability };
