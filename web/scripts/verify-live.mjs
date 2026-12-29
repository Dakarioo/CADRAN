// Checks the published site from outside. The publication succeeds only if this script does.
//
//   node scripts/verify-live.mjs [--published moment] [--wait seconds]
import { createHash } from "node:crypto";
import { parseArgs } from "node:util";
import { absolute } from "./lib/site.mjs";

const { values } = parseArgs({
  options: {
    published: { type: "string" },
    wait: { type: "string", default: "0" },
  },
});
const get = (path) =>
  fetch(absolute(path), { signal: AbortSignal.timeout(20_000) });
const failures = [];
// The host keeps a file for ten minutes and ignores the version in the address: each check is repeated until it
// succeeds or the time is over.
const limit = Date.now() + Number(values.wait) * 1000;
async function check(label, test) {
  for (let attempt = 1; ; attempt++) {
    const ok = await test().catch(() => false);
    if (ok || Date.now() > limit) {
      const again = ok && attempt > 1 ? ` (${attempt} essais)` : "";
      console.log(`${ok ? "conforme" : "ÉCHEC"} : ${label}${again}`);
      if (!ok) failures.push(label);
      return ok;
    }
    await new Promise((resolve) => setTimeout(resolve, 10_000));
  }
}

let manifest;
const found = await check(
  values.published ? `publication du ${values.published}` : "manifeste",
  async () => {
    const response = await get("data/manifest.json");
    manifest = response.ok ? await response.json() : undefined;
    return (
      manifest !== undefined &&
      (!values.published || manifest.published_at === values.published)
    );
  },
);
if (!found) process.exit(1);

let html;
await check("accueil : 200 en HTTPS, page de cette publication", async () => {
  const home = await get("");
  html = await home.text();
  return (
    home.ok &&
    home.url.startsWith("https://") &&
    html.includes(`data-release="${manifest.published_at}"`)
  );
});
for (const [, path] of html.matchAll(/(?:src|href)="([^"]+\/assets\/[^"]+)"/g))
  await check(
    path.split("/").at(-1),
    async () => (await fetch(new URL(path, absolute("")))).ok,
  );
let watches = [];
await check("catalogue : même calcul que le manifeste", async () => {
  const catalogue = await (await get("data/catalogue.json")).json();
  watches = catalogue.watches;
  return catalogue.generated_at === manifest.generated_at;
});
for (const path of [
  "explorer",
  "marche",
  "comparer",
  "methodologie",
  "mentions-legales",
  ...[watches.at(0), watches.at(-1)].map((w) => `montres/${w?.watch_id}`),
  "sitemap.xml",
  "og.png",
  "favicon.svg",
  "LICENCES.txt",
])
  await check(`/${path}`, async () => (await get(path)).status === 200);
await check(
  "adresse inconnue : 404",
  async () => (await get("adresse-inconnue")).status === 404,
);
for (const [name, { sha256 }] of Object.entries(manifest.files))
  await check(`${name} : identique au fichier calculé`, async () => {
    const response = await get(`data/exports/${name}`);
    const bytes = Buffer.from(await response.arrayBuffer());
    return createHash("sha256").update(bytes).digest("hex") === sha256;
  });
await check("dossier de la publication, et de la précédente", async () => {
  const releases = await (await get("releases.json")).json();
  const answers = await Promise.all(
    [releases.current, releases.previous]
      .filter(Boolean)
      .map((id) => get(`data/releases/${id}/manifest.json`)),
  );
  return releases.current === manifest.release && answers.every(({ ok }) => ok);
});
console.log(
  `Relevé du ${manifest.data_as_of}, calcul du ${manifest.generated_at}, origine ${manifest.origin.kind}.`,
);
if (failures.length) {
  console.error(`${failures.length} contrôle(s) en échec.`);
  process.exit(1);
}
