import { useState } from "react";
import { euros, number, plural } from "../utils/format";
import type { Bin } from "../utils/scale";
import { Table, Values } from "./Figure";

const range = (bin: Bin) => `${euros(bin.from)} à ${euros(bin.to)}`;

export function Histogram({
  bins,
  median,
  unit,
}: {
  bins: readonly Bin[];
  median: number;
  unit: string;
}) {
  const [active, setActive] = useState<number>();
  const top = Math.max(...bins.map((b) => b.count));
  const end = bins.at(-1)!.to;
  const every = Math.ceil(bins.length / 8);
  const shown = active === undefined ? undefined : bins[active];
  return (
    <>
      <figure className="histogram">
        <figcaption>
          <span>{unit}</span>
          <span className="key">
            <b /> Médiane {euros(median)}
          </span>
        </figcaption>
        <div
          className="columns"
          aria-hidden="true"
          onPointerLeave={() => setActive(undefined)}
        >
          {bins.map((bin, i) => (
            <div
              key={bin.from}
              className={active === i ? "column active" : "column"}
              onPointerEnter={() => setActive(i)}
            >
              {bin.count === top && <small>{number(bin.count)}</small>}
              <i style={{ height: `${(bin.count / top) * 100}%` }} />
            </div>
          ))}
          <b style={{ left: `${(median / end) * 100}%` }} />
          {shown && (
            <span
              className="tip"
              style={{
                left: `clamp(12%, ${((shown.from + shown.to) / 2 / end) * 100}%, 78%)`,
              }}
            >
              <strong>{plural(shown.count, "référence")}</strong>
              de {range(shown)}
            </span>
          )}
        </div>
        <div className="scale" aria-hidden="true">
          {bins.map((bin, i) => (
            <span key={bin.from}>
              {i % every === 0 ? number(bin.from) : ""}
            </span>
          ))}
          <small>EUR</small>
        </div>
      </figure>
      <Values>
        <Table
          caption="Références par tranche de prix, borne haute exclue"
          head={["Tranche", "Références"]}
        >
          {bins.map((bin) => (
            <tr key={bin.from}>
              <th scope="row">{range(bin)}</th>
              <td>{number(bin.count)}</td>
            </tr>
          ))}
        </Table>
      </Values>
    </>
  );
}
