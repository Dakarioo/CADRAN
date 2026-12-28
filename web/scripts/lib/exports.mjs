// Reads one set of public exports and refuses it unless it can be shown as it is.
import { readFileSync } from "node:fs";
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
];
export const CSV_NAMES = ["brands_summary", "reference_prices"];
/** The site knows this major version only: another one may have renamed or removed a field. */
export const SCHEMA_MAJOR = "2";
const SCHEMA_DIRECTORY = join(REPOSITORY, "schemas/exports/2.0");

const readJson = (path) => JSON.parse(readFileSync(path, "utf8"));

const ajv = new Ajv2020({ allErrors: true, strict: false });
addFormats.default(ajv);
const validators = Object.fromEntries(
  EXPORT_NAMES.map((name) => [
    name,
    ajv.compile(readJson(join(SCHEMA_DIRECTORY, `${name}.schema.json`))),
  ]),
);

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
  const validate = validators[name];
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

/** Country and founding year of the brands. The site shows neither, and no price depends on them. */
const OPTIONAL_SOURCES = new Set(["wikidata"]);

/** Sources of prices or exchange rates whose last collection failed. */
export const failedSources = (status) =>
  status.data.sources
    .filter((s) => s.consecutive_failures > 0)
    .map((s) => s.source_id)
    .filter((id) => !OPTIONAL_SOURCES.has(id));

/** Every export of a directory, checked. */
export function loadExports(
  directory,
  now = new Date(),
  contractOf = readContract,
) {
  const documents = {};
  for (const name of EXPORT_NAMES) {
    documents[name] = readJson(join(directory, `${name}.json`));
    checkEnvelope(name, documents[name]);
  }
  const moments = new Set(EXPORT_NAMES.map((n) => documents[n].generated_at));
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
  const displayed = new Set(prices.map((p) => p.source_id));
  const sources = new Map(
    EXPORT_NAMES.flatMap((n) => documents[n].sources).map((s) => [
      s.source_id,
      s,
    ]),
  );
  for (const id of displayed)
    if (!sources.has(id)) throw new Error(`${id} : prix sans source déclarée`);
  for (const source of sources.values())
    checkContract(
      source,
      displayed.has(source.source_id) ? ["public_display_allowed"] : [],
      now,
      contractOf(source.source_id),
    );
  return documents;
}
