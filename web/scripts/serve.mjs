// Serves dist/ the way GitHub Pages does: under the base path, .html left out, 404.html for the rest, gzip.
import { createServer } from "node:http";
import { existsSync, readFileSync, statSync } from "node:fs";
import { extname, join, normalize, sep } from "node:path";
import { fileURLToPath } from "node:url";
import { parseArgs } from "node:util";
import { gzipSync } from "node:zlib";
import { base } from "./lib/site.mjs";

const { values } = parseArgs({
  options: {
    port: { type: "string", default: "5514" },
    dir: { type: "string" },
  },
});
const root = values.dir ?? fileURLToPath(new URL("../dist", import.meta.url));
const TYPES = {
  ".html": "text/html; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".csv": "text/csv; charset=utf-8",
  ".svg": "image/svg+xml",
  ".png": "image/png",
  ".woff2": "font/woff2",
  ".xml": "application/xml",
  ".txt": "text/plain; charset=utf-8",
};
const isFile = (path) => existsSync(path) && statSync(path).isFile();
const cache = new Map();

createServer((request, response) => {
  const { pathname } = new URL(request.url, "http://localhost");
  if (`${pathname}/` === base) {
    response.writeHead(301, { location: base }).end();
    return;
  }
  let file;
  if (pathname.startsWith(base)) {
    const relative = normalize(
      decodeURIComponent(pathname.slice(base.length)) || "index.html",
    );
    const path = join(root, relative);
    if (path.startsWith(root + sep)) file = [path, `${path}.html`].find(isFile);
  }
  const status = file ? 200 : 404;
  file ??= join(root, "404.html");
  const type = TYPES[extname(file)] ?? "application/octet-stream";
  const headers = { "content-type": type, "cache-control": "max-age=600" };
  if (
    /text|json|xml|svg/.test(type) &&
    /gzip/.test(request.headers["accept-encoding"] ?? "")
  ) {
    const key = `${file} ${statSync(file).mtimeMs}`;
    if (!cache.has(key)) cache.set(key, gzipSync(readFileSync(file)));
    response
      .writeHead(status, { ...headers, "content-encoding": "gzip" })
      .end(cache.get(key));
  } else response.writeHead(status, headers).end(readFileSync(file));
}).listen(Number(values.port), "127.0.0.1", () =>
  console.log(`http://127.0.0.1:${values.port}${base}`),
);
