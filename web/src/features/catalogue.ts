import { SECOND_HAND } from "../data/labels";
import type { Price, Watch } from "../types/site";
import { normalize, queryTokens } from "../utils/text";

export const PAGE_SIZE = 24;

export const PRICE_FILTERS = {
  retail_list: "Neuf, prix conseillé",
  retail_offer: "Neuf, prix affiché",
  both: "Neuf, les deux prix",
  occasion: "Occasion, prix demandé",
  none: "Sans prix",
} as const;
export const DIAMETERS = {
  "36": { label: "36 mm et moins", min: 0, max: 36 },
  "40": { label: "Plus de 36 à 40 mm", min: 36, max: 40 },
  "43": { label: "Plus de 40 à 43 mm", min: 40, max: 43 },
  "99": { label: "Plus de 43 mm", min: 43, max: Infinity },
} as const;
export const UNKNOWN = "inconnu";
export const SORTS = ["marque", "modele", "prix", "prix-desc"] as const;

export interface Filters {
  q: string;
  brand: string;
  price: "" | keyof typeof PRICE_FILTERS;
  movement: string;
  diameter: "" | keyof typeof DIAMETERS;
  sort: (typeof SORTS)[number];
  page: number;
}
export const NO_FILTER: Filters = {
  q: "",
  brand: "",
  price: "",
  movement: "",
  diameter: "",
  sort: "marque",
  page: 1,
};

const oneOf = <T extends string>(
  value: string | null,
  allowed: readonly T[],
  otherwise: T,
): T => (allowed.includes(value as T) ? (value as T) : otherwise);

/** The address holds the filters: a search can be reloaded, shared and found again with the back button. */
export function readFilters(params: URLSearchParams): Filters {
  const page = Number(params.get("page"));
  return {
    q: params.get("q") ?? "",
    brand: params.get("marque") ?? "",
    price: oneOf(
      params.get("prix"),
      ["", ...Object.keys(PRICE_FILTERS)] as Filters["price"][],
      "",
    ),
    movement: params.get("mouvement") ?? "",
    diameter: oneOf(
      params.get("diametre"),
      ["", ...Object.keys(DIAMETERS)] as Filters["diameter"][],
      "",
    ),
    sort: oneOf(params.get("tri"), SORTS, "marque"),
    page: Number.isInteger(page) && page > 0 ? page : 1,
  };
}

export function writeFilters(filters: Filters): URLSearchParams {
  const params = new URLSearchParams();
  if (filters.q) params.set("q", filters.q);
  if (filters.brand) params.set("marque", filters.brand);
  if (filters.price) params.set("prix", filters.price);
  if (filters.movement) params.set("mouvement", filters.movement);
  if (filters.diameter) params.set("diametre", filters.diameter);
  if (filters.sort !== "marque") params.set("tri", filters.sort);
  if (filters.page > 1) params.set("page", String(filters.page));
  return params;
}

/** What a line of the catalogue can show: the prices of the new watch, then the median of the pre-owned ones. */
export type Reading = Pick<
  Price,
  "source_id" | "price_type" | "price_eur" | "observed_on" | "url"
>;
export function readingsOf({ prices, second_hand }: Watch): Reading[] {
  if (second_hand === null || second_hand.amount_eur === null) return prices;
  const { source_id, amount_eur, snapshot_on } = second_hand;
  return [
    ...prices,
    {
      source_id,
      price_type: SECOND_HAND,
      // Converted by CADRAN: cents would suggest a precision that the median does not have.
      price_eur: Math.round(amount_eur),
      observed_on: snapshot_on,
      url: null,
    },
  ];
}
export const priceOf = (watch: Watch, type: string): Reading | undefined =>
  readingsOf(watch).find((p) => p.price_type === type);

/** Two natures of price are never ranked together: the sort follows the filter, or the list price. */
export const sortedPriceType = ({ price }: Pick<Filters, "price">) =>
  price === "occasion"
    ? SECOND_HAND
    : price === "retail_offer"
      ? price
      : "retail_list";

