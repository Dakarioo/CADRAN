// Reads one set of public exports and refuses it unless it can be shown as it is.
import { existsSync, readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { Ajv2020 } from "ajv/dist/2020.js";
import addFormats from "ajv-formats";

export const REPOSITORY = fileURLToPath(new URL("../../../", import.meta.url));
export const EXPORT_NAMES = [
  "market_overview",
  "brands_summary",
  "reference_prices",
  "price_history",
  "price_comparison",
  "source_coverage",
  "data_freshness",
  "pipeline_status",
  "second_hand_market",
];
export const CSV_NAMES = ["brands_summary", "reference_prices"];
/** The site knows this major version only: another one may have renamed or removed a field. */
export const SCHEMA_MAJOR = "2";
const SCHEMAS = join(REPOSITORY, "schemas/exports");
/** Minor versions known here, oldest first. The site online may still be written in an older one. */
const VERSIONS = readdirSync(SCHEMAS)
  .filter((v) => v.startsWith(`${SCHEMA_MAJOR}.`))
  .toSorted((a, b) => Number(a.split(".")[1]) - Number(b.split(".")[1]));
export const SCHEMA_DIRECTORY = join(SCHEMAS, VERSIONS.at(-1));

const readJson = (path) => JSON.parse(readFileSync(path, "utf8"));

const ajv = new Ajv2020({ allErrors: true, strict: false });
addFormats.default(ajv);
const schemaPath = (version, name) =>
  join(SCHEMAS, version, `${name}.schema.json`);
const validators = new Map();
/** Schema of the version the file declares; the most recent one for a later minor version. */
function validatorOf(name, declared) {
  const version = VERSIONS.includes(declared) ? declared : VERSIONS.at(-1);
  const key = `${version}/${name}`;
  if (!existsSync(schemaPath(version, name))) return undefined;
  if (!validators.has(key))
    validators.set(key, ajv.compile(readJson(schemaPath(version, name))));
  return validators.get(key);
}

export function readContract(sourceId) {
  if (!/^[a-z0-9_]+$/.test(sourceId))
    throw new Error(`identifiant de source refusé : ${sourceId}`);
  try {
    return readJson(join(REPOSITORY, "data/contracts", `${sourceId}.json`));
  } catch {
    throw new Error(`${sourceId} : aucun contrat dans le dépôt`);
  }
}

/** Throws with every reason when the file cannot be published. */
export function checkEnvelope(name, document) {
  if (document?.data_origin !== "real")
    throw new Error(
      `${name} : provenance « ${document?.data_origin} », seules les données réelles sont publiées`,
    );
  if (String(document.schema_version).split(".")[0] !== SCHEMA_MAJOR)
    throw new Error(
      `${name} : version ${document.schema_version}, le site lit la version ${SCHEMA_MAJOR}`,
    );
  if (document.name !== name)
    throw new Error(`${name} : le fichier contient « ${document.name} »`);
  const validate = validatorOf(name, String(document.schema_version));
  if (!validate)
    throw new Error(`${name} : inconnu en version ${document.schema_version}`);
  if (!validate(document))
    throw new Error(
      `${name} : ${validate.errors
        .slice(0, 5)
        .map((e) => `${e.instancePath || "/"} ${e.message}`)
        .join(" ; ")}`,
    );
}

/** What the contract of the repository grants today, whatever it granted when the file was written. */
export function checkContract(source, uses, now, contract) {
  const reasons = ["permission_status", "public_aggregation_allowed", ...uses]
    .filter((key) => contract[key] !== "granted")
    .map((key) => `${key} = ${contract[key]}`);
  if (
    contract.expires_at &&
    contract.expires_at < now.toISOString().slice(0, 10)
  )
    reasons.push(`contrat expiré le ${contract.expires_at}`);
  if (contract.license !== source.license)
    reasons.push(
      `licence « ${source.license} » au lieu de « ${contract.license} »`,
    );
  if (reasons.length)
    throw new Error(`${source.source_id} : ${reasons.join(", ")}`);
}

/**
 * Wikidata: country and founding year of the brands, that the site does not show. Timepiece Hunter: a monthly
 * file, already stored and dated by its edition. A failed reading of either changes no price of the day.
 */
const OPTIONAL_SOURCES = new Set(["wikidata", "timepiecehunter"]);

/** Sources of daily prices or exchange rates whose last collection failed. */
export const failedSources = (status) =>
  status.data.sources
    .filter((s) => s.consecutive_failures > 0)
    .map((s) => s.source_id)
    .filter((id) => !OPTIONAL_SOURCES.has(id));

const observationsOf = (documents) =>
  new Map(
    documents.data_freshness.data.map((s) => [s.source_id, s.observations]),
  );
/** Sources whose stored observations are clearly fewer than those already published. */
export function lostHistory(published, candidate) {
  const after = observationsOf(candidate);
  return [...observationsOf(published)]
    .filter(([id, before]) => (after.get(id) ?? 0) < before * 0.9)
    .map(
      ([id, before]) => `${id} (${after.get(id) ?? 0} au lieu de ${before})`,
    );
}

/** Every export of a directory, checked. */
export function loadExports(
  directory,
  now = new Date(),
  contractOf = readContract,
) {
  const documents = {};
  const version = String(
    readJson(join(directory, `${EXPORT_NAMES[0]}.json`)).schema_version,
  );
  for (const name of EXPORT_NAMES) {
    // An export added since that version is absent, and the pages say nothing about it.
    if (VERSIONS.includes(version) && !existsSync(schemaPath(version, name)))
      continue;
    documents[name] = readJson(join(directory, `${name}.json`));
    checkEnvelope(name, documents[name]);
  }
  const all = Object.values(documents);
  const moments = new Set(all.map((d) => d.generated_at));
  if (moments.size !== 1)
    throw new Error("les fichiers viennent de plusieurs calculs");
  const prices = [
    ...documents.reference_prices.data,
    ...documents.price_comparison.data.references,
  ].flatMap((r) => r.prices);
  // These addresses become links: nothing but a web page may be behind them.
  for (const { url } of prices)
    if (url !== null && !url.startsWith("https://"))
      throw new Error(`adresse refusée : ${url}`);
  const medians = documents.second_hand_market?.data.references ?? [];
  const displayed = new Set([...prices, ...medians].map((p) => p.source_id));
  // Every declaration counts: two files may not give two licences to one source.
  const sources = new Map(
    all
      .flatMap((d) => d.sources)
      .map((s) => [`${s.source_id} ${s.license}`, s]),
  );
  const declared = new Set([...sources.values()].map((s) => s.source_id));
  for (const id of displayed)
    if (!declared.has(id)) throw new Error(`${id} : prix sans source déclarée`);
  for (const source of sources.values())
    checkContract(
      source,
      displayed.has(source.source_id) ? ["public_display_allowed"] : [],
      now,
      contractOf(source.source_id),
    );
  return documents;
}
