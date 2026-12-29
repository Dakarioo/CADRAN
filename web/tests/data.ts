import { existsSync, readFileSync } from "node:fs";
import { resolve } from "node:path";
import { vi } from "vitest";
import type { Catalogue, Price, SecondHand, Watch } from "../src/types/site";

const DIRECTORY = resolve("node_modules/.cache/cadran");

export function document<T = Record<string, unknown>>(key: string): T {
  return JSON.parse(readFileSync(`${DIRECTORY}/${key}.json`, "utf8")) as T;
}

type Answer = { status?: number; body?: string } | "offline";

/** Answers the requests of the site with the snapshot. `changes` replaces the answer for one file. */
export function serveData(changes: Record<string, Answer> = {}) {
  const requests: string[] = [];
  vi.stubGlobal("fetch", (url: string) => {
    const key = /\/data\/(.+)\.json/.exec(url)![1]!;
    requests.push(key);
    const change = changes[key];
    if (change === "offline") return Promise.reject(new TypeError("offline"));
    if (change)
      return Promise.resolve(
        new Response(change.body ?? "", { status: change.status ?? 200 }),
      );
    const path = `${DIRECTORY}/${key}.json`;
    return Promise.resolve(
      existsSync(path)
        ? new Response(readFileSync(path))
        : new Response("", { status: 404 }),
    );
  });
  return requests;
}

export const watches = () => document<unknown>("catalogue") as Catalogue;

let next = 0;
/** Invented watch, for rules only. It never leaves the tests. */
export function watch(change: Partial<Watch> = {}): Watch {
  next++;
  return {
    watch_id: `test-${next}`,
    brand: "Essai",
    collection: "Essai",
    model: `Modèle ${next}`,
    reference: `REF-${next}`,
    movement_type: null,
    case_material: null,
    case_diameter_mm: null,
    water_resistance_m: null,
    release_year: null,
    prices: [],
    second_hand: null,
    ...change,
  };
}
/** Invented median of pre-owned watches, for rules only. */
export const secondHand = (amount_eur: number | null): SecondHand => ({
  source_id: "source_m",
  snapshot_on: "2026-12-13",
  currency: "USD",
  amount: 1000,
  amount_eur,
  listings: 20,
  countries: 3,
});
export function price(
  price_type: string,
  price_eur: number,
  source_id = "source_a",
): Price {
  return {
    source_id,
    price_type,
    amount: price_eur,
    currency: "EUR",
    price_eur,
    price_dated_on: null,
    observed_on: "2026-12-28",
    url: null,
  };
}
