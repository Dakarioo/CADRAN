import { describe, expect, it } from "vitest";
import {
  comparisonPath,
  parseSelection,
  priceRows,
  rows,
} from "../../src/features/comparison";
import { price, secondHand, watch } from "../data";

describe("caractéristiques", () => {
  const row = (label: string, ...list: ReturnType<typeof watch>[]) =>
    rows(list).find((r) => r.label === label)!;
  it("signale deux valeurs différentes", () =>
    expect(
      row(
        "Diamètre",
        watch({ case_diameter_mm: 40 }),
        watch({ case_diameter_mm: 42.5 }),
      ),
    ).toMatchObject({
      values: ["40\u00a0mm", "42,5\u00a0mm"],
      differs: true,
    }));
  it("ne compte pas une valeur inconnue comme une différence", () =>
    expect(
      row("Diamètre", watch({ case_diameter_mm: 40 }), watch()),
    ).toMatchObject({ differs: false }));
});

describe("prix", () => {
  it("n’oppose que des prix de même nature et de même source", () => {
    const result = priceRows([
      watch({ prices: [price("retail_list", 300, "a")] }),
      watch({ prices: [price("retail_offer", 100, "b")] }),
      watch({ prices: [price("retail_list", 50, "c")] }),
    ]);
    expect(result).toHaveLength(3);
    expect(result.every((r) => r.gap === null)).toBe(true);
  });
  it("mesure l’écart entre le plus bas et le plus haut", () => {
    const [row] = priceRows([
      watch({ brand: "Haut", prices: [price("retail_list", 300)] }),
      watch({ prices: [price("retail_list", 250)] }),
      watch({ brand: "Bas", prices: [price("retail_list", 200)] }),
      watch(),
    ]);
    expect(row!.gap).toMatchObject({ eur: 100, ratio: 0.5 });
    expect(row!.gap!.lowWatch.brand).toBe("Bas");
    expect(row!.gap!.highWatch.brand).toBe("Haut");
    expect(row!.prices[3]).toBeNull();
  });
  it("met la médiane d’occasion sur sa propre ligne", () => {
    const result = priceRows([
      watch({ prices: [price("retail_list", 300)] }),
      watch({ second_hand: secondHand(9000.4) }),
      watch({ second_hand: secondHand(8000) }),
    ]);
    expect(result.map((r) => r.price_type)).toEqual([
      "asking_median",
      "retail_list",
    ]);
    expect(result[0]!.gap).toMatchObject({ eur: 1000 });
    expect(result[1]!.gap).toBeNull();
  });
  it("n’invente rien sans prix", () =>
    expect(priceRows([watch()])).toEqual([]));
});

describe("sélection", () => {
  it("garde quatre montres au plus, sans doublon ni texte étranger", () => {
    expect(parseSelection("a,b,a,c,d,e")).toEqual(["a", "b", "c", "d"]);
    expect(parseSelection("a,<script>,../b, ,c")).toEqual(["a", "c"]);
    expect(parseSelection(null)).toEqual([]);
  });
  it("tient dans une adresse partageable", () => {
    expect(comparisonPath(["a", "b"])).toBe("/comparer?refs=a,b");
    expect(comparisonPath([])).toBe("/comparer");
  });
});
