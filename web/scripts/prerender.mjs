// Writes one HTML file per address, with the content and the description of that page.
// GitHub Pages serves /explorer from explorer.html: a direct link works, and answers 200.
import {
  cpSync,
  existsSync,
  mkdirSync,
  readdirSync,
  readFileSync,
  renameSync,
  rmSync,
  writeFileSync,
} from "node:fs";
import { dirname, join, relative, sep } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { absolute, base } from "./lib/site.mjs";

const root = fileURLToPath(new URL("../", import.meta.url));
const dist = join(root, "dist");
const readJson = (path) => JSON.parse(readFileSync(path, "utf8"));
const escape = (text) =>
  text
    .replaceAll("&", "&amp;")
    .replaceAll('"', "&quot;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;");

const { render, metaOf, matchPage, seed, PATHS } = await import(
  pathToFileURL(join(root, ".ssr/server.js")).href
);

const data = join(dist, "data");
const catalogue = readJson(join(data, "catalogue.json"));
const manifest = readJson(join(data, "manifest.json"));
seed("manifest", manifest);
seed("catalogue", catalogue);
for (const file of readdirSync(join(data, "exports")).filter((f) =>
  f.endsWith(".json"),
))
  seed(`exports/${file.slice(0, -5)}`, readJson(join(data, "exports", file)));
for (const { watch_id } of catalogue.watches)
  seed(`montres/${watch_id}`, readJson(join(data, `montres/${watch_id}.json`)));

// The bundler names the files: its manifest says which one belongs to which page.
const bundle = readJson(join(dist, ".vite/manifest.json"));
rmSync(join(dist, ".vite"), { recursive: true });
const PAGE_FILES = {
  home: "Home",
  explore: "Explore",
  watch: "WatchPage",
  market: "Market",
  compare: "Compare",
  method: "Methodology",
  legal: "Legal",
  missing: "Missing",
};
const scriptsOf = (key, seen = new Set()) => {
  if (seen.has(key)) return seen;
  seen.add(key);
  for (const dependency of bundle[key].imports ?? [])
    scriptsOf(dependency, seen);
  return seen;
};
const entry = scriptsOf("index.html");
const fonts = readdirSync(join(dist, "assets")).filter((f) =>
  /^(source-serif|ibm-plex-sans).*\.woff2$/.test(f),
);

const template = readFileSync(join(dist, "index.html"), "utf8").replace(
  '<html lang="fr">',
  `<html lang="fr" data-release="${escape(manifest.published_at)}" data-files="${escape(manifest.release)}">`,
);
// No server header can be set on GitHub Pages: the policy travels with the page.
const POLICY = [
  "default-src 'none'",
  "script-src 'self'",
  "style-src 'self'",
  "style-src-attr 'unsafe-inline'",
  "img-src 'self'",
  "font-src 'self'",
  "connect-src 'self'",
  "base-uri 'none'",
  "form-action 'none'",
].join("; ");

