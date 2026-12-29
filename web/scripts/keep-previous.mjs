// Adds the files of the publication now online to the one just built. For ten minutes, the host may still serve
// a page of the previous publication: that page must find its own code and its own data.
//
//   node scripts/keep-previous.mjs <directory written by fetch-live.mjs>
//
// One publication is kept, never more. It is dropped when a contract no longer allows what it shows.
import {
  cpSync,
  existsSync,
  readdirSync,
  readFileSync,
  writeFileSync,
} from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { parseArgs } from "node:util";
import { loadExports } from "./lib/exports.mjs";

const { values, positionals } = parseArgs({
  options: { dist: { type: "string" } },
  allowPositionals: true,
});
const dist = values.dist ?? fileURLToPath(new URL("../dist", import.meta.url));
const source = join(positionals[0], "publication");
if (!existsSync(join(source, "id"))) {
  console.log("Aucune publication précédente à garder.");
  process.exit();
}
const id = readFileSync(join(source, "id"), "utf8");
try {
  loadExports(join(source, "data/releases", id, "exports"));
} catch (error) {
  console.log(`Publication précédente retirée. ${error.message}`);
  process.exit();
}
const path = join(dist, "releases.json");
const releases = JSON.parse(readFileSync(path, "utf8"));
if (id !== releases.current) {
  for (const folder of readdirSync(source).filter((name) => name !== "id"))
    // Assets are named after their content: a file already there is the same one.
    cpSync(join(source, folder), join(dist, folder), {
      recursive: true,
      force: false,
    });
  writeFileSync(path, JSON.stringify({ ...releases, previous: id }));
}
console.log(`Publication ${id} gardée pour les pages encore en cache.`);
