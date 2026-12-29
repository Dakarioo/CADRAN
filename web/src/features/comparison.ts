import { useSyncExternalStore } from "react";
import { material, movement } from "../data/labels";
import type { Watch } from "../types/site";
import { number } from "../utils/format";
import { readingsOf, type Reading } from "./catalogue";

export const MAX_COMPARED = 4;
export const MIN_COMPARED = 2;

export function parseSelection(text: string | null): string[] {
  const ids = (text ?? "").split(",").filter((id) => /^[a-z0-9-]+$/.test(id));
  return [...new Set(ids)].slice(0, MAX_COMPARED);
}

// Kept in the tab only, and never sent: the address of the comparison page is what can be shared.
const KEY = "cadran.comparaison";
const EMPTY: string[] = [];
let selection: string[] | undefined;
const listeners = new Set<() => void>();

function read(): string[] {
  if (selection) return selection;
  try {
    selection = parseSelection(sessionStorage.getItem(KEY));
  } catch {
    selection = EMPTY;
  }
  return selection;
}
export function select(ids: readonly string[]) {
  selection = parseSelection(ids.join(","));
  try {
    sessionStorage.setItem(KEY, selection.join(","));
  } catch {
    // Storage refused by the browser: the selection lives as long as the page.
  }
  for (const listener of listeners) listener();
}
export function toggle(id: string) {
  const ids = read();
  if (ids.includes(id)) select(ids.filter((i) => i !== id));
  else if (ids.length < MAX_COMPARED) select([...ids, id]);
}
const subscribe = (listener: () => void) => {
  listeners.add(listener);
  return () => listeners.delete(listener);
};
export const useSelection = () =>
  useSyncExternalStore(subscribe, read, () => EMPTY);

export const comparisonPath = (ids: readonly string[]) =>
  ids.length ? `/comparer?refs=${ids.join(",")}` : "/comparer";

export interface Row {
  label: string;
  values: (string | null)[];
  /** True when two known values differ. An unknown value is never counted as a difference. */
  differs: boolean;
}

export function rows(watches: readonly Watch[]): Row[] {
  const fields: [string, (w: Watch) => string | null][] = [
    ["Collection", (w) => w.collection],
    ["Mouvement", (w) => w.movement_type && movement(w.movement_type)],
    [
      "Diamètre",
      (w) =>
        w.case_diameter_mm === null
          ? null
          : `${number(w.case_diameter_mm)}\u00a0mm`,
    ],
    [
      "Matériau du boîtier",
      (w) => w.case_material && material(w.case_material),
    ],
    [
      "Étanchéité",
      (w) =>
        w.water_resistance_m === null
          ? null
          : `${number(w.water_resistance_m)}\u00a0m`,
    ],
    [
      "Lancement",
      (w) => (w.release_year === null ? null : String(w.release_year)),
    ],
  ];
  return fields.map(([label, read_]) => {
    const values = watches.map(read_);
    return {
      label,
      values,
      differs: new Set(values.filter((v) => v !== null)).size > 1,
    };
  });
}

export interface PriceRow {
  price_type: string;
  source_id: string;
  prices: (Reading | null)[];
  /** Gap between the lowest and the highest price, when at least two prices share nature and source. */
  gap: {
    low: Reading;
    high: Reading;
    lowWatch: Watch;
    highWatch: Watch;
    eur: number;
    ratio: number;
  } | null;
}

/** One row per nature of price and source. Prices from two rows are never subtracted. */
export function priceRows(watches: readonly Watch[]): PriceRow[] {
  const found = new Map<string, PriceRow>();
  const readings = watches.map(readingsOf);
  for (const { price_type, source_id } of readings.flat()) {
    const key = `${price_type} ${source_id}`;
    if (found.has(key)) continue;
    const prices = readings.map(
      (own) =>
        own.find(
          (p) => p.price_type === price_type && p.source_id === source_id,
        ) ?? null,
    );
    const known = prices
      .flatMap((price, i) => (price ? [{ price, watch: watches[i]! }] : []))
      .toSorted((a, b) => a.price.price_eur - b.price.price_eur);
    const [low, high] = [known[0]!, known.at(-1)!];
    found.set(key, {
      price_type,
      source_id,
      prices,
      gap:
        known.length < 2
          ? null
          : {
              low: low.price,
              high: high.price,
              lowWatch: low.watch,
              highWatch: high.watch,
              eur: high.price.price_eur - low.price.price_eur,
              ratio: high.price.price_eur / low.price.price_eur - 1,
            },
    });
  }
  return [...found.values()].toSorted((a, b) =>
    a.price_type.localeCompare(b.price_type),
  );
}
