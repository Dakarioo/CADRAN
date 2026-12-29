// TypeScript types of the exports, written from the JSON Schema that Python publishes.
// With --check, fails when the committed file no longer matches the schemas.
import { readFileSync, writeFileSync } from "node:fs";
import { basename, join } from "node:path";
import { fileURLToPath } from "node:url";
import { compile } from "json-schema-to-typescript";
import { format, resolveConfig } from "prettier";
import { EXPORT_NAMES, SCHEMA_DIRECTORY } from "./lib/exports.mjs";

const target = fileURLToPath(
  new URL("../src/types/exports.ts", import.meta.url),
);
const properties = {};
const definitions = {};
for (const name of EXPORT_NAMES) {
  const {
    $schema: _,
    $defs,
    ...schema
  } = JSON.parse(
    readFileSync(join(SCHEMA_DIRECTORY, `${name}.schema.json`), "utf8"),
  );
  Object.assign(definitions, $defs, { [schema.title]: schema });
  properties[name] = { $ref: `#/$defs/${schema.title}` };
}
// Property titles would become dozens of one-line aliases: only object and enum titles name a type.
const strip = (node, isNamed) => {
  if (Array.isArray(node)) return node.map((n) => strip(n, false));
  if (!node || typeof node !== "object") return node;
  // Fixed-length lists hold items of one type here, and the generator does not read « prefixItems ».
  if (node.prefixItems) node = { type: "array", items: node.prefixItems[0] };
  return Object.fromEntries(
    Object.entries(node)
      .filter(
        ([key, value]) =>
          isNamed || key !== "title" || typeof value !== "string",
      )
      .map(([key, value]) => [
        key,
        key === "$defs" || key === "properties"
          ? Object.fromEntries(
              Object.entries(value).map(([k, v]) => [
                k,
                strip(v, key === "$defs"),
              ]),
            )
          : strip(value, false),
      ]),
  );
};
const source = await compile(
  strip(
    {
      title: "Exports",
      type: "object",
      additionalProperties: false,
      required: EXPORT_NAMES,
      properties,
      $defs: definitions,
    },
    true,
  ),
  "Exports",
  {
    bannerComment: `// Généré par « npm run types » à partir de schemas/exports/${basename(SCHEMA_DIRECTORY)}. Ne pas modifier à la main.`,
    ignoreMinAndMaxItems: true,
    format: false,
  },
);
const output = await format(source, {
  ...(await resolveConfig(target)),
  parser: "typescript",
});
if (process.argv.includes("--check")) {
  if (readFileSync(target, "utf8").replaceAll("\r\n", "\n") !== output) {
    console.error(
      "src/types/exports.ts ne correspond plus aux schémas : lancer « npm run types ».",
    );
    process.exit(1);
  }
  console.log("Types conformes aux schémas.");
} else {
  writeFileSync(target, output);
  console.log("src/types/exports.ts écrit.");
}
