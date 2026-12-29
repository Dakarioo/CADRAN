// @vitest-environment node
// What the publication refuses. Nothing here is mocked except the day and the contract.
import {
  cpSync,
  mkdtempSync,
  readFileSync,
  rmSync,
  writeFileSync,
} from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { execFileSync } from "node:child_process";
import { afterAll, describe, expect, it } from "vitest";
import {
  checkContract,
  checkEnvelope,
  EXPORT_NAMES,
  loadExports,
  readContract,
  REPOSITORY,
  SCHEMA_DIRECTORY,
} from "../../scripts/lib/exports.mjs";
import { joinCatalogue } from "../../scripts/lib/site-data.mjs";

const SNAPSHOT = join(REPOSITORY, "reports/phase_05/exports");
/** Real files written before the medians of pre-owned watches: what the site had online until Phase 05. */
const OLDER_VERSION = join(REPOSITORY, "reports/phase_03/exports");
const readJson = (path) => JSON.parse(readFileSync(path, "utf8"));
const now = new Date("2026-12-28T20:00:00Z");
const source = { source_id: "s", license: "CC BY 4.0" };
const granted = {
  permission_status: "granted",
  public_aggregation_allowed: "granted",
  public_display_allowed: "granted",
  expires_at: null,
  license: "CC BY 4.0",
};
const copies = [];
afterAll(() => {
  for (const directory of copies) rmSync(directory, { recursive: true });
});
function copy() {
  const directory = mkdtempSync(join(tmpdir(), "cadran-"));
  copies.push(directory);
  cpSync(SNAPSHOT, directory, { recursive: true });
  return directory;
}
/** Copy of the snapshot with one file changed. */
function altered(name, change) {
  const directory = copy();
  const path = join(directory, `${name}.json`);
  const value = readJson(path);
  change(value);
  writeFileSync(path, JSON.stringify(value));
  return directory;
}
const anyContract = (id) => ({
  ...granted,
  license: EXPORT_NAMES.flatMap(
    (n) => readJson(join(SNAPSHOT, `${n}.json`)).sources,
  ).find((s) => s.source_id === id).license,
});

