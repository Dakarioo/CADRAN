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
const check = (label, ok) => {
  console.log(`${ok ? "conforme" : "ÉCHEC"} : ${label}`);
  if (!ok) failures.push(label);
};

// The new version may take a moment to reach every server of the host.
const limit = Date.now() + Number(values.wait) * 1000;
let manifest;
for (;;) {
  const response = await get(`data/manifest.json?v=${Date.now()}`).catch(
    () => undefined,
  );
  manifest = response?.ok ? await response.json() : undefined;
  if (
    manifest &&
    (!values.published || manifest.published_at === values.published)
  )
    break;
  if (Date.now() > limit) break;
  await new Promise((resolve) => setTimeout(resolve, 5000));
}
check("manifeste en ligne", Boolean(manifest));
if (!manifest) process.exit(1);
if (values.published)
  check(
    `publication du ${values.published}`,
    manifest.published_at === values.published,
  );

const home = await get("");
const html = await home.text();
check("accueil : 200 en HTTPS", home.ok && home.url.startsWith("https://"));
check(
  "accueil : page de cette publication",
  html.includes(`data-release="${manifest.published_at}"`),
);
const assets = [...html.matchAll(/(?:src|href)="([^"]+\/assets\/[^"]+)"/g)];
for (const [, path] of assets) {
  const response = await fetch(new URL(path, absolute("")));
  check(path.split("/").at(-1), response.ok);
}
const { watches } = await (await get("data/catalogue.json")).json();
for (const path of [
  "explorer",
  "marche",
  "comparer",
  "methodologie",
  "mentions-legales",
  `montres/${watches[0].watch_id}`,
  `montres/${watches.at(-1).watch_id}`,
  "sitemap.xml",
  "og.png",
  "favicon.svg",
  "LICENCES.txt",
])
  check(`/${path}`, (await get(path)).status === 200);
check("adresse inconnue : 404", (await get("adresse-inconnue")).status === 404);
for (const [name, { sha256 }] of Object.entries(manifest.files)) {
  const response = await get(
    `data/exports/${name}?v=${encodeURIComponent(manifest.published_at)}`,
  );
  const bytes = Buffer.from(await response.arrayBuffer());
  check(
    `${name} : identique au fichier calculé`,
    createHash("sha256").update(bytes).digest("hex") === sha256,
  );
}
console.log(
  `Relevé du ${manifest.data_as_of}, calcul du ${manifest.generated_at}, origine ${manifest.origin.kind}.`,
);
if (failures.length) {
  console.error(`${failures.length} contrôle(s) en échec.`);
  process.exit(1);
}
