import {
  EXPORT_SCHEMA_MAJOR,
  SITE_SCHEMA_MAJOR,
  type ExportName,
} from "../types/site";

export type DataErrorKind =
  "network" | "not_found" | "invalid" | "incompatible" | "synthetic";

export class DataError extends Error {
  readonly kind: DataErrorKind;
  constructor(kind: DataErrorKind, message: string) {
    super(message);
    this.name = "DataError";
    this.kind = kind;
  }
}

type Check = (value: unknown) => boolean;
const text: Check = (v) => typeof v === "string";
const count: Check = (v) =>
  typeof v === "number" && Number.isFinite(v) && v >= 0;
const amount: Check = (v) =>
  v === null || (typeof v === "number" && Number.isFinite(v));
const list =
  (item: Check): Check =>
  (v) =>
    Array.isArray(v) && v.every(item);
const shape =
  (fields: Record<string, Check>): Check =>
  (v) =>
    typeof v === "object" &&
    v !== null &&
    Object.entries(fields).every(([key, check]) =>
      check((v as Record<string, unknown>)[key]),
    );

const statistic = {
  source_id: text,
  price_type: text,
  status: text,
  listings: count,
  min_eur: amount,
  q1_eur: amount,
  median_eur: amount,
  q3_eur: amount,
  max_eur: amount,
};
const price = shape({
  source_id: text,
  price_type: text,
  price_eur: count,
  observed_on: text,
});
const optional =
  (check: Check): Check =>
  (v) =>
    v === null || check(v);
const secondHand = {
  source_id: text,
  snapshot_on: text,
  currency: text,
  amount: count,
  amount_eur: amount,
};
const secondHandReference = shape({
  ...secondHand,
  reference: text,
  listings_located: count,
  areas: list(
    shape({ area: text, listings: count, sellers: count, gap_ratio: amount }),
  ),
  history: list(shape({ snapshot_on: text, amount: count })),
});
const watch = {
  watch_id: text,
  brand: text,
  model: text,
  reference: text,
  prices: list(price),
};
const siteWatch = {
  ...watch,
  second_hand: optional(
    shape({ ...secondHand, listings: count, countries: count }),
  ),
};

/**
 * Fields the pages rely on. The complete schema is checked before each publication; this second check covers
 * what can still happen afterwards: a truncated answer, a page of another site, a file from another version.
 */
const EXPORT_DATA: Record<ExportName, Check> = {
  market_overview: shape({
    totals: shape({ references: count, brands: count, priced_watches: count }),
    statistics: list(shape(statistic)),
    categories: list(shape({ ...statistic, group: text })),
    countries: list(shape({ ...statistic, group: text })),
  }),
  brands_summary: shape({ brands: list(shape({ ...statistic, brand: text })) }),
  reference_prices: list(shape(watch)),
  price_history: shape({
    series: list(
      shape({
        source_id: text,
        price_type: text,
        status: text,
        points: list(shape({ day: text })),
      }),
    ),
    constant_indexes: list(
      shape({ source_id: text, status: text, reasons: list(text) }),
    ),
  }),
  price_comparison: shape({
    references: list(
      shape({
        brand: text,
        reference: text,
        verdict: text,
        prices: list(price),
      }),
    ),
  }),
  source_coverage: shape({
    sources: list(
      shape({
        source_id: text,
        watches: count,
        brands: count,
        references: count,
      }),
    ),
    overlaps: list(shape({ sources: list(text), references: count })),
    closed: list(shape({ provider: text, reason: text })),
  }),
  data_freshness: list(
    shape({ source_id: text, status: text, last_day: text }),
  ),
  pipeline_status: shape({
    state: text,
    persistence: shape({ kind: text, guarantee: text }),
  }),
  second_hand_market: shape({ references: list(secondHandReference) }),
};

const SITE_DATA: Record<string, Check> = {
  manifest: shape({
    published_at: text,
    sources: list(shape({ source_id: text, provider: text })),
    second_hand: optional(
      shape({ source_id: text, references: count, snapshot_on: text }),
    ),
  }),
  catalogue: shape({ watches: list(shape(siteWatch)) }),
  montres: shape({
    watch: shape({
      ...siteWatch,
      second_hand_market: optional(secondHandReference),
      source_url: text,
      history: list(shape({ points: list(shape({ observed_on: text })) })),
    }),
  }),
};

const major = (version: unknown) => String(version).split(".")[0];

/** Returns the document unchanged, or throws the reason why it cannot be shown. */
export function validate(key: string, document: unknown): unknown {
  if (typeof document !== "object" || document === null)
    throw new DataError(
      "invalid",
      `${key} n’est pas un document JSON attendu.`,
    );
  const value = document as Record<string, unknown>;
  const [folder = "", name = ""] = key.split("/");
  if (folder === "exports") {
    if (value.data_origin !== "real")
      throw new DataError(
        "synthetic",
        `${key} ne contient pas de données réelles.`,
      );
    if (major(value.schema_version) !== EXPORT_SCHEMA_MAJOR)
      throw new DataError(
        "incompatible",
        `${key} est en version ${String(value.schema_version)}.`,
      );
    if (
      value.name !== name ||
      !text(value.generated_at) ||
      !EXPORT_DATA[name as ExportName]?.(value.data)
    )
      throw new DataError(
        "invalid",
        `La structure de ${key} n’est pas celle attendue.`,
      );
    return document;
  }
  if (major(value.site_schema) !== SITE_SCHEMA_MAJOR)
    throw new DataError(
      "incompatible",
      `${key} est en version ${String(value.site_schema)}.`,
    );
  if (
    !text(value.data_as_of) ||
    !text(value.generated_at) ||
    !SITE_DATA[folder]?.(value)
  )
    throw new DataError(
      "invalid",
      `La structure de ${key} n’est pas celle attendue.`,
    );
  return document;
}
