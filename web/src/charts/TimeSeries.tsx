import { useState, type PointerEvent } from "react";
import { segments, spanDays, type Point } from "../features/history";
import { date, daysBetween, plural, shortDate } from "../utils/format";
import { axisStep } from "../utils/scale";
import { Table, Values } from "./Figure";

/**
 * Dates on a proportional axis, line interrupted where surveys are missing, table of the same values.
 * `stepped` holds a price until the day it was seen to change.
 */
export function TimeSeries({
  points,
  format,
  label,
  countLabel,
  stepped = false,
  maxGap,
}: {
  points: readonly Point[];
  format: (value: number) => string;
  label: string;
  countLabel?: string;
  stepped?: boolean;
  /** Days without a survey beyond which the line stops. */
  maxGap?: number;
}) {
  const [active, setActive] = useState<number>();
  const first = points[0]!;
  const last = points.at(-1)!;
  const span = spanDays(points) || 1;
  const step = axisStep(Math.max(...points.map((p) => p.value)));
  const x = (p: Point) => (daysBetween(first.day, p.day) / span) * 100;
  const y = (p: Point) => 100 - (p.value / (step * 4)) * 100;
  const path = (segment: Point[]) =>
    segment
      .map((p, i) =>
        i === 0
          ? `M${x(p)} ${y(p)}`
          : stepped
            ? `H${x(p)}V${y(p)}`
            : `L${x(p)} ${y(p)}`,
      )
      .join("");
  const shown = active === undefined ? undefined : points[active];
  function follow(event: PointerEvent<HTMLDivElement>) {
    const box = event.currentTarget.getBoundingClientRect();
    const aimed = ((event.clientX - box.left) / box.width) * 100;
    let nearest = 0;
    points.forEach((p, i) => {
      if (Math.abs(x(p) - aimed) < Math.abs(x(points[nearest]!) - aimed))
        nearest = i;
    });
    setActive(nearest);
  }
  return (
    <>
      <figure className="series">
        <figcaption>
          {label}, du {date(first.day)} au {date(last.day)}
        </figcaption>
        <div className="frame" aria-hidden="true">
          <div className="ordinates">
            {[4, 3, 2, 1, 0].map((t) => (
              <span key={t}>{format(t * step)}</span>
            ))}
          </div>
          <div
            className="area"
            onPointerMove={follow}
            onPointerLeave={() => setActive(undefined)}
          >
            <svg viewBox="0 0 100 100" preserveAspectRatio="none">
              {[0, 25, 50, 75, 100].map((h) => (
                <path key={h} className="grid" d={`M0 ${h}H100`} />
              ))}
              {segments(points, stepped ? Infinity : maxGap).map((segment) => (
                <path
                  key={segment[0]!.day}
                  className="line"
                  d={path(segment)}
                />
              ))}
            </svg>
            {points.length <= 60 &&
              points.map((p) => (
                <b key={p.day} style={{ left: `${x(p)}%`, top: `${y(p)}%` }} />
              ))}
            {shown && (
              <>
                <u style={{ left: `${x(shown)}%` }} />
                <span
                  className="tip"
                  style={{
                    left: `clamp(12%, ${x(shown)}%, 82%)`,
                    top: `${y(shown)}%`,
                  }}
                >
                  <strong>{format(shown.value)}</strong>
                  {shortDate(shown.day)}
                  {shown.count !== undefined &&
                    `, ${plural(shown.count, "montre")}`}
                </span>
              </>
            )}
          </div>
          <div className="abscissas">
            <span>{shortDate(first.day)}</span>
            <span>{shortDate(last.day)}</span>
          </div>
        </div>
      </figure>
      <Values label="Valeurs de la courbe">
        <Table
          caption={label}
          head={["Date", "Valeur", ...(countLabel ? [countLabel] : [])]}
        >
          {points.map((p) => (
            <tr key={p.day}>
              <th scope="row">{date(p.day)}</th>
              <td>{format(p.value)}</td>
              {countLabel && <td>{p.count}</td>}
            </tr>
          ))}
        </Table>
      </Values>
    </>
  );
}
