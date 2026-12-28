import { useState } from "react";
import { euros, axisEuros, percent } from "../utils/format";
import { axisStep } from "../utils/scale";

export interface Pair {
  name: string;
  list: number;
  offer: number;
  gap: number;
}

/** Two prices of the same new watch, joined by a line. Shape and colour both carry the nature of the price. */
export function Pairs({ pairs }: { pairs: readonly Pair[] }) {
  const [active, setActive] = useState<string>();
  const step = axisStep(Math.max(...pairs.flatMap((p) => [p.list, p.offer])));
  const position = (value: number) => `${(value / (step * 4)) * 100}%`;
  return (
    <figure className="chart pairs">
      <figcaption>
        <span>Référence</span>
        <span className="key">
          <i className="list" /> Prix conseillé
        </span>
        <span className="key">
          <b /> Prix affiché
        </span>
      </figcaption>
      <div className="plot">
        {pairs.map((p) => (
          <div
            key={p.name}
            className="bar"
            onPointerEnter={() => setActive(p.name)}
            onPointerLeave={() => setActive(undefined)}
          >
            <span>{p.name}</span>
            <div className="track" aria-hidden="true">
              <u
                style={{
                  left: position(Math.min(p.list, p.offer)),
                  width: position(Math.abs(p.list - p.offer)),
                }}
              />
              <i className="list" style={{ left: position(p.list) }} />
              <b style={{ left: position(p.offer) }} />
              {active === p.name && (
                <span
                  className="tip"
                  style={{ left: `min(${position(p.offer)}, 62%)` }}
                >
                  <strong>{euros(p.offer)} affiché</strong>
                  {euros(p.list)} conseillé
                </span>
              )}
            </div>
            <strong>{percent(p.gap, { signed: true })}</strong>
          </div>
        ))}
        <div className="bar axis" aria-hidden="true">
          <div>
            {[0, 1, 2, 3, 4].map((t) => (
              <span key={t}>{axisEuros(t * step, step * 4)}</span>
            ))}
          </div>
          <small>Écart</small>
        </div>
      </div>
    </figure>
  );
}
