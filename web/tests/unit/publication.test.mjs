// @vitest-environment node
// From one publication to the next: the real scripts, a small site served on this computer.
import { spawn } from "node:child_process";
import {
  cpSync,
  existsSync,
  mkdirSync,
  mkdtempSync,
  readFileSync,
  rmSync,
  writeFileSync,
} from "node:fs";
import { createServer } from "node:http";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { createHash } from "node:crypto";
import { afterAll, beforeAll, describe, expect, it } from "vitest";
import {
  loadExports,
  lostHistory,
  REPOSITORY,
} from "../../scripts/lib/exports.mjs";

const SNAPSHOT = join(REPOSITORY, "reports/phase_05/exports");
const ID = "20261229T051500000Z";
const root = mkdtempSync(join(tmpdir(), "cadran-"));
const online = join(root, "online");
let server;
let address;
const requested = [];

function publish() {
  const exports = `data/releases/${ID}/exports`;
  mkdirSync(join(online, "assets"), { recursive: true });
  mkdirSync(join(online, "data"), { recursive: true });
  cpSync(SNAPSHOT, join(online, exports), { recursive: true });
  writeFileSync(join(online, "assets/Old-abc.js"), "old");
  writeFileSync(join(online, "assets/Same-123.js"), "same");
  const bytes = readFileSync(join(SNAPSHOT, "market_overview.json"));
  const sha256 = createHash("sha256").update(bytes).digest("hex");
  writeFileSync(
    join(online, "data/manifest.json"),
    JSON.stringify({
      release: ID,
      data_as_of: "2026-12-28",
      files: { "market_overview.json": { bytes: bytes.length, sha256 } },
    }),
  );
  list([
    "assets/Old-abc.js",
    "assets/Same-123.js",
    ...["market_overview", "data_freshness"].map((n) => `${exports}/${n}.json`),
  ]);
}
const list = (files) =>
  writeFileSync(
    join(online, "releases.json"),
    JSON.stringify({ current: ID, previous: null, files }),
  );

beforeAll(async () => {
  publish();
  server = createServer((request, response) => {
    const path = new URL(request.url, "http://localhost").pathname.slice(1);
    requested.push(path);
    const file = join(online, path);
    if (existsSync(file)) response.end(readFileSync(file));
    else response.writeHead(404).end();
  });
  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  address = `http://127.0.0.1:${server.address().port}/`;
});
afterAll(() => {
  server.close();
  rmSync(root, { recursive: true });
});

const run = (script, ...options) =>
  new Promise((resolve) => {
    const child = spawn(process.execPath, [`scripts/${script}`, ...options], {
      env: { ...process.env, CADRAN_SITE_URL: address },
    });
    let text = "";
    for (const stream of [child.stdout, child.stderr])
      stream.on("data", (part) => (text += part));
    child.on("close", (code) => resolve({ code, text }));
  });
const built = () => {
  const dist = mkdtempSync(join(root, "dist-"));
  mkdirSync(join(dist, "assets"));
  writeFileSync(join(dist, "assets/Same-123.js"), "same");
  writeFileSync(
    join(dist, "releases.json"),
    JSON.stringify({ current: "20261230T051500000Z", previous: null }),
  );
  return dist;
};

describe("publication en ligne", () => {
  it("copie les exports et les fichiers de la publication", async () => {
    const copy = join(root, "copy");
    const { code, text } = await run("fetch-live.mjs", copy);
    expect(text).toContain("4 fichiers de la publication");
    expect(code).toBe(0);
    expect(existsSync(join(copy, "market_overview.json"))).toBe(true);
    expect(readFileSync(join(copy, "publication/id"), "utf8")).toBe(ID);
    // The public address may still hold another publication in a cache: it is not read.
    expect(requested).not.toContain("data/exports/market_overview.json");
  });
  it("refuse un chemin qui sort du site, sans arrêter la publication", async () => {
    list(["assets/../../secret.js"]);
    const copy = join(root, "copy-2");
    const { code, text } = await run("fetch-live.mjs", copy);
    publish();
    expect(code).toBe(0);
    expect(text).toContain("chemin refusé");
    expect(existsSync(join(copy, "publication"))).toBe(false);
  });
  it("s’arrête si un export en ligne est altéré", async () => {
    const file = join(
      online,
      `data/releases/${ID}/exports/market_overview.json`,
    );
    writeFileSync(file, "{}");
    const { code, text } = await run("fetch-live.mjs", join(root, "copy-3"));
    publish();
    expect(code).toBe(1);
    expect(text).toContain("empreinte différente");
  });
});

describe("publication précédente", () => {
  const previous = (change = (v) => v) => {
    const source = mkdtempSync(join(root, "previous-"));
    const folder = join(source, "publication/data/releases", ID, "exports");
    cpSync(SNAPSHOT, folder, { recursive: true });
    mkdirSync(join(source, "publication/assets"));
    writeFileSync(join(source, "publication/assets/Old-abc.js"), "old");
    writeFileSync(join(source, "publication/id"), ID);
    for (const name of ["reference_prices", "source_coverage"]) {
      const path = join(folder, `${name}.json`);
      writeFileSync(
        path,
        JSON.stringify(change(JSON.parse(readFileSync(path, "utf8")))),
      );
    }
    return source;
  };
  // Real contracts again: once a source is withdrawn, the snapshot itself can no longer be kept.
  const isPublishable = () => {
    try {
      return Boolean(loadExports(SNAPSHOT));
    } catch {
      return false;
    }
  };
  it.runIf(isPublishable())(
    "reste servie, avec son code et ses données",
    async () => {
      const dist = built();
      const { code, text } = await run(
        "keep-previous.mjs",
        previous(),
        `--dist=${dist}`,
      );
      expect(text).toContain(`Publication ${ID} gardée`);
      expect(code).toBe(0);
      expect(existsSync(join(dist, "assets/Old-abc.js"))).toBe(true);
      expect(existsSync(join(dist, "data/releases", ID, "exports"))).toBe(true);
      const releases = JSON.parse(readFileSync(join(dist, "releases.json")));
      expect(releases.previous).toBe(ID);
    },
  );
  it("disparaît dès qu’un contrat ne permet plus de la montrer", async () => {
    // The licence written in the files no longer matches the contract of the repository.
    const withdrawn = previous((document) => {
      document.sources[0].license = "Licence retirée";
      return document;
    });
    const dist = built();
    const { code, text } = await run(
      "keep-previous.mjs",
      withdrawn,
      `--dist=${dist}`,
    );
    expect(code).toBe(0);
    expect(text).toContain("Publication précédente retirée");
    expect(existsSync(join(dist, "data/releases"))).toBe(false);
  });
});

describe("historique", () => {
  const documents = (counts) => ({
    data_freshness: {
      data: Object.entries(counts).map(([source_id, observations]) => ({
        source_id,
        observations,
      })),
    },
  });
  it("repère une source dont les observations ont fondu", () => {
    const published = documents({ a: 1000, b: 1000, c: 1000 });
    expect(lostHistory(published, documents({ a: 950, b: 100, d: 5 }))).toEqual(
      ["b (100 au lieu de 1000)", "c (0 au lieu de 1000)"],
    );
    expect(lostHistory(published, published)).toEqual([]);
  });
});
