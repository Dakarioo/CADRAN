// Copies what is now online: the exports, so that a change of the code never publishes older data than the site
// shows, and the files of this publication, which the next one keeps for the pages still in a cache.
//
//   node scripts/fetch-live.mjs <directory>
//
// No site yet (404) is normal the first time. Any other failure on the exports stops the publication: without
// this copy, the site could go back in time. The rest is a comfort, and its absence stops nothing.
import { createHash } from "node:crypto";
import { mkdirSync, rmSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { absolute } from "./lib/site.mjs";

const [directory] = process.argv.slice(2);
const read = async (path) => {
  const response = await fetch(absolute(path), {
    signal: AbortSignal.timeout(30_000),
  });
  if (!response.ok)
    throw Object.assign(new Error(`${path} : ${response.status}`), {
      status: response.status,
    });
  return Buffer.from(await response.arrayBuffer());
};
const write = (path, bytes) => {
  mkdirSync(dirname(join(directory, path)), { recursive: true });
  writeFileSync(join(directory, path), bytes);
};

let manifest;
try {
  manifest = JSON.parse(await read(`data/manifest.json?v=${Date.now()}`));
  for (const [name, { sha256 }] of Object.entries(manifest.files)) {
    if (!/^[a-z_]+\.(json|csv)$/.test(name))
      throw new Error(`nom de fichier refusé : ${name}`);
    // The folder of the publication holds files of one calculation only, even while a cache is being renewed.
    const bytes = await read(
      manifest.release
        ? `data/releases/${manifest.release}/exports/${name}`
        : `data/exports/${name}?v=${Date.now()}`,
    );
    if (createHash("sha256").update(bytes).digest("hex") !== sha256)
      throw new Error(`${name} : empreinte différente du manifeste`);
    write(name, bytes);
  }
  console.log(`Site en ligne : relevé du ${manifest.data_as_of} copié.`);
} catch (error) {
  if (error.status === 404 && error.message.startsWith("data/manifest.json")) {
    console.log("Aucun site en ligne : première publication.");
    process.exit();
  }
  console.error(
    `Publication arrêtée, site en ligne illisible. ${error.message}`,
  );
  process.exit(1);
}

const ALLOWED = /^(assets|data\/releases\/[0-9TZ]+)\/[\w./-]+$/;
try {
  const { current, files } = JSON.parse(
    await read(`releases.json?v=${Date.now()}`),
  );
  if (current !== manifest.release)
    throw new Error("liste d’une autre publication");
  const queue = files.filter((path) => {
    if (ALLOWED.test(path) && !path.includes("..")) return true;
    throw new Error(`chemin refusé : ${path}`);
  });
  const total = queue.length;
  await Promise.all(
    Array.from({ length: 12 }, async () => {
      for (let path = queue.pop(); path; path = queue.pop())
        write(`publication/${path}`, await read(path));
    }),
  );
  write("publication/id", current);
  console.log(`${total} fichiers de la publication en ligne copiés.`);
} catch (error) {
  rmSync(join(directory, "publication"), { recursive: true, force: true });
  console.log(`Publication en ligne non reprise. ${error.message}`);
}
