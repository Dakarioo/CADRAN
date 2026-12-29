import { describe, expect, it } from "vitest";
import {
  brandsOf,
  featured,
  filterWatches,
  NO_FILTER,
  readFilters,
  suggest,
  writeFilters,
} from "../../src/features/catalogue";
import { price, secondHand, watch, watches } from "../data";

const ids = (list: { watch_id: string }[]) => list.map((w) => w.watch_id);
const real = watches().watches;

describe("recherche", () => {
  it.each(["NJ0150-81E", "nj0150 81e", "citizen nj015081e", "Tsuyosa 81E"])(
    "« %s » trouve la référence",
    (q) =>
      expect(ids(filterWatches(real, { ...NO_FILTER, q }))).toContain(
        "citizen-nj015081e",
      ),
  );
  it("demande que chaque mot soit trouvé", () =>
    expect(
      filterWatches(real, { ...NO_FILTER, q: "rolex tsuyosa" }),
    ).toHaveLength(0));
  it("traite la saisie comme un texte, pas comme un motif", () =>
    expect(filterWatches(real, { ...NO_FILTER, q: ".*" })).toHaveLength(
      real.length,
    ));
  it("place la référence exacte en premier", () => {
    const list = [
      watch({ brand: "A", reference: "AB-100X" }),
      watch({ brand: "Z", reference: "AB-100" }),
    ];
    const { total, groups } = suggest(list, "ab100");
    expect(total).toBe(2);
    expect(groups[0]!.watches[0]!.reference).toBe("AB-100");
  });
  it("limite les suggestions mais annonce le total", () => {
    const { total, groups } = suggest(real, "citizen");
    expect(total).toBeGreaterThan(8);
    expect(groups.flatMap((g) => g.watches)).toHaveLength(8);
    expect(suggest(real, "  ").total).toBe(0);
  });
});

describe("filtres", () => {
  const list = [
    watch({ case_diameter_mm: 36, prices: [price("retail_list", 300)] }),
    watch({ case_diameter_mm: 36.5, prices: [price("retail_offer", 100)] }),
    watch({
      case_diameter_mm: 40,
      movement_type: "quartz",
      prices: [price("retail_list", 200), price("retail_offer", 150)],
    }),
    watch({ case_diameter_mm: null }),
  ];
  const kept = (change: object) =>
    filterWatches(list, { ...NO_FILTER, ...change }).map((w) =>
      list.findIndex((other) => other === w),
    );

  it("range chaque diamètre dans une seule tranche", () => {
    expect(kept({ diameter: "36" })).toEqual([0]);
    expect(kept({ diameter: "40" })).toEqual([1, 2]);
    const all = ["36", "40", "43", "99"].flatMap((diameter) =>
      kept({ diameter }),
    );
    expect(all.toSorted()).toEqual([0, 1, 2]);
  });
  it("sépare les natures de prix", () => {
    expect(kept({ price: "retail_list" })).toEqual([0, 2]);
    expect(kept({ price: "retail_offer" })).toEqual([1, 2]);
    expect(kept({ price: "both" })).toEqual([2]);
    expect(kept({ price: "none" })).toEqual([3]);
  });
  it("ne confond pas neuf et occasion", () => {
    const own = [
      watch({ second_hand: secondHand(9000) }),
      watch({ prices: [price("retail_list", 300)] }),
      watch({ second_hand: secondHand(null) }),
    ];
    const chosen = (change: object) =>
      filterWatches(own, { ...NO_FILTER, ...change }).map((w) =>
        own.indexOf(w),
      );
    expect(chosen({ price: "occasion" })).toEqual([0]);
    expect(chosen({ price: "retail_list" })).toEqual([1]);
    // Without an exchange rate, no amount in euros: nothing to sort or compare.
    expect(chosen({ price: "none" })).toEqual([2]);
    // The list price ranks first; the median of pre-owned watches is not ranked against it.
    expect(chosen({ sort: "prix-desc" })[0]).toBe(1);
  });
  it("sait isoler une caractéristique non renseignée", () => {
    expect(kept({ movement: "quartz" })).toEqual([2]);
    expect(kept({ movement: "inconnu" })).toEqual([0, 1, 3]);
  });
  it("combine les filtres", () =>
    expect(kept({ price: "retail_list", diameter: "40" })).toEqual([2]));
});

describe("tri", () => {
  const list = [
    watch({ brand: "B", prices: [price("retail_offer", 10)] }),
    watch({ brand: "C", prices: [price("retail_list", 300)] }),
    watch({ brand: "A", prices: [price("retail_list", 500)] }),
  ];
  const brands = (change: object) =>
    filterWatches(list, { ...NO_FILTER, ...change }).map((w) => w.brand);

  it("ne classe jamais ensemble deux natures de prix", () => {
    // B n’a qu’un prix affiché, le plus bas : il reste après les prix conseillés, dans les deux sens.
    expect(brands({ sort: "prix" })).toEqual(["C", "A", "B"]);
    expect(brands({ sort: "prix-desc" })).toEqual(["A", "C", "B"]);
    expect(brands({ sort: "prix", price: "retail_offer" })).toEqual(["B"]);
  });
  it("range par marque puis modèle, nombres compris", () => {
    const models = ["Modèle 10", "Modèle 9", "modèle 1"].map((model) =>
      watch({ brand: "A", model }),
    );
    expect(filterWatches(models, NO_FILTER).map((w) => w.model)).toEqual([
      "modèle 1",
      "Modèle 9",
      "Modèle 10",
    ]);
    expect(brandsOf(list)).toEqual(["A", "B", "C"]);
  });
  it("laisse le catalogue d’origine intact", () => {
    const before = ids(real);
    filterWatches(real, { ...NO_FILTER, sort: "prix" });
    expect(ids(real)).toEqual(before);
  });
});

describe("adresse", () => {
  it("se relit sans perte", () => {
    const filters = {
      ...NO_FILTER,
      q: "tsuyosa & co",
      brand: "Citizen",
      price: "both" as const,
      sort: "prix" as const,
      page: 3,
    };
    expect(readFilters(writeFilters(filters))).toEqual(filters);
    expect(writeFilters(NO_FILTER).toString()).toBe("");
  });
  it("ignore une valeur inconnue", () =>
    expect(
      readFilters(
        new URLSearchParams("prix=gratuit&tri=hasard&page=-2&diametre=1e9"),
      ),
    ).toEqual(NO_FILTER));
});

it("met en avant quatre montres réelles, prix compris", () => {
  const chosen = featured(real);
  expect(chosen).toHaveLength(4);
  expect(chosen.every((w) => w.prices.length)).toBe(true);
  expect(featured(real.filter((w) => w.brand === "Citizen"))).toHaveLength(4);
});