describe("fichiers", () => {
  it.each(EXPORT_NAMES)("%s : réel accepté, exemple refusé", (name) => {
    expect(() =>
      checkEnvelope(name, readJson(join(SNAPSHOT, `${name}.json`))),
    ).not.toThrow();
    expect(() =>
      checkEnvelope(
        name,
        readJson(join(SCHEMA_DIRECTORY, `${name}.example.json`)),
      ),
    ).toThrow(/données réelles/);
  });
  it("refuse une version majeure inconnue", () => {
    const market = readJson(join(SNAPSHOT, "market_overview.json"));
    expect(() =>
      checkEnvelope("market_overview", { ...market, schema_version: "3.0" }),
    ).toThrow(/version 3.0/);
  });
  it("lit encore la version précédente, sans inventer le fichier qu’elle n’a pas", () => {
    const documents = loadExports(OLDER_VERSION, now, anyContract);
    expect(documents.market_overview.schema_version).toBe("2.0");
    expect(documents.second_hand_market).toBeUndefined();
    const incomplete = copy();
    rmSync(join(incomplete, "second_hand_market.json"));
    expect(() => loadExports(incomplete, now, anyContract)).toThrow(/ENOENT/);
  });
  it("exige le droit d’affichage de la source des médianes", () => {
    const refused = (id) =>
      id === "timepiecehunter"
        ? { ...anyContract(id), public_display_allowed: "denied" }
        : anyContract(id);
    expect(() => loadExports(SNAPSHOT, now, refused)).toThrow(
      /timepiecehunter : public_display_allowed = denied/,
    );
  });
  it("refuse un champ manquant et dit lequel", () => {
    const market = readJson(join(SNAPSHOT, "market_overview.json"));
    delete market.data.totals;
    expect(() => checkEnvelope("market_overview", market)).toThrow(/totals/);
  });
  it("refuse des fichiers issus de deux calculs", () =>
    expect(() =>
      loadExports(
        altered("brands_summary", (v) => {
          v.generated_at = "2026-12-27T06:00:00Z";
        }),
        now,
        anyContract,
      ),
    ).toThrow(/plusieurs calculs/));
  it("refuse une adresse qui n’est pas une page web", () =>
    expect(() =>
      loadExports(
        altered("reference_prices", (v) => {
          v.data.find((r) => r.prices.length).prices[0].url =
            "javascript:alert(1)";
        }),
        now,
        anyContract,
      ),
    ).toThrow(/adresse refusée/));
  it("ne publie aucune valeur privée du moteur", () => {
    const text = EXPORT_NAMES.map((n) =>
      readFileSync(join(SNAPSHOT, `${n}.json`), "utf8"),
    ).join();
    // « sellers » counts the sellers of a country, and names none of them.
    expect(text).not.toMatch(
      /payload|raw_|seller(?!s")|api_key|password|postgres|[A-Z]:\\\\|\/home\//i,
    );
  });
});

describe("contrats", () => {
  const uses = ["public_display_allowed"];
  it("accepte un droit accordé", () =>
    expect(() => checkContract(source, uses, now, granted)).not.toThrow());
  it.each([
    [{ permission_status: "unknown" }, /permission_status/],
    [{ public_aggregation_allowed: "denied" }, /public_aggregation/],
    [{ public_display_allowed: "requires_confirmation" }, /public_display/],
    [{ expires_at: "2026-12-27" }, /expiré/],
    [{ license: "Autre" }, /licence/],
  ])("refuse %o", (change, reason) =>
    expect(() =>
      checkContract(source, uses, now, { ...granted, ...change }),
    ).toThrow(reason),
  );
  it("reste valable le jour de l’échéance", () =>
    expect(() =>
      checkContract(source, uses, now, {
        ...granted,
        expires_at: "2026-12-28",
      }),
    ).not.toThrow());
  it("n’exige pas le droit d’affichage pour une source seulement agrégée", () =>
    expect(() =>
      checkContract(source, [], now, {
        ...granted,
        public_display_allowed: "denied",
      }),
    ).not.toThrow());
  it("lit les contrats du dépôt, et rien d’autre", () => {
    expect(readContract("ecb").permission_status).toBe("granted");
    expect(() => readContract("../../README")).toThrow(/refusé/);
    expect(() => readContract("inconnue")).toThrow(/aucun contrat/);
  });
});

describe("catalogue", () => {
  const reference = {
    watch_id: "a-1",
    brand: "A",
    collection: "C",
    model: "M",
    reference: "1",
    prices: [],
  };
  const entry = {
    watch_id: "a-1",
    brand: "A",
    reference_number: "1",
    case_diameter_mm: 40,
  };
  it("garde la médiane d’occasion à côté des prix, jamais parmi eux", () => {
    const median = {
      watch_id: "a-1",
      source_id: "s",
      snapshot_on: "2026-12-13",
      currency: "USD",
      amount: 100,
      amount_eur: 92,
      listings_located: 21,
      areas: [{}, {}, {}],
    };
    const [watch] = joinCatalogue(
      [reference],
      [entry],
      new Map([["a-1", median]]),
    );
    expect(watch.prices).toEqual([]);
    expect(watch.second_hand).toMatchObject({ listings: 21, countries: 3 });
    expect(joinCatalogue([reference], [entry])[0].second_hand).toBeNull();
  });
  it("complète par les faits du fabricant et laisse vide l’inconnu", () => {
    const [watch] = joinCatalogue([reference], [entry]);
    expect(watch.case_diameter_mm).toBe(40);
    expect(watch.movement_type).toBeNull();
  });
  it("retire une référence sortie du catalogue vérifié", () => {
    const warnings = [];
    expect(
      joinCatalogue([reference], [], new Map(), (w) => warnings.push(w)),
    ).toEqual([]);
    expect(warnings).toHaveLength(1);
  });
  it("s’arrête si l’identité ne correspond plus", () =>
    expect(() =>
      joinCatalogue([reference], [{ ...entry, reference_number: "2" }]),
    ).toThrow(/identité/));
});

// These runs read the real contracts. If a source is withdrawn, the snapshot becomes unpublishable: that must
// not prevent the site from being published again without this source.
const isPublishable = () => {
  try {
    return Boolean(loadExports(SNAPSHOT));
  } catch {
    return false;
  }
};
describe.runIf(isPublishable())("choix du relevé", () => {
  const run = (...options) => {
    try {
      return {
        code: 0,
        text: execFileSync(
          process.execPath,
          ["scripts/prepare-data.mjs", "--dry-run", ...options],
          { encoding: "utf8", stdio: "pipe" },
        ),
      };
    } catch (error) {
      return { code: error.status, text: error.stdout + error.stderr };
    }
  };
  const older = () => {
    const directory = copy();
    for (const name of EXPORT_NAMES) {
      const path = join(directory, `${name}.json`);
      writeFileSync(
        path,
        JSON.stringify({
          ...readJson(path),
          generated_at: "2026-12-20T06:00:00Z",
        }),
      );
    }
    return directory;
  };

  it("garde le plus récent : les données ne reculent pas", () => {
    const { code, text } = run(
      `--from=daily_run=${older()}`,
      `--from=live_site=${SNAPSHOT}`,
    );
    expect(code).toBe(0);
    expect(text).toContain("Retenu : live_site");
  });
  // The snapshot comes from the database of a computer. Published for being newer, it would put dates online that
  // the automatic history does not have, and the next daily runs would be refused as shorter.
  it("ne prend l’instantané du dépôt qu’à défaut d’un autre relevé, même s’il est plus récent", () => {
    const { code, text } = run(
      `--from=live_site=${older()}`,
      `--from=repository=${SNAPSHOT}`,
    );
    expect(code).toBe(0);
    expect(text).toContain("Retenu : live_site");
  });
  it("refuse un relevé presque vide, même plus récent", () => {
    const empty = copy();
    for (const name of EXPORT_NAMES) {
      const path = join(empty, `${name}.json`);
      const value = readJson(path);
      value.generated_at = "2027-01-02T06:00:00Z";
      if (name === "market_overview") value.data.totals.priced_watches = 12;
      writeFileSync(path, JSON.stringify(value));
    }
    const options = [
      `--from=daily_run=${empty}`,
      `--from=live_site=${SNAPSHOT}`,
    ];
    expect(run(...options).text).toContain("Retenu : live_site");
    expect(run(...options, "--require=daily_run").code).toBe(1);
  });
  // 28 December 2026: Wikidata answered 429 while every price had been read.
  const failing = (id) =>
    altered("pipeline_status", (v) => {
      v.data.last_run_status = "failed";
      v.data.sources.find((s) => s.source_id === id).consecutive_failures = 2;
    });
  it.each(["wikidata", "timepiecehunter"])(
    "publie malgré une panne de %s, qui ne donne aucun prix du jour",
    (id) => {
      const set = `--from=daily_run=${failing(id)}`;
      const { code, text } = run(set, "--require=daily_run");
      expect(code).toBe(0);
      expect(text).toContain("Retenu : daily_run");
    },
  );
  it.each(["ecb", "mywatchprices", "galerie_des_montres"])(
    "ne publie rien si %s a échoué",
    (id) => {
      const set = `--from=daily_run=${failing(id)}`;
      const { code, text } = run(set, "--require=daily_run");
      expect(code).toBe(1);
      expect(text).toContain(`collecte en échec : ${id}`);
    },
  );
  it("arrête la publication si le relevé exigé est absent ou refusé", () => {
    const absent = run(
      `--from=daily_run=${join(tmpdir(), "absent")}`,
      `--from=repository=${SNAPSHOT}`,
      "--require=daily_run",
    );
    expect(absent.code).toBe(1);
    expect(absent.text).toMatch(/Publication arrêtée/);
    const synthetic = altered("market_overview", (v) => {
      v.data_origin = "synthetic";
    });
    expect(run(`--from=daily_run=${synthetic}`).code).toBe(1);
    expect(
      run(`--from=daily_run=${synthetic}`, `--from=repository=${SNAPSHOT}`)
        .text,
    ).toContain("Retenu : repository");
  });
});
