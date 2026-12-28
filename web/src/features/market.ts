import type {
  BrandsSummary,
  MarketOverview,
  PublicStatistic,
} from "../types/exports";

/** A source and a nature of price: the only perimeter in which statistics are computed. */
export interface Scope {
  id: string;
  source_id: string;
  price_type: string;
  statistic: PublicStatistic;
}

const ORDER = [
  "retail_list",
  "retail_offer",
  "asking",
  "hammer",
  "hammer_with_fees",
  "auction_result",
  "sold",
];
const rank = (type: string) =>
  (ORDER.indexOf(type) + ORDER.length + 1) % (ORDER.length + 1);

export function scopes(market: MarketOverview): Scope[] {
  return market.data.statistics
    .map((statistic) => ({
      id: `${statistic.source_id}.${statistic.price_type}`,
      source_id: statistic.source_id,
      price_type: statistic.price_type,
      statistic,
    }))
    .toSorted((a, b) => rank(a.price_type) - rank(b.price_type));
}

export interface GroupRow extends PublicStatistic {
  name: string;
}
export type Grouping = "marque" | "categorie" | "pays";
export const GROUPINGS: Record<Grouping, string> = {
  marque: "Marque",
  categorie: "Catégorie",
  pays: "Lieu de vente",
};

/** Rows of a scope for each grouping the source allows. A grouping without data is not offered. */
export function groupings(
  scope: Scope,
  market: MarketOverview,
  brands: BrandsSummary,
): Partial<Record<Grouping, GroupRow[]>> {
  const inScope = (row: PublicStatistic) =>
    row.source_id === scope.source_id && row.price_type === scope.price_type;
  const bySize = (a: GroupRow, b: GroupRow) =>
    b.listings - a.listings || (a.name < b.name ? -1 : 1);
  const found: Record<Grouping, GroupRow[]> = {
    marque: brands.data.brands
      .filter(inScope)
      .map((r) => ({ ...r, name: r.brand })),
    categorie: market.data.categories
      .filter(inScope)
      .map((r) => ({ ...r, name: r.group })),
    pays: market.data.countries
      .filter(inScope)
      .map((r) => ({ ...r, name: r.group })),
  };
  return Object.fromEntries(
    Object.entries(found)
      .filter(([key, rows]) => key === "marque" || rows.length)
      .map(([key, rows]) => [key, rows.toSorted(bySize)]),
  );
}

export const isAuction = (type: string) =>
  ["hammer", "hammer_with_fees", "auction_result", "sold"].includes(type);
