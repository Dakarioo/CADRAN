import { number } from "../utils/format";

export interface Share {
  name: string;
  filled: number;
  total: number;
}

/** Part of each total, on a common scale. */
export function Shares({
  rows,
  label,
  legend,
}: {
  rows: readonly Share[];
  label: string;
  legend: [filled: string, rest: string];
}) {
  const max = Math.max(...rows.map((r) => r.total));
  return (
    <figure className="chart shares">
      <figcaption>
        <span>{label}</span>
        <span className="key">
          <i /> {legend[0]}
        </span>
        <span className="key">
          <i className="rest" /> {legend[1]}
        </span>
      </figcaption>
      <div className="plot">
        {rows.map((r) => (
          <div key={r.name} className="bar">
            <span>{r.name}</span>
            <div className="lane" aria-hidden="true">
              {r.filled > 0 && (
                <i style={{ width: `${(r.filled / max) * 100}%` }} />
              )}
              {r.total > r.filled && (
                <i
                  className="rest"
                  style={{ width: `${((r.total - r.filled) / max) * 100}%` }}
                />
              )}
            </div>
            <strong>
              {number(r.filled)}
              <span aria-hidden="true"> / </span>
              <span className="sr"> sur </span>
              {number(r.total)}
            </strong>
          </div>
        ))}
      </div>
    </figure>
  );
}