async function write(pathname, file) {
  const page = matchPage(pathname);
  const watch =
    page.name === "watch"
      ? catalogue.watches.find((w) => w.watch_id === page.id)
      : undefined;
  const { title, description, index } = metaOf(page.name, watch);
  const url = absolute(pathname);
  const chunks = [
    ...scriptsOf(`src/pages/${PAGE_FILES[page.name]}.tsx`),
  ].filter((key) => !entry.has(key));
  const head = [
    `<meta http-equiv="Content-Security-Policy" content="${POLICY}" />`,
    `<title>${escape(title)}</title>`,
    `<meta name="description" content="${escape(description)}" />`,
    `<meta name="author" content="Antonin CAVORY--DUPUIS" />`,
    `<meta name="robots" content="${index ? "index, follow" : "noindex"}" />`,
    `<meta name="referrer" content="strict-origin-when-cross-origin" />`,
    ...(index ? [`<link rel="canonical" href="${url}" />`] : []),
    `<meta property="og:type" content="website" />`,
    `<meta property="og:site_name" content="CADRAN" />`,
    `<meta property="og:locale" content="fr_FR" />`,
    `<meta property="og:title" content="${escape(title)}" />`,
    `<meta property="og:description" content="${escape(description)}" />`,
    `<meta property="og:url" content="${url}" />`,
    `<meta property="og:image" content="${absolute("og.png")}" />`,
    `<meta property="og:image:width" content="1200" />`,
    `<meta property="og:image:height" content="630" />`,
    `<meta property="og:image:alt" content="CADRAN, observatoire des prix et des références horlogères" />`,
    `<meta name="twitter:card" content="summary_large_image" />`,
    ...fonts.map(
      (f) =>
        `<link rel="preload" href="${base}assets/${f}" as="font" type="font/woff2" crossorigin />`,
    ),
    ...chunks.map(
      (key) => `<link rel="modulepreload" href="${base}${bundle[key].file}" />`,
    ),
  ].join("\n    ");
  const html = template
    .replace(/<!--head-->[^]*<!--\/head-->/, () => head)
    .replace('<div id="root"><!--app--></div>', "<!--root-->")
    .replace(
      "<!--root-->",
      `<div id="root" data-page="${escape(pathname)}"><!--app--></div>`,
    );
  const content = await render(pathname);
  if (/undefined|NaN|\[object/.test(content.replace(/<[^>]*>/g, " ")))
    throw new Error(`${pathname} : valeur non formatée dans la page`);
  if (
    /role="alert"|class="[^"]*pending/.test(content) ||
    !content.includes("<h1")
  )
    throw new Error(`${pathname} : page incomplète`);
  mkdirSync(dirname(join(dist, file)), { recursive: true });
  writeFileSync(
    join(dist, file),
    html.replace("<!--app-->", () => content),
  );
}

const pages = Object.entries(PATHS)
  .filter(([name]) => name !== "watch")
  .map(([, path]) => path);
const watches = catalogue.watches.map((w) => `/montres/${w.watch_id}`);
for (const pathname of [...pages, ...watches])
  await write(
    pathname,
    pathname === "/" ? "index.html" : `${pathname.slice(1)}.html`,
  );
// Served by GitHub Pages, with the status 404, for every unknown address.
await write("/404", "404.html");

writeFileSync(
  join(dist, "sitemap.xml"),
  `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
${[...pages, ...watches]
  .map(
    (path) =>
      `  <url><loc>${absolute(path)}</loc><lastmod>${manifest.data_as_of}</lastmod></url>`,
  )
  .join("\n")}
</urlset>
`,
);
writeFileSync(
  join(dist, "robots.txt"),
  `User-agent: *\nAllow: /\nSitemap: ${absolute("sitemap.xml")}\n`,
);

// The pages read the folder of their own publication. The addresses without a folder stay the public ones.
const ownFolder = `data/releases/${manifest.release}`;
rmSync(join(data, "releases"), { recursive: true, force: true });
cpSync(data, join(dist, ".release"), { recursive: true });
mkdirSync(join(data, "releases"));
renameSync(join(dist, ".release"), join(dist, ownFolder));
// What the next publication must keep a little longer, for the pages of this one still in a cache.
const listed = ["assets", ownFolder].flatMap((path) =>
  readdirSync(join(dist, path), { recursive: true, withFileTypes: true })
    .filter((item) => item.isFile())
    .map((item) =>
      relative(dist, join(item.parentPath, item.name)).split(sep).join("/"),
    ),
);
writeFileSync(
  join(dist, "releases.json"),
  JSON.stringify({ current: manifest.release, previous: null, files: listed }),
);

// The notices of every library and font sent to the browser.
const packages = Object.keys(
  readJson(join(root, "package.json")).dependencies,
).concat("scheduler");
writeFileSync(
  join(dist, "LICENCES.txt"),
  packages
    .toSorted()
    .map((name) => {
      const folder = join(root, "node_modules", name);
      const file = ["LICENSE", "LICENSE.md", "LICENSE.txt"].find((f) =>
        existsSync(join(folder, f)),
      );
      if (!file) throw new Error(`${name} : licence introuvable`);
      return `${name}\n\n${readFileSync(join(folder, file), "utf8").trim()}`;
    })
    .join(`\n\n${"-".repeat(72)}\n\n`) + "\n",
);
console.log(
  `${pages.length + watches.length} pages, 404.html, sitemap.xml et LICENCES.txt écrits.`,
);
