// Généré par « npm run types » à partir de schemas/exports/2.1. Ne pas modifier à la main.

/**
 * Real and synthetic data never share a database.
 */
export type DataOrigin = "real" | "synthetic";
export type Availability =
  "available" | "partial" | "insufficient_data" | "stale" | "not_authorized";
export type SourceKind =
  "listings" | "aggregates" | "metadata" | "exchange_rates";

export interface Exports {
  market_overview: MarketOverview;
  brands_summary: BrandsSummary;
  reference_prices: ReferencePrices;
  price_history: PriceHistory;
  price_comparison: PriceComparison;
  source_coverage: SourceCoverage;
  data_freshness: DataFreshness;
  pipeline_status: PipelineStatus;
  second_hand_market: SecondHandMarket;
}
/**
 * Export public CADRAN, version 2.1
 */
export interface MarketOverview {
  schema_version?: string;
  name?: "market_overview";
  data_origin: DataOrigin;
  generated_at: string;
  data_as_of: string | null;
  status: Availability;
  perimeter: string;
  price_nature: {
    [k: string]: string;
  };
  observations: number;
  sources: PublicSource[];
  methodology: string;
  restrictions: string[];
  warning: string;
  data: MarketOverviewData;
}
export interface PublicSource {
  source_id: string;
  provider: string;
  license: string;
  attribution: string;
  terms_url: string;
  coverage_limits: string | null;
}
export interface MarketOverviewData {
  totals: Totals;
  statistics: PublicStatistic[];
  categories: GroupStatistic[];
  countries: GroupStatistic[];
  conditions: GroupStatistic[];
}
/**
 * Counts over the sources whose contract allows publishing aggregates.
 */
export interface Totals {
  references: number;
  brands: number;
  priced_watches: number;
  references_in_several_sources: number;
  catalog_references: number;
  catalog_references_observed: number;
}
export interface PublicStatistic {
  source_id: string;
  price_type: string;
  status: Availability;
  unit?: "EUR";
  as_of: string;
  last_observed_on: string | null;
  window_days: number;
  method_version: string;
  listings: number;
  references: number;
  observations: number;
  min_eur: number | null;
  q1_eur: number | null;
  median_eur: number | null;
  q3_eur: number | null;
  max_eur: number | null;
  iqr_eur: number | null;
  dispersion: number | null;
  change_7d: number | null;
  change_7d_listings: number;
  change_30d: number | null;
  change_30d_listings: number;
}
export interface GroupStatistic {
  source_id: string;
  price_type: string;
  status: Availability;
  unit?: "EUR";
  as_of: string;
  last_observed_on: string | null;
  window_days: number;
  method_version: string;
  listings: number;
  references: number;
  observations: number;
  min_eur: number | null;
  q1_eur: number | null;
  median_eur: number | null;
  q3_eur: number | null;
  max_eur: number | null;
  iqr_eur: number | null;
  dispersion: number | null;
  change_7d: number | null;
  change_7d_listings: number;
  change_30d: number | null;
  change_30d_listings: number;
  group: string;
}
/**
 * Export public CADRAN, version 2.1
 */
export interface BrandsSummary {
  schema_version?: string;
  name?: "brands_summary";
  data_origin: DataOrigin;
  generated_at: string;
  data_as_of: string | null;
  status: Availability;
  perimeter: string;
  price_nature: {
    [k: string]: string;
  };
  observations: number;
  sources: PublicSource[];
  methodology: string;
  restrictions: string[];
  warning: string;
  data: BrandsSummaryData;
}
export interface BrandsSummaryData {
  brands: BrandStatistic[];
  models: ModelStatistic[];
}
export interface BrandStatistic {
  source_id: string;
  price_type: string;
  status: Availability;
  unit?: "EUR";
  as_of: string;
  last_observed_on: string | null;
  window_days: number;
  method_version: string;
  listings: number;
  references: number;
  observations: number;
  min_eur: number | null;
  q1_eur: number | null;
  median_eur: number | null;
  q3_eur: number | null;
  max_eur: number | null;
  iqr_eur: number | null;
  dispersion: number | null;
  change_7d: number | null;
  change_7d_listings: number;
  change_30d: number | null;
  change_30d_listings: number;
  brand: string;
}
export interface ModelStatistic {
  source_id: string;
  price_type: string;
  status: Availability;
  unit?: "EUR";
  as_of: string;
  last_observed_on: string | null;
  window_days: number;
  method_version: string;
  listings: number;
  references: number;
  observations: number;
  min_eur: number | null;
  q1_eur: number | null;
  median_eur: number | null;
  q3_eur: number | null;
  max_eur: number | null;
  iqr_eur: number | null;
  dispersion: number | null;
  change_7d: number | null;
  change_7d_listings: number;
  change_30d: number | null;
  change_30d_listings: number;
  brand: string;
  collection: string;
}
/**
 * Export public CADRAN, version 2.1
 */
