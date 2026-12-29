// Turns the public exports into what the browser loads: an index, one file per watch, and a manifest.
import { createHash } from "node:crypto";
import {
  copyFileSync,
  existsSync,
  mkdirSync,
  readFileSync,
  rmSync,
  writeFileSync,
} from "node:fs";
import { join } from "node:path";
import {
  CSV_NAMES,
  EXPORT_NAMES,
  REPOSITORY,
  readContract,
} from "./exports.mjs";

/** Shape of catalogue.json, montres/*.json and manifest.json. Same rule as the exports: major = breaking. */
export const SITE_SCHEMA = "1.1";

const FACTS = [
  "movement_type",
  "case_material",
  "case_diameter_mm",
  "water_resistance_m",
  "release_year",
];

/** Medians of pre-owned watches by reference of the catalogue. They stay apart from the prices. */
const mediansOf = (documents) =>
  new Map(
    (documents.second_hand_market?.data.references ?? [])
      .filter((r) => r.watch_id !== null)
      .map((r) => [r.watch_id, r]),
  );

/** The export says which references exist and what they cost; the catalogue adds what the maker publishes. */
export function joinCatalogue(
  references,
  catalogue,
  medians = new Map(),
  warn = console.warn,
) {
  const known = new Map(catalogue.map((w) => [w.watch_id, w]));
  return references.flatMap(
    ({ watch_id, brand, collection, model, reference, prices }) => {
      const entry = known.get(watch_id);
      if (!entry) {
        warn(`${watch_id} : retirée du catalogue vérifié, donc non publiée`);
        return [];
      }
      if (entry.reference_number !== reference || entry.brand !== brand)
        throw new Error(`${watch_id} : identité différente dans le catalogue`);
      if (!/^[a-z0-9-]+$/.test(watch_id))
        throw new Error(
          `${watch_id} : identifiant inutilisable dans une adresse`,
        );
      return [
        {
          watch_id,
          brand,
          collection,
          model,
          reference,
          ...Object.fromEntries(FACTS.map((key) => [key, entry[key] ?? null])),
          prices: prices.map(({ price_label: _, ...price }) => price),
          second_hand: summary(medians.get(watch_id)),
        },
      ];
    },
  );
}

const summary = (median) =>
  median
    ? {
        source_id: median.source_id,
        snapshot_on: median.snapshot_on,
        currency: median.currency,
        amount: median.amount,
        amount_eur: median.amount_eur,
        listings: median.listings_located,
        countries: median.areas.length,
      }
    : null;

export function watchFiles(watches, catalogue, documents) {
  const known = new Map(catalogue.map((w) => [w.watch_id, w]));
  const medians = mediansOf(documents);
  return watches.map((watch) => {
    const entry = known.get(watch.watch_id);
    return {
      ...watch,
      source_url: entry.source_url,
      source_verified_at: entry.source_verified_at,
      verification_method: entry.verification_method,
      history: documents.price_history.data.references
        .filter((s) => s.watch_id === watch.watch_id)
        .map(({ watch_id: _, ...series }) => series),
      second_hand_market: medians.get(watch.watch_id) ?? null,
      comparison:
        documents.price_comparison.data.references
          .filter(
            (r) => r.brand === watch.brand && r.reference === watch.reference,
          )
          .map(({ verdict, gap_eur, gap_ratio, days_apart }) => ({
            verdict,
            gap_eur,
            gap_ratio,
            days_apart,
          }))[0] ?? null,
    };
  });
}

const envelope = (documents) => ({
  site_schema: SITE_SCHEMA,
  data_as_of: documents.market_overview.data_as_of,
  generated_at: documents.market_overview.generated_at,
});

export function writeSiteData(output, chosen, { now, commit }) {
  const { documents, directory, origin } = chosen;
  const catalogue = JSON.parse(
    readFileSync(join(REPOSITORY, "data/catalog/watches.json"), "utf8"),
  ).watches;
  const candidates = JSON.parse(
    readFileSync(join(REPOSITORY, "data/catalog/candidates.json"), "utf8"),
  );
  const watches = joinCatalogue(
    documents.reference_prices.data,
    catalogue,
    mediansOf(documents),
  );
  rmSync(output, { recursive: true, force: true });
  mkdirSync(join(output, "exports"), { recursive: true });
  mkdirSync(join(output, "montres"));

  // Exports are copied byte for byte: what a visitor downloads is what the engine published.
  const files = {};
  const names = EXPORT_NAMES.filter((name) => documents[name]);
  for (const name of [
    ...names.map((n) => `${n}.json`),
    ...CSV_NAMES.map((n) => `${n}.csv`),
  ]) {
    const source = join(directory, name);
    if (!existsSync(source)) continue;
    copyFileSync(source, join(output, "exports", name));
    const bytes = readFileSync(source);
    files[name] = {
      bytes: bytes.length,
      sha256: createHash("sha256").update(bytes).digest("hex"),
    };
  }
  const write = (name, value) =>
    writeFileSync(join(output, name), JSON.stringify(value));
  write("catalogue.json", { ...envelope(documents), watches });
  for (const watch of watchFiles(watches, catalogue, documents))
    write(`montres/${watch.watch_id}.json`, { ...envelope(documents), watch });

  const sources = new Map(
    names.flatMap((n) => documents[n].sources).map((s) => [s.source_id, s]),
  );
  const market = documents.second_hand_market;
  write("manifest.json", {
    ...envelope(documents),
    published_at: now.toISOString(),
    release: now.toISOString().replace(/[^0-9TZ]/g, ""),
    origin,
    commit,
    candidates: candidates.candidates.length,
    export_schema: documents.market_overview.schema_version,
    second_hand: market?.data.references.length
      ? {
          source_id: market.data.references[0].source_id,
          references: market.data.references.length,
          brands: [...new Set(market.data.references.map((r) => r.brand))],
          snapshot_on: market.data_as_of,
        }
      : null,
    sources: [...sources.values()].map((source) => ({
      ...source,
      refresh_interval_days: readContract(source.source_id)
        .refresh_interval_days,
    })),
    files,
  });
  return watches;
}
