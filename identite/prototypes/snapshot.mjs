// Lecture seule. On refuse un nouvel instantané avant revue des droits et du périmètre.
import { readFileSync, writeFileSync } from "node:fs";
import assert from "node:assert/strict";
const read = (path) =>
  JSON.parse(readFileSync("../../" + path + ".json", "utf8"));
const load = (name) => {
  const doc = read("reports/phase_03/exports/" + name);
  assert.equal(doc.name, name);
  assert.equal(doc.data_origin, "real");
  assert.equal(doc.data_as_of, "2026-12-28");
  assert.equal(doc.schema_version, "2.0");
  assert(["available", "partial", "insufficient_data"].includes(doc.status));
  return doc;
};
const market = load("market_overview"),
  refs = load("reference_prices"),
  comparison = load("price_comparison"),
  brands = load("brands_summary"),
  freshness = load("data_freshness"),
  history = load("price_history");
const sources = market.sources;
assert.deepEqual(sources.map((s) => s.source_id).sort(), [
  "galerie_des_montres",
  "mostexpensivewatches",
  "mywatchprices",
]);
for (const source of sources) {
  const rights = read("data/contracts/" + source.source_id);
  for (const key of [
    "permission_status",
    "public_display_allowed",
    "redistribution_allowed",
    "public_aggregation_allowed",
  ])
    assert.equal(rights[key], "granted");
  assert.equal(source.license, rights.license);
  assert.equal(source.terms_url, rights.terms_url);
  assert(!rights.expires_at);
  source.last_day = freshness.data.find(
    (f) => f.source_id === source.source_id,
  ).last_day;
}
const cat = read("data/catalog/watches").watches;
const watches = refs.data.map(
  ({ watch_id, brand, collection, model, reference, prices, status }) => {
    const w = cat.find((x) => x.watch_id === watch_id);
    assert(w && w.reference_number === reference && w.brand === brand);
    assert.equal(status, prices.length ? "available" : "insufficient_data");
    for (const p of prices) {
      assert(["mywatchprices", "galerie_des_montres"].includes(p.source_id));
      assert.equal(
        p.price_type,
        p.source_id === "mywatchprices" ? "retail_list" : "retail_offer",
      );
      assert(p.price_eur > 0 && p.url.startsWith("https://"));
    }
    const {
      case_diameter_mm,
      case_material,
      movement_type,
      water_resistance_m,
      release_year,
      source_url,
      verification_method,
      source_verified_at,
    } = w;
    assert(source_url.startsWith("https://"));
    return {
      watch_id,
      brand,
      collection,
      model,
      reference,
      prices,
      status,
      case_diameter_mm,
      case_material,
      movement_type,
      water_resistance_m,
      release_year,
      source_url,
      verification_method,
      source_verified_at,
    };
  },
);
assert.equal(watches.length, 219);
assert.equal(watches.filter((w) => w.prices.length).length, 161);
const pairs = comparison.data.references.filter(
  (r) => r.verdict === "comparable",
);
assert.equal(pairs.length, 11);
const stats = [...market.data.statistics, ...brands.data.brands];
for (const row of stats) {
  assert(sources.some((s) => s.source_id === row.source_id));
  assert(["partial", "available", "insufficient_data"].includes(row.status));
  if (row.status === "insufficient_data") assert.equal(row.median_eur, null);
  else
    assert(
      row.listings >= 5 &&
        row.q1_eur <= row.median_eur &&
        row.median_eur <= row.q3_eur,
    );
}
assert.equal(history.status, "insufficient_data");
writeFileSync(
  "src/snapshot.json",
  JSON.stringify({
    watches,
    sources,
    stats: market.data.statistics,
    byBrand: brands.data.brands,
    pairs,
    warnings: [
      refs.warning,
      market.warning,
      comparison.warning,
      history.warning,
    ],
    day: market.data_as_of,
  }),
);
// Conserver les licences avec les polices et bibliothèques dans le build local.
const packages = [
  "react",
  "react-dom",
  "scheduler",
  "lucide-react",
  "@fontsource/ibm-plex-mono",
  ...["eb-garamond", "ibm-plex-sans", "manrope", "source-serif-4"].map(
    (n) => "@fontsource-variable/" + n,
  ),
];
writeFileSync(
  "public/LICENCES.txt",
  packages
    .map(
      (p) =>
        p + "\n\n" + readFileSync("node_modules/" + p + "/LICENSE", "utf8"),
    )
    .join("\n\n"),
);
console.log(
  "Phase 03 ·",
  watches.length,
  "fiches ·",
  pairs.length,
  "paires comparables",
);