export interface ReferencePrices {
  schema_version?: string;
  name?: "reference_prices";
  data_origin: DataOrigin;
  generated_at: string;
  data_as_of: string | null;
  status: Availability;
  perimeter: string;
  price_nature: {
    [k: string]: string;
  };
  observations: number;
  sources: PublicSource[];
  methodology: string;
  restrictions: string[];
  warning: string;
  data: ReferencePrice[];
}
export interface ReferencePrice {
  watch_id: string;
  brand: string;
  collection: string;
  model: string;
  reference: string;
  status: Availability;
  prices: RecordedPrice[];
  statistics: PublicStatistic[];
}
export interface RecordedPrice {
  source_id: string;
  price_type: string;
  price_label: string;
  amount: number;
  currency: string;
  /**
   * Montant en euros
   */
  price_eur: number;
  price_dated_on: string | null;
  observed_on: string;
  url: string | null;
}
/**
 * Export public CADRAN, version 2.1
 */
export interface PriceHistory {
  schema_version?: string;
  name?: "price_history";
  data_origin: DataOrigin;
  generated_at: string;
  data_as_of: string | null;
  status: Availability;
  perimeter: string;
  price_nature: {
    [k: string]: string;
  };
  observations: number;
  sources: PublicSource[];
  methodology: string;
  restrictions: string[];
  warning: string;
  data: PriceHistoryData;
}
export interface PriceHistoryData {
  series: PriceSeries[];
  references: ReferenceSeries[];
  constant_indexes: PublicIndex[];
}
/**
 * Statistics of one perimeter, day after day. A move may come from the assortment, not from prices.
 */
export interface PriceSeries {
  source_id: string;
  price_type: string;
  brand: string | null;
  status: Availability;
  points: SeriesPoint[];
}
export interface SeriesPoint {
  day: string;
  listings: number;
  q1_eur: number | null;
  median_eur: number | null;
  q3_eur: number | null;
}
/**
 * Price of one reference in one source: first observation, each change, latest observation.
 */
export interface ReferenceSeries {
  watch_id: string;
  source_id: string;
  price_type: string;
  currency: string;
  points: RecordedPoint[];
}
export interface RecordedPoint {
  observed_on: string;
  price_dated_on: string | null;
  amount: number;
}
export interface PublicIndex {
  source_id: string;
  price_type: string;
  status: Availability;
  index_version: string;
  reasons: string[];
  base_day: string | null;
  last_day: string | null;
  dates: number;
  panel: number;
  coverage: number | null;
  points: IndexValue[];
}
export interface IndexValue {
  day: string;
  value: number;
}
/**
 * Export public CADRAN, version 2.1
 */
export interface PriceComparison {
  schema_version?: string;
  name?: "price_comparison";
  data_origin: DataOrigin;
  generated_at: string;
  data_as_of: string | null;
  status: Availability;
  perimeter: string;
  price_nature: {
    [k: string]: string;
  };
  observations: number;
  sources: PublicSource[];
  methodology: string;
  restrictions: string[];
  warning: string;
  data: PriceComparisonData;
}
export interface PriceComparisonData {
  pairs: ComparedSources[];
  references: ComparedReference[];
}
export interface ComparedSources {
  sources: string[];
  status: Availability;
  references: number;
  median_gap_ratio: number | null;
}
export interface ComparedReference {
  brand: string;
  reference: string;
  verdict: "comparable" | "gtin_conflict" | "diameter_conflict";
  prices: ComparedPrice[];
  gap_eur: number | null;
  gap_ratio: number | null;
  days_apart: number;
}
export interface ComparedPrice {
  source_id: string;
  price_type: string;
  price_label: string;
  /**
   * Montant en euros
   */
  price_eur: number;
  price_dated_on: string | null;
  observed_on: string;
  url: string | null;
}
/**
 * Export public CADRAN, version 2.1
 */
