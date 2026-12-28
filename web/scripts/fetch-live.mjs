// Copies the exports now online, so that a change of the code never publishes older data than the site shows.
//
//   node scripts/fetch-live.mjs <directory>
//
// No site yet (404) is normal the first time. Any other failure stops the publication: without this copy,
// the site could go back in time.
import { createHash } from "node:crypto";
import { mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { absolute } from "./lib/site.mjs";

const [directory] = process.argv.slice(2);
const read = async (path) => {
  const response = await fetch(absolute(`data/${path}?v=${Date.now()}`), {
    signal: AbortSignal.timeout(30_000),
  });
  if (!response.ok)
    throw Object.assign(new Error(`${path} : ${response.status}`), {
      status: response.status,
    });
  return Buffer.from(await response.arrayBuffer());
};

try {
  const manifest = JSON.parse(await read("manifest.json"));
  mkdirSync(directory, { recursive: true });
  for (const [name, { sha256 }] of Object.entries(manifest.files)) {
    if (!/^[a-z_]+\.(json|csv)$/.test(name))
      throw new Error(`nom de fichier refusé : ${name}`);
    const bytes = await read(`exports/${name}`);
    if (createHash("sha256").update(bytes).digest("hex") !== sha256)
      throw new Error(`${name} : empreinte différente du manifeste`);
    writeFileSync(join(directory, name), bytes);
  }
  console.log(`Site en ligne : relevé du ${manifest.data_as_of} copié.`);
} catch (error) {
  if (error.status === 404 && error.message.startsWith("manifest.json"))
    console.log("Aucun site en ligne : première publication.");
  else {
    console.error(
      `Publication arrêtée, site en ligne illisible. ${error.message}`,
    );
    process.exit(1);
  }
}
