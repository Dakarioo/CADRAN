import { describe, expect, it } from "vitest";
import {
  isMedianSeriesReadable,
  isPriceSeriesReadable,
  MONTHLY_GAP_DAYS,
  periods,
  segments,
  since,
  type Point,
} from "../../src/features/history";
import { isStale } from "../../src/features/freshness";

const START = Date.UTC(2026, 0, 1);
const points = (...days: number[]): Point[] =>
  days.map((d) => ({
    day: new Date(START + d * 86_400_000).toISOString().slice(0, 10),
    value: 100 + d,
  }));

describe("une courbe attend assez de recul", () => {
  it.each([
    [points(), false],
    [points(0), false],
    [points(0, 7, 14, 21, 29), false],
    [points(0, 10, 20, 30), false],
    [points(0, 7, 14, 21, 30), true],
  ])("médiane %#", (series, readable) =>
    expect(isMedianSeriesReadable(series)).toBe(readable),
  );
  it("prix d’une montre : deux relevés à trente jours", () => {
    expect(isPriceSeriesReadable(points(0, 29))).toBe(false);
    expect(isPriceSeriesReadable(points(0, 30))).toBe(true);
  });
});

it("interrompt la ligne où des relevés manquent", () => {
  expect(segments(points(0, 7, 14, 40, 47)).map((s) => s.length)).toEqual([
    3, 2,
  ]);
  expect(segments(points(0, 10))).toHaveLength(1);
  expect(segments(points(0, 11))).toHaveLength(2);
  // A source published once a month is not interrupted every month.
  expect(segments(points(0, 31, 62), MONTHLY_GAP_DAYS)).toHaveLength(1);
  expect(segments(points(0, 31, 92), MONTHLY_GAP_DAYS)).toHaveLength(2);
});

it("ne propose qu’une période qui change le tracé", () => {
  const weekly = (count: number) =>
    points(...Array.from({ length: count }, (_, i) => i * 7));
  expect(periods(weekly(6))).toEqual([null]);
  expect(periods(weekly(20))).toEqual([90, null]);
  expect(since(weekly(20), 90).length).toBeLessThan(20);
  expect(since(weekly(20), null)).toHaveLength(20);
});

it("signale un relevé de plus de trois jours", () => {
  expect(isStale("2026-12-28", "2026-12-31")).toBe(false);
  expect(isStale("2026-12-28", "2027-01-01")).toBe(true);
  expect(isStale("2026-12-28", "2026-12-27")).toBe(false);
});
