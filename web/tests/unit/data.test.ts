import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import {
  load,
  reset,
  resourceUrls,
  retry,
  sameRelease,
  statesOf,
  type ResourceKey,
} from "../../src/data/store";
import { DataError, validate } from "../../src/data/validate";
import { document as read, serveData } from "../data";

const NAMES = [
  "market_overview",
  "brands_summary",
  "reference_prices",
  "price_history",
  "price_comparison",
  "source_coverage",
  "data_freshness",
  "pipeline_status",
  "second_hand_market",
] as const;
const kindOf = (key: string, value: unknown) => {
  try {
    validate(key, value);
    return "accepté";
  } catch (error) {
    return (error as DataError).kind;
  }
};

describe("validation", () => {
  it.each(NAMES)(
    "%s : le relevé réel est accepté, l’exemple est refusé",
    (n) => {
      expect(kindOf(`exports/${n}`, read(`exports/${n}`))).toBe("accepté");
      const example = JSON.parse(
        readFileSync(`../schemas/exports/2.1/${n}.example.json`, "utf8"),
      );
      expect(kindOf(`exports/${n}`, example)).toBe("synthetic");
    },
  );
  it.each([
    "manifest",
    "catalogue",
    "montres/citizen-nj015081e",
    "montres/rolex-126610ln",
  ])("%s est accepté", (key) => expect(kindOf(key, read(key))).toBe("accepté"));
  it("refuse une autre version majeure, accepte une version mineure", () => {
    const market = read("exports/market_overview");
    const key = "exports/market_overview";
    expect(kindOf(key, { ...market, schema_version: "3.0" })).toBe(
      "incompatible",
    );
    expect(kindOf(key, { ...market, schema_version: "2.7" })).toBe("accepté");
    expect(
      kindOf("catalogue", { ...read<object>("catalogue"), site_schema: "2.0" }),
    ).toBe("incompatible");
  });
  it("refuse un fichier tronqué, déplacé ou mal formé", () => {
    const market = read("exports/market_overview");
    expect(kindOf("exports/market_overview", { ...market, data: {} })).toBe(
      "invalid",
    );
    expect(kindOf("exports/brands_summary", market)).toBe("invalid");
    expect(kindOf("catalogue", null)).toBe("invalid");
    expect(kindOf("catalogue", [])).toBe("incompatible");
    const catalogue = structuredClone(read("catalogue")) as {
      watches: { prices: unknown }[];
    };
    catalogue.watches[0]!.prices = [{ price_eur: "299" }];
    expect(kindOf("catalogue", catalogue)).toBe("invalid");
  });
});

describe("chargement", () => {
  const key: ResourceKey = "catalogue";
  it("lit chaque fichier une seule fois", async () => {
    const requests = serveData();
    await Promise.all([load(key), load(key)]);
    await load(key);
    expect(requests).toEqual(["catalogue"]);
    expect(statesOf([key])).toEqual(["ready"]);
  });
  it.each([
    ["offline" as const],
    [{ status: 503 }],
    [{ body: "<!doctype html>" }],
    [{ body: "{}" }],
  ])("garde l’erreur au lieu d’une valeur %#", async (answer) => {
    serveData({ catalogue: answer });
    await load(key);
    expect(statesOf([key])).toEqual(["error"]);
  });
  it("relit un fichier après une erreur", async () => {
    serveData({ catalogue: "offline" });
    await load(key);
    serveData();
    retry([key]);
    await load(key);
    expect(statesOf([key])).toEqual(["ready"]);
  });
  it("reconnaît une page et des fichiers de la même publication", async () => {
    serveData();
    const keys = ["manifest", "catalogue"] as const;
    const { published_at } = read<{ published_at: string }>("manifest");
    expect(sameRelease(keys, undefined)).toBe(false);
    await Promise.all(keys.map(load));
    expect(sameRelease(keys, published_at)).toBe(true);
    expect(sameRelease(keys, "2026-12-27T06:20:00Z")).toBe(false);
    reset();
    serveData({
      catalogue: {
        body: JSON.stringify({
          ...read("catalogue"),
          generated_at: "2026-12-27T06:16:00Z",
        }),
      },
    });
    await Promise.all(keys.map(load));
    expect(sameRelease(keys, published_at)).toBe(false);
  });
  it("lie l’adresse d’un fichier à la publication en cours", () => {
    const base = import.meta.env.BASE_URL;
    const { dataset } = globalThis.document.documentElement;
    expect(resourceUrls("manifest")).toEqual([`${base}data/manifest.json`]);
    dataset.release = "2026-12-28T20:10Z";
    dataset.files = "20261228T2010Z";
    expect(resourceUrls("manifest")).toEqual([
      `${base}data/releases/20261228T2010Z/manifest.json`,
      `${base}data/manifest.json?v=2026-12-28T20%3A10Z`,
    ]);
    delete dataset.release;
    delete dataset.files;
  });
  it("lit la dernière publication quand celle de la page a disparu", async () => {
    const { dataset } = globalThis.document.documentElement;
    dataset.files = "20261228T2010Z";
    const requests = serveData();
    await load(key);
    expect(requests).toEqual(["releases/20261228T2010Z/catalogue", key]);
    expect(statesOf([key])).toEqual(["ready"]);
    delete dataset.files;
  });
});
