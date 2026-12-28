import { readFileSync } from "node:fs";
import { expect, it } from "vitest";
// The prototype of Phase 04A is the reference: the site follows it, never the reverse.
const prototype = readFileSync("../identite/prototypes/src/model.ts", "utf8");
const palettes = /colors = (\[[^;]+\]);/.exec(prototype)![1]!;
const colors = JSON.parse(palettes.replace(/,(\s*\])/g, "$1")) as string[][];

const css = readFileSync("src/styles/tokens.css", "utf8");
const token = (name: string) =>
  new RegExp(`--${name}: ([^;]+);`).exec(css)?.[1]?.toLowerCase();

it("reprend les couleurs de L’Observatoire", () => {
  const names = [
    "bg",
    "paper",
    "ink",
    "muted",
    "line",
    "primary",
    "second",
    "accent",
    "ok",
    "warn",
    "error",
  ];
  expect(names.map(token)).toEqual(colors[1]!.map((c) => c.toLowerCase()));
});

const luminance = (hex: string) => {
  const [r, g, b] = [1, 3, 5].map((i) => {
    const v = Number.parseInt(hex.slice(i, i + 2), 16) / 255;
    return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r! + 0.7152 * g! + 0.0722 * b!;
};
const contrast = (a: string, b: string) => {
  const [x, y] = [luminance(token(a)!), luminance(token(b)!)];
  return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05);
};

it.each(["ink", "muted", "primary", "second", "accent", "ok", "warn", "error"])(
  "%s se lit sur les deux fonds (4,5:1)",
  (name) => {
    expect(contrast(name, "bg")).toBeGreaterThanOrEqual(4.5);
    expect(contrast(name, "paper")).toBeGreaterThanOrEqual(4.5);
  },
);
it("la bande des graphiques se distingue du fond (3:1)", () =>
  expect(contrast("band", "bg")).toBeGreaterThanOrEqual(3));