export function matches(watch: Watch, query: string): boolean {
  const fields = [
    watch.brand,
    watch.collection,
    watch.model,
    watch.reference,
  ].map(normalize);
  return queryTokens(query).every((token) =>
    fields.some((field) => field.includes(token)),
  );
}

const french = new Intl.Collator("fr", { numeric: true, sensitivity: "base" });
const byBrand = (a: Watch, b: Watch) =>
  french.compare(a.brand, b.brand) || byModel(a, b);
const byModel = (a: Watch, b: Watch) =>
  french.compare(a.model, b.model) || french.compare(a.reference, b.reference);

export function filterWatches(
  watches: readonly Watch[],
  filters: Filters,
): Watch[] {
  const { brand, price, movement, diameter, sort } = filters;
  const range = diameter && DIAMETERS[diameter];
  const kept = watches.filter(
    (w) =>
      matches(w, filters.q) &&
      (!brand || w.brand === brand) &&
      (!movement || (w.movement_type ?? UNKNOWN) === movement) &&
      (!range ||
        (w.case_diameter_mm !== null &&
          w.case_diameter_mm > range.min &&
          w.case_diameter_mm <= range.max)) &&
      (!price ||
        (price === "none"
          ? !readingsOf(w).length
          : price === "both"
            ? Boolean(priceOf(w, "retail_list") && priceOf(w, "retail_offer"))
            : Boolean(priceOf(w, sortedPriceType(filters))))),
  );
  if (sort === "marque") return kept.toSorted(byBrand);
  if (sort === "modele")
    return kept.toSorted((a, b) => byModel(a, b) || byBrand(a, b));
  const type = sortedPriceType(filters);
  const direction = sort === "prix" ? 1 : -1;
  return kept.toSorted((a, b) => {
    const [x, y] = [priceOf(a, type)?.price_eur, priceOf(b, type)?.price_eur];
    if (x === undefined || y === undefined)
      return Number(x === undefined) - Number(y === undefined) || byBrand(a, b);
    return (x - y) * direction || byBrand(a, b);
  });
}

/** Best answers first: exact reference, then start of a reference, then the rest in alphabetical order. */
export function suggest(watches: readonly Watch[], query: string, limit = 8) {
  const flat = normalize(query);
  if (!flat)
    return { total: 0, groups: [] as { brand: string; watches: Watch[] }[] };
  const rank = (w: Watch) => {
    const reference = normalize(w.reference);
    if (reference === flat) return 0;
    if (reference.startsWith(flat)) return 1;
    return normalize(w.model).startsWith(flat) ? 2 : 3;
  };
  const found = watches
    .filter((w) => matches(w, query))
    .toSorted((a, b) => rank(a) - rank(b) || byBrand(a, b));
  const groups: { brand: string; watches: Watch[] }[] = [];
  for (const watch of found.slice(0, limit)) {
    const known = groups.find((g) => g.brand === watch.brand);
    if (known) known.watches.push(watch);
    else groups.push({ brand: watch.brand, watches: [watch] });
  }
  return { total: found.length, groups };
}

export const brandsOf = (watches: readonly Watch[]) =>
  [...new Set(watches.map((w) => w.brand))].toSorted(french.compare);

/** Selection of Phase 04A, completed with priced watches if one of them leaves the catalogue. */
const FEATURED = [
  "citizen-nj015081e",
  "seiko-srpb41",
  "tissot-t1374101109100",
  "certina-c0322071105600",
];
export function featured(watches: readonly Watch[]): Watch[] {
  const chosen = FEATURED.flatMap(
    (id) => watches.find((w) => w.watch_id === id) ?? [],
  );
  const others = watches.filter((w) => w.prices.length && !chosen.includes(w));
  return [...chosen, ...others].slice(0, 4);
}
