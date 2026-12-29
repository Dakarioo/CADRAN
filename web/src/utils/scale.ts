/** Step of an axis that starts at zero and reaches `max` in four equal intervals. Same rule as Phase 04A. */
export function axisStep(max: number): number {
  const unit = 10 ** Math.floor(Math.log10(max / 4) - 1);
  return Math.ceil(max / (unit * 10)) * unit * 2.5;
}

const BOUNDS = [0.05, 0.1, 0.2, 0.4, 0.6, 1];
/** Half-width of an axis centred on zero: a round percentage, whose half is round too. */
export function gapBound(gaps: readonly number[]): number {
  const max = Math.max(...gaps.map(Math.abs));
  return BOUNDS.find((b) => b >= max) ?? Math.ceil(max);
}

export interface Bin {
  from: number;
  to: number;
  count: number;
}

const WIDTHS = [1, 2, 2.5, 5, 10];

/** Equal bins on round bounds, starting at zero. A value on a bound belongs to the upper bin. */
export function histogram(values: readonly number[], target = 16): Bin[] {
  if (!values.length) return [];
  const max = Math.max(...values);
  const rough = max / target;
  const magnitude = 10 ** Math.floor(Math.log10(rough));
  const width = WIDTHS.map((w) => w * magnitude).find((w) => w >= rough)!;
  const bins = Array.from({ length: Math.floor(max / width) + 1 }, (_, i) => ({
    from: i * width,
    to: (i + 1) * width,
    count: 0,
  }));
  for (const value of values) bins[Math.floor(value / width)]!.count++;
  return bins;
}

/** Linear interpolation, bounds included: definition used by the CADRAN engine (type 7). */
export function quantile(values: readonly number[], p: number): number | null {
  if (!values.length) return null;
  const sorted = values.toSorted((a, b) => a - b);
  const position = p * (sorted.length - 1);
  const low = sorted[Math.floor(position)]!;
  const high = sorted[Math.ceil(position)]!;
  return low + (high - low) * (position - Math.floor(position));
}
