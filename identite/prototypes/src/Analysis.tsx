import {
  byBrand,
  stats,
  euros,
  number,
  src,
  types,
  warnings,
  pairs,
  type Go,
} from "./model";
import { Stamp } from "./shared";
import { ArrowUpRight } from "lucide-react";

export function Intervals({ kind, limit }: { kind: string; limit?: number }) {
  const rows = byBrand
    .filter((r) => r.price_type === kind && r.median_eur !== null)
    .sort((a, b) => b.listings - a.listings)
    .slice(0, limit);
  if (!rows.length)
    return (
      <p className="notice">
        Donnée indisponible · Aucun groupe de cinq montres.
      </p>
    );
  const max = Math.max(...rows.map((r) => r.q3_eur!));
  const unit = 10 ** Math.floor(Math.log10(max / 4) - 1);
  const tick = Math.ceil(max / (unit * 10)) * unit * 2.5;
  const pos = (x: number) => (x * 25) / tick + "%";
  return (
    <figure className="chart">
      <figcaption>
        <span>Marque · effectif</span>
        <span className="key">
          <i /> Q1 – Q3
        </span>
        <span className="key">
          <b /> Médiane
        </span>
      </figcaption>
      <div className="plot">
        {rows.map((r) => (
          <div key={r.brand} className="bar">
            <span>
              {r.brand} <small>{number(r.listings)}</small>
            </span>
            <div className="track" aria-hidden="true">
              <i
                style={{
                  left: pos(r.q1_eur!),
                  width: pos(r.q3_eur! - r.q1_eur!),
                }}
              />
              <b style={{ left: pos(r.median_eur!) }} />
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
            {[0, 1, 2, 3, 4].map((t) => (
              <span key={t}>
                {tick >= 100000
                  ? ((t * tick) / 1000000).toLocaleString("fr-FR") + " M"
                  : number(t * tick)}
              </span>
            ))}
          </div>
          <small>EUR</small>
        </div>
      </div>
    </figure>
  );
}
export function Analysis({
  kind,
  setKind,
  go,
}: {
  kind: string;
  setKind: (k: string) => void;
  go: Go;
}) {
  const row = stats.find((r) => r.price_type === kind);
  const sale = !(kind.startsWith("retail") || kind === "pairs");
  const rows = byBrand
    .filter((r) => r.price_type === kind)
    .sort((a, b) => b.listings - a.listings);
  return (
    <section className="wrap page">
      <Stamp />
      <h1>Analyse du marché</h1>
      <p className="intro">
        Chaque distribution décrit une source et une seule nature de prix. Les
        effectifs incluent des montres hors du catalogue vérifié.
      </p>
      <div className="tabs" role="group" aria-label="Périmètre">
        {Object.entries({
          retail_list: "Conseillé · neuf",
          retail_offer: "Affiché · neuf",
          pairs: "Écarts sur le neuf",
          hammer_with_fees: "Ventes d’exception",
        }).map(([key, v]) => (
          <button
            key={key}
            aria-pressed={key === "hammer_with_fees" ? sale : kind === key}
            onClick={() => setKind(key)}
          >
            {v}
          </button>
        ))}
      </div>
      {sale && (
        <>
          <p className="notice">
            Sélection à partir de 250 000 USD. Ces transactions exceptionnelles
            ne représentent ni le marché général ni l’occasion courante.
          </p>
          <label>
            Nature de la transaction
            <select value={kind} onChange={(e) => setKind(e.target.value)}>
              {stats
                .filter((s) => s.source_id === "mostexpensivewatches")
                .map((s) => (
                  <option key={s.price_type} value={s.price_type}>
                    {types[s.price_type]} ({s.listings})
                  </option>
                ))}
            </select>
          </label>
        </>
      )}
      {row ? (
        <>
          <div className="analysisGrid">
            <div>
              <p className="kicker">
                {types[kind]} {sale ? "" : "· Neuf"}
              </p>
              <h2>{src(row.source_id).provider}</h2>
              <p>{src(row.source_id).coverage_limits}</p>
              <div className="measure">
                <strong>{number(row.listings)}</strong> montres sur{" "}
                {row.window_days} jours
              </div>
              {row.median_eur !== null ? (
                <>
                  <div className="measure">
                    <strong>{euros(row.median_eur)}</strong> de médiane
                  </div>
                  <p>
                    La moitié centrale des prix se situe entre{" "}
                    {euros(row.q1_eur)} et {euros(row.q3_eur)}.
                  </p>
                </>
              ) : (
                <p className="notice">
                  Donnée indisponible · Effectif inférieur à cinq montres.
                </p>
              )}
              <button className="textlink" onClick={() => go(3)}>
                Lire la méthode <ArrowUpRight size={17} />
              </button>
            </div>
            <div>
              <h3>Distribution par marque</h3>
              <Intervals key={kind} kind={kind} />
              <p className="note">
                L’intervalle relie le premier au troisième quartile. Seuls les
                groupes d’au moins cinq montres sont tracés. Les échelles
                varient selon la source.
              </p>
            </div>
          </div>
          <div
            className="scroll"
            tabIndex={0}
            role="region"
            aria-label="Tableau détaillé"
          >
            <table>
              <caption>
                Prix en euros · {src(row.source_id).provider} · {types[kind]}
              </caption>
              <thead>
                <tr>
                  {[
                    "Marque",
                    "Effectif",
                    "Minimum",
                    "Q1",
                    "Médiane",
                    "Q3",
                    "Maximum",
                  ].map((t) => (
                    <th key={t} scope="col">
                      {t}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {rows.map((r) => (
                  <tr key={r.brand}>
                    <th scope="row">{r.brand}</th>
                    <td>{r.listings}</td>
                    {r.median_eur === null ? (
                      <td colSpan={5}>Effectif insuffisant</td>
                    ) : (
                      [
                        r.min_eur,
                        r.q1_eur,
                        r.median_eur,
                        r.q3_eur,
                        r.max_eur,
                      ].map((x, i) => <td key={i}>{euros(x)}</td>)
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="note">{warnings[1]}</p>
        </>
      ) : (
        <Pairs />
      )}
      <p className="notice">
        Historique insuffisant pour publier un indice ou des variations à 7 et
        30 jours.
      </p>
    </section>
  );
}
function Pairs() {
  return (
    <>
      <h2>Onze références comparables</h2>
      <p>{warnings[2]}</p>
      <p>
        Sur les quinze paires de prix, trois diamètres et un code GTIN
        divergent. Ces quatre paires sont écartées. Sept des onze autres sont
        des Citizen Tsuyosa.
      </p>
      <div
        className="scroll"
        tabIndex={0}
        role="region"
        aria-label="Paires de prix"
      >
        <table>
          <caption>Neuf · Écart rapporté au prix conseillé</caption>
          <thead>
            <tr>
              <th>Référence</th>
              <th>Conseillé · MyWatchPrices</th>
              <th>Affiché · Galerie des Montres</th>
              <th>Écart</th>
            </tr>
          </thead>
          <tbody>
            {pairs.map((pair) => (
              <tr key={pair.reference}>
                <th scope="row">
                  {pair.brand} {pair.reference}
                </th>
                {["retail_list", "retail_offer"].map((kind) => {
                  const price = pair.prices.find((p) => p.price_type === kind)!;
                  return (
                    <td key={kind}>
                      <a href={price.url}>{euros(price.price_eur)}</a>
                    </td>
                  );
                })}
                <td>
                  {(pair.gap_ratio * 100).toLocaleString("fr-FR", {
                    maximumFractionDigits: 2,
                  })}{" "}
                  %
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}
