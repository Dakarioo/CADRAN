import { daysBetween } from "../utils/format";

/**
 * The engine already marks a one-point series as insufficient. The site waits longer before drawing a line:
 * two dates a few days apart would look like a trend.
 */
export const MIN_HISTORY_DAYS = 30;
export const MIN_MEDIAN_DATES = 5;
/** Older points are weekly: beyond this gap, surveys are missing and the line is interrupted. */
export const MAX_GAP_DAYS = 10;
/** Same rule for a source that publishes once a month. */
export const MONTHLY_GAP_DAYS = 45;

export interface Point {
  day: string;
  value: number;
  /** Number of watches behind a median. */
  count?: number;
}

export function spanDays(points: readonly { day: string }[]): number {
  return points.length ? daysBetween(points[0]!.day, points.at(-1)!.day) : 0;
}
/** Medians of a source: they need several dates. */
export const isMedianSeriesReadable = (points: readonly Point[]) =>
  points.length >= MIN_MEDIAN_DATES && spanDays(points) >= MIN_HISTORY_DAYS;
/** Price of one watch: the export keeps the first survey, each change and the latest survey. */
export const isPriceSeriesReadable = (points: readonly Point[]) =>
  points.length >= 2 && spanDays(points) >= MIN_HISTORY_DAYS;

export function since(points: readonly Point[], days: number | null): Point[] {
  const last = points.at(-1);
  if (days === null || !last) return [...points];
  return points.filter((p) => daysBetween(p.day, last.day) <= days);
}

/** Periods that change what is drawn. The whole series is always offered. */
export function periods(points: readonly Point[]): (number | null)[] {
  return [
    ...[30, 90, 365].filter(
      (days) =>
        spanDays(points) > days && isMedianSeriesReadable(since(points, days)),
    ),
    null,
  ];
}

/** Splits the line where surveys are missing. */
export function segments(
  points: readonly Point[],
  maxGap = MAX_GAP_DAYS,
): Point[][] {
  const result: Point[][] = [];
  for (const point of points) {
    const segment = result.at(-1);
    const previous = segment?.at(-1);
    if (segment && previous && daysBetween(previous.day, point.day) <= maxGap)
      segment.push(point);
    else result.push([point]);
  }
  return result;
}