export interface SourceCoverage {
  schema_version?: string;
  name?: "source_coverage";
  data_origin: DataOrigin;
  generated_at: string;
  data_as_of: string | null;
  status: Availability;
  perimeter: string;
  price_nature: {
    [k: string]: string;
  };
  observations: number;
  sources: PublicSource[];
  methodology: string;
  restrictions: string[];
  warning: string;
  data: SourceCoverageData;
}
export interface SourceCoverageData {
  sources: CoveredSource[];
  overlaps: SourceOverlap[];
  closed: ClosedSource[];
}
export interface CoveredSource {
  source_id: string;
  status: Availability;
  listings: number;
  watches: number;
  brands: number;
  references: number;
  priced: number;
  catalog_references: number;
  first_day: string;
  last_day: string;
  filled: {
    [k: string]: number;
  };
}
export interface SourceOverlap {
  sources: string[];
  brands: number;
  references: number;
}
export interface ClosedSource {
  source_id: string;
  provider: string;
  status?: "not_authorized";
  reason: string;
}
/**
 * Export public CADRAN, version 2.1
 */
export interface DataFreshness {
  schema_version?: string;
  name?: "data_freshness";
  data_origin: DataOrigin;
  generated_at: string;
  data_as_of: string | null;
  status: Availability;
  perimeter: string;
  price_nature: {
    [k: string]: string;
  };
  observations: number;
  sources: PublicSource[];
  methodology: string;
  restrictions: string[];
  warning: string;
  data: FreshSource[];
}
export interface FreshSource {
  source_id: string;
  kind: SourceKind;
  status: Availability;
  first_day: string;
  last_day: string;
  age_days: number;
  observations: number;
}
/**
 * Export public CADRAN, version 2.1
 */
export interface PipelineStatus {
  schema_version?: string;
  name?: "pipeline_status";
  data_origin: DataOrigin;
  generated_at: string;
  data_as_of: string | null;
  status: Availability;
  perimeter: string;
  price_nature: {
    [k: string]: string;
  };
  observations: number;
  sources: PublicSource[];
  methodology: string;
  restrictions: string[];
  warning: string;
  data: PipelineStatusData;
}
export interface PipelineStatusData {
  state:
    "healthy" | "degraded" | "failed" | "disabled" | "waiting_for_permission";
  last_run_at: string | null;
  last_run_status: string | null;
  last_run_trigger: string | null;
  last_successful_run_at: string | null;
  first_scheduled_run_at: string | null;
  issues_of_last_run: {
    [k: string]: number;
  };
  persistence: PublicPersistence;
  sources: PublicSourceState[];
}
export interface PublicPersistence {
  kind: "temporary_relay" | "local_file" | "local_server" | "remote_server";
  is_long_term: boolean;
  guarantee: string;
  run_days: number;
  observation_days: number;
}
export interface PublicSourceState {
  source_id: string;
  provider: string;
  state:
    "healthy" | "degraded" | "failed" | "disabled" | "waiting_for_permission";
  reasons: string[];
  last_attempt_at: string | null;
  last_success_at: string | null;
  consecutive_failures: number;
  success_rate: number | null;
  attempts: number;
  fetched: number | null;
  valid_prices: number | null;
  rejected: number | null;
  matching_rate: number | null;
  observations: number;
}
/**
 * Export public CADRAN, version 2.1
 */
export interface SecondHandMarket {
  schema_version?: string;
  name?: "second_hand_market";
  data_origin: DataOrigin;
  generated_at: string;
  data_as_of: string | null;
  status: Availability;
  perimeter: string;
  price_nature: {
    [k: string]: string;
  };
  observations: number;
  sources: PublicSource[];
  methodology: string;
  restrictions: string[];
  warning: string;
  data: SecondHandMarketData;
}
export interface SecondHandMarketData {
  editions: string[];
  references: SecondHandReference[];
}
/**
 * Median of the prices asked for one pre-owned reference, as computed by its publisher.
 */
export interface SecondHandReference {
  source_id: string;
  price_type: string;
  price_label: string;
  watch_id: string | null;
  brand: string;
  model: string;
  reference: string;
  status: Availability;
  snapshot_on: string;
  currency: string;
  amount: number;
  amount_eur: number | null;
  fx_rate_date: string | null;
  listings_located: number;
  areas: AreaMedian[];
  history: MedianPoint[];
}
export interface AreaMedian {
  area: string;
  listings: number;
  sellers: number;
  amount: number;
  amount_eur: number | null;
  /**
   * Rapport sans unité : 0,05 signifie 5 %
   */
  gap_ratio: number;
}
export interface MedianPoint {
  snapshot_on: string;
  amount: number;
  amount_eur: number | null;
}
