import { useState } from "react";
import { group } from "../data/labels";
import type { AreaMedian } from "../types/exports";
import { number, percent, plural } from "../utils/format";
import { gapBound } from "../utils/scale";

/**
 * Gap of each country with the median of all of them, on a scale centred on zero. A hollow point stands for
 * one seller only: it says what this seller asks, not what a country asks.
 */
export function Areas({
  areas,
  format,
}: {
  areas: readonly AreaMedian[];
  format: (area: AreaMedian) => string;
}) {
  const [active, setActive] = useState<string>();
  const bound = gapBound(areas.map((a) => a.gap_ratio));
  const position = (gap: number) => 50 + (gap / bound) * 50;
  const hasSingle = areas.some((a) => a.sellers === 1);
  return (
    <figure className="chart areas">
      <figcaption>
        <span>Pays des vendeurs · annonces</span>
        <span className="key">
          <b /> {hasSingle ? "Plusieurs vendeurs" : "Médiane du pays"}
        </span>
        {hasSingle && (
          <span className="key">
            <b className="single" /> Un seul vendeur
          </span>
        )}
      </figcaption>
      <div className="plot">
        {areas
          .toSorted((a, b) => a.gap_ratio - b.gap_ratio)
          .map((a) => (
            <div
              key={a.area}
              className="bar"
              onPointerEnter={() => setActive(a.area)}
              onPointerLeave={() => setActive(undefined)}
            >
              <span>
                {group(a.area)} <small>{number(a.listings)}</small>
              </span>
              <div className="track" aria-hidden="true">
                <u
                  style={{
                    left: `${Math.min(50, position(a.gap_ratio))}%`,
                    width: `${(Math.abs(a.gap_ratio) / bound) * 50}%`,
                  }}
                />
                <b
                  className={a.sellers === 1 ? "single" : undefined}
                  style={{ left: `${position(a.gap_ratio)}%` }}
                />
                {active === a.area && (
                  <span
                    className="tip"
                    style={{
                      left: `clamp(8%, ${position(a.gap_ratio)}%, 62%)`,
                    }}
                  >
                    <strong>{percent(a.gap_ratio, { signed: true })}</strong>
                    {plural(a.listings, "annonce")},{" "}
                    {plural(a.sellers, "vendeur")}
                  </span>
                )}
              </div>
              <strong>{format(a)}</strong>
              <span className="sr">
                {percent(a.gap_ratio, { signed: true })},{" "}
                {plural(a.sellers, "vendeur")}
              </span>
            </div>
          ))}
        <div className="bar axis" aria-hidden="true">
          <div>
            {[-1, -0.5, 0, 0.5, 1].map((t) => (
              <span key={t}>{percent(t * bound, { signed: true })}</span>
            ))}
          </div>
          <small>Médiane</small>
        </div>
      </div>
    </figure>
  );
}
