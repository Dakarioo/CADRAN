import { useState } from "react";
import type { GroupRow } from "../features/market";
import { axisEuros, euros, number } from "../utils/format";
import { axisStep } from "../utils/scale";

const TICKS = [0, 1, 2, 3, 4];

/** Band between quartiles and point on the median: the chart of L'Observatoire, taken from Phase 04A. */
export function Intervals({
  rows,
  label,
  name = String,
  selected,
  onSelect,
}: {
  rows: readonly GroupRow[];
  /** What a row is: « Marque », « Catégorie »… */
  label: string;
  name?: (value: string) => string;
  selected?: string;
  onSelect?: (name: string) => void;
}) {
  const [active, setActive] = useState<string>();
  const drawn = rows.filter((r) => r.median_eur !== null);
  const step = axisStep(Math.max(...drawn.map((r) => r.q3_eur!)));
  const end = step * 4;
  const position = (value: number) => `${(value / end) * 100}%`;
  return (
    <figure className="chart">
      <figcaption>
        <span>{label} · effectif</span>
        <span className="key">
          <i /> Q1 – Q3
        </span>
        <span className="key">
          <b /> Médiane
        </span>
      </figcaption>
      <div className="plot">
        {drawn.map((r) => (
          <div
            key={r.name}
            className={`bar${selected && selected !== r.name ? " faded" : ""}`}
            onPointerEnter={() => setActive(r.name)}
            onPointerLeave={() => setActive(undefined)}
          >
            {onSelect ? (
              <button
                type="button"
                aria-pressed={selected === r.name}
                onClick={() => onSelect(selected === r.name ? "" : r.name)}
                onFocus={() => setActive(r.name)}
                onBlur={() => setActive(undefined)}
              >
                {name(r.name)} <small>{number(r.listings)}</small>
              </button>
            ) : (
              <span>
                {name(r.name)} <small>{number(r.listings)}</small>
              </span>
            )}
            <div className="track" aria-hidden="true">
              <i
                style={{
                  left: position(r.q1_eur!),
                  width: position(r.q3_eur! - r.q1_eur!),
                }}
              />
              <b style={{ left: position(r.median_eur!) }} />
              {active === r.name && (
                <span
                  className="tip"
                  style={{ left: `min(${position(r.median_eur!)}, 62%)` }}
                >
                  <strong>
                    {euros(r.q1_eur)} – {euros(r.q3_eur)}
                  </strong>
                  de {euros(r.min_eur)} à {euros(r.max_eur)}
                </span>
              )}
            </div>
            <strong>{euros(r.median_eur)}</strong>
            <span className="sr">
              Premier quartile {euros(r.q1_eur)}, troisième quartile{" "}
              {euros(r.q3_eur)}
            </span>
          </div>
        ))}
        <div className="bar axis" aria-hidden="true">
          <div>
            {TICKS.map((t) => (
              <span key={t}>{axisEuros(t * step, end)}</span>
            ))}
          </div>
          <small>EUR</small>
        </div>
      </div>
    </figure>
  );
}
