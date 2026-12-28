import { describe, expect, it } from "vitest";
import { highlight, normalize, queryTokens } from "../../src/utils/text";
import { axisStep, histogram, quantile } from "../../src/utils/scale";

describe("références", () => {
  it.each(["T137.410.11.091.00", "t137 410 11 091 00", "T137/410/11/091/00"])(
    "%s",
    (text) => expect(normalize(text)).toBe("t1374101109100"),
  );
  it("ignore les accents", () =>
    expect(normalize("Héritage")).toBe("heritage"));
  it("découpe la recherche en mots", () =>
    expect(queryTokens("  citizen  NJ0150-81E ")).toEqual([
      "citizen",
      "nj015081e",
    ]));
  it("marque la partie trouvée dans son écriture d’origine", () => {
    const marked = highlight("NJ0150-81E", "015081");
    expect(marked.find((p) => p.match)?.text).toBe("0150-81");
    expect(marked.map((p) => p.text).join("")).toBe("NJ0150-81E");
    expect(highlight("Tsuyosa", "rolex")).toEqual([
      { text: "Tsuyosa", match: false },
    ]);
  });
});

describe("échelles", () => {
  it.each([430, 990, 111, 4_600_000])(
    "l’axe couvre %s sans gâcher plus d’un tiers de la largeur",
    (max) => {
      const end = axisStep(max) * 4;
      expect(end).toBeGreaterThanOrEqual(max);
      expect(end).toBeLessThanOrEqual(max * 1.5);
    },
  );
  it("compte chaque valeur une seule fois", () => {
    const values = [0, 99, 100, 101, 250, 999, 1000];
    const bins = histogram(values);
    expect(bins.reduce((sum, b) => sum + b.count, 0)).toBe(values.length);
    expect(bins[0]!.from).toBe(0);
    expect(histogram([])).toEqual([]);
  });
  it("calcule les quantiles comme le moteur (type 7)", () => {
    expect(quantile([4, 1, 3, 2], 0.5)).toBe(2.5);
    expect(quantile([1, 2, 3, 4], 0.25)).toBe(1.75);
    expect(quantile([7], 0.75)).toBe(7);
    expect(quantile([], 0.5)).toBeNull();
  });
});
