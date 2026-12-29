import { describe, expect, it } from "vitest";
import {
  axisEuros,
  date,
  dateTime,
  daysBetween,
  euros,
  number,
  percent,
  plural,
  shortDate,
} from "../../src/utils/format";
import { gapBound } from "../../src/utils/scale";

const flat = (text: string) => text.replace(/[\u00a0\u202f]/g, " ");

describe("montants", () => {
  it.each([
    [299, "299 €"],
    [223.8, "223,80 €"],
    [39.9, "39,90 €"],
    [877.5, "877,50 €"],
    [10_533, "10 533 €"],
    [9_999.5, "9 999,50 €"],
    [450_328.67, "450 329 €"],
    [0, "0 €"],
  ])("%s", (value, expected) => expect(flat(euros(value))).toBe(expected));

  it("ne remplace jamais un prix absent par zéro", () =>
    expect(euros(null)).toBe("Donnée indisponible"));

  it("colle l’unité au nombre", () => {
    expect(euros(299)).not.toContain(" ");
    expect(percent(0.05)).not.toContain(" ");
  });

  it("raccourcit les axes en millions", () => {
    expect(flat(axisEuros(2_500_000, 10_000_000))).toBe("2,5 M");
    expect(flat(axisEuros(1000, 5000))).toBe("1 000");
  });
});

describe("nombres et parts", () => {
  it.each([
    [-0.2515, "−25,2 %"],
    [0.0341, "+3,4 %"],
    [0, "0 %"],
    [-0.4108, "−41,1 %"],
  ])("écart %s", (ratio, expected) =>
    expect(flat(percent(ratio, { signed: true }))).toBe(expected),
  );

  it("arrondit le demi vers le haut, sans l’erreur du binaire", () => {
    expect(number(25.15, 1)).toBe("25,2");
    expect(number(1.005)).toBe("1,01");
    expect(number(-0.0001)).toBe("0");
  });

  it("accorde le nom", () => {
    expect(flat(plural(0, "montre"))).toBe("0 montre");
    expect(flat(plural(1, "montre"))).toBe("1 montre");
    expect(flat(plural(2, "montre"))).toBe("2 montres");
    expect(flat(plural(3, "prix", "prix"))).toBe("3 prix");
  });
});

describe("dates", () => {
  it("écrit les jours en français", () => {
    expect(flat(date("2026-12-28"))).toBe("28 décembre 2026");
    expect(flat(date("2027-01-01"))).toBe("1er janvier 2027");
    expect(flat(shortDate("2026-12-28"))).toBe("28 déc. 2026");
  });
  it("donne l’heure de Paris, été comme hiver", () => {
    expect(flat(dateTime("2026-12-28T18:35:00Z"))).toContain("19 h 35");
    expect(flat(dateTime("2026-07-01T18:05:00Z"))).toContain("20 h 05");
    expect(flat(dateTime("2026-12-31T23:30:00Z"))).toContain(
      "1er janvier 2027",
    );
  });
  it("compte les jours sans dépendre du changement d’heure", () => {
    expect(daysBetween("2026-03-28", "2026-03-30")).toBe(2);
    expect(daysBetween("2026-12-28", "2027-01-01")).toBe(4);
  });
});

it("centre l’axe des écarts sur zéro avec une borne ronde", () => {
  expect(gapBound([0.02, -0.031])).toBe(0.05);
  expect(gapBound([0.2, -0.1])).toBe(0.2);
  expect(gapBound([-0.5069])).toBe(0.6);
  expect(gapBound([1.4])).toBe(2);
});
